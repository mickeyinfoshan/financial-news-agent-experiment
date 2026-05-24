"""Bounded agent orchestrator for the financial-news research loop."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from financial_news_agent.adapters.market_data import (
    FixtureMarketDataClient,
    MarketDataClient,
    MarketDataRequest,
    MarketDataResult,
)
from financial_news_agent.adapters.news import NewsAdapter, NewsSearchRequest
from financial_news_agent.agent.decision import (
    DeterministicResearchDecisionPolicy,
    ResearchDecisionPolicy,
)
from financial_news_agent.agent.evaluation import (
    AnswerEvaluationAction,
    AnswerEvaluationDecision,
    evaluate_answer_quality,
)
from financial_news_agent.agent.market_context import (
    is_weekend_market_date,
    market_context_subject,
    requested_market_date,
    requires_same_day_market_context,
)
from financial_news_agent.agent.models import (
    AgentActionType,
    ResearchDecisionAction,
    ResearchState,
    StopReason,
)
from financial_news_agent.agent.sufficiency import (
    MAX_SEARCH_MORE_ATTEMPTS,
    SufficiencyAction,
    evaluate_evidence_sufficiency,
)
from financial_news_agent.agent.trace import AgentTraceBuilder, metadata_with_agent_trace
from financial_news_agent.answering import AnswerGenerationContext, AnswerGenerator
from financial_news_agent.answering.template import (
    build_limited_answer,
    build_partial_limited_answer,
    build_safe_investment_context_answer,
)
from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import all_checks_passed, run_deterministic_checks
from financial_news_agent.evidence import (
    EvidenceRelevanceReport,
    filter_relevant_evidence,
    normalize_sources_to_evidence,
)
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    ClaimType,
    EvidenceItem,
    RunWarning,
)
from financial_news_agent.planning import QuestionPlan, QuestionPlanner, QuestionPlanningError

DEFAULT_MAX_AGENT_STEPS = 16


@dataclass(frozen=True)
class NewsSearchRoute:
    query: str
    tickers: list[str]
    metadata: dict[str, Any]


@dataclass
class AgentOrchestrator:
    run_id: str
    question: str
    config: AgentConfig
    planner: QuestionPlanner
    news_adapter: NewsAdapter
    answer_generator: AnswerGenerator
    as_of: datetime
    market_data_client: MarketDataClient | None = None
    decision_policy: ResearchDecisionPolicy = field(
        default_factory=DeterministicResearchDecisionPolicy
    )
    max_steps: int = DEFAULT_MAX_AGENT_STEPS

    trace: AgentTraceBuilder = field(default_factory=AgentTraceBuilder)
    plan: QuestionPlan | None = None
    search_request: NewsSearchRequest | None = None
    news_evidence: list[EvidenceItem] = field(default_factory=list)
    market_evidence: list[EvidenceItem] = field(default_factory=list)
    evidence: list[EvidenceItem] = field(default_factory=list)
    warnings: list[RunWarning] = field(default_factory=list)
    result: AgentResult | None = None
    evaluation_result: dict[str, Any] = field(default_factory=dict)
    stop_reason: StopReason | None = None

    async def run(self) -> AgentResult:
        for _ in range(self.max_steps):
            action_type = choose_next_action(self._research_state())
            if action_type == AgentActionType.CREATE_PLAN:
                await self._create_plan()
            elif action_type == AgentActionType.SEARCH_NEWS:
                await self._search_news()
            elif action_type == AgentActionType.FETCH_MARKET_DATA:
                await self._fetch_market_data()
            elif action_type == AgentActionType.EVALUATE_EVIDENCE:
                self._evaluate_evidence()
            elif action_type == AgentActionType.GENERATE_ANSWER:
                self._generate_answer()
            elif action_type == AgentActionType.EVALUATE_ANSWER:
                self._evaluate_answer()
            elif action_type == AgentActionType.RETURN_LIMITED:
                self._prepare_limited_stop()
                return self._return_limited()
            elif action_type == AgentActionType.STOP_COMPLETED:
                return self._stop_completed()
            elif action_type == AgentActionType.SEARCH_MORE:
                await self._search_more()
            elif action_type == AgentActionType.REPAIR_ANSWER:
                self._repair_answer()

        self.stop_reason = StopReason.MAX_STEPS_EXCEEDED
        self.trace.set_stop_reason(self.stop_reason)
        return self._return_limited()

    async def _create_plan(self) -> None:
        action = self.trace.record_action(
            AgentActionType.CREATE_PLAN,
            "Create a research plan for the user question.",
            metadata={"as_of": self.as_of.isoformat()},
        )
        try:
            self.plan = await self.planner.plan(self.question, as_of=self.as_of)
        except QuestionPlanningError as error:
            self.warnings = [
                RunWarning(
                    code="planning_failed",
                    message="Question planning failed before retrieval.",
                    retryable=error.warning.retryable,
                ),
                error.warning,
            ]
            self.stop_reason = StopReason.PLANNING_FAILED
            self.trace.record_observation(
                action,
                "Question planning failed before retrieval.",
                warnings=[error.warning],
                metadata={"error": str(error)},
            )
            return

        self.warnings.extend(self.plan.planning_warnings)
        self.trace.record_observation(
            action,
            "Question plan created.",
            warnings=self.plan.planning_warnings,
            metadata=_plan_metadata(self.plan),
        )

    async def _search_news(self) -> None:
        plan = _require_plan(self.plan)
        search_route = _news_search_route(plan, plan.search_query)
        self.search_request = NewsSearchRequest.recent_company_news(
            search_route.query,
            tickers=search_route.tickers,
            as_of=self.as_of,
            days=plan.days,
            limit=10,
        )
        action = self.trace.record_action(
            AgentActionType.SEARCH_NEWS,
            "Search recent financial news for the planned query.",
            metadata={
                **_search_request_metadata(self.search_request),
                **search_route.metadata,
                **_provider_routing_metadata(self.news_adapter, self.search_request),
            },
        )
        news_result = await self.news_adapter.search(self.search_request)
        self.warnings.extend(news_result.warnings)
        raw_news_evidence = normalize_sources_to_evidence(
            news_result.items,
            run_id=self.run_id,
        )
        relevance = _filter_relevant_news_evidence(
            raw_news_evidence,
            plan,
            search_query=self.search_request.query,
        )
        self.news_evidence = relevance.kept
        self._refresh_evidence()
        self.trace.record_observation(
            action,
            f"Retrieved {len(self.news_evidence)} news evidence item(s).",
            evidence=self.news_evidence,
            warnings=news_result.warnings,
            metadata={
                "news_item_count": len(news_result.items),
                "raw_news_providers": _sorted_providers(raw_news_evidence),
                "kept_news_providers": _sorted_providers(self.news_evidence),
                "raw_news_provider_counts": _provider_counts(raw_news_evidence),
                "kept_news_provider_counts": _provider_counts(self.news_evidence),
                "provider_warning_codes": _warning_codes_by_provider(
                    news_result.warnings
                ),
                **_evidence_relevance_metadata(relevance),
            },
        )

    async def _fetch_market_data(self) -> None:
        plan = _require_plan(self.plan)
        search_request = _require_search_request(self.search_request)
        action = self.trace.record_action(
            AgentActionType.FETCH_MARKET_DATA,
            "Fetch market data requested by the question plan.",
            metadata={"tickers": plan.tickers},
        )
        market_result = await self._market_data_for_plan(plan, search_request)
        self.warnings.extend(market_result.warnings)
        self.market_evidence = normalize_sources_to_evidence(
            market_result.items,
            run_id=self.run_id,
        )
        self._refresh_evidence()
        self.trace.record_observation(
            action,
            f"Retrieved {len(self.market_evidence)} market-data evidence item(s).",
            evidence=self.market_evidence,
            warnings=market_result.warnings,
            metadata={"market_item_count": len(market_result.items)},
        )

    def _evaluate_evidence(self) -> None:
        plan = _require_plan(self.plan)
        search_request = _require_search_request(self.search_request)
        action = self.trace.record_action(
            AgentActionType.EVALUATE_EVIDENCE,
            "Evaluate whether retrieved evidence is sufficient before answering.",
        )
        decision = evaluate_evidence_sufficiency(
            plan=plan,
            news_evidence=self.news_evidence,
            market_evidence=self.market_evidence,
            warnings=self.warnings,
            search_request=search_request,
            as_of=self.as_of,
            search_attempts=_action_count(self.trace, AgentActionType.SEARCH_MORE),
        )
        self.warnings.extend(decision.warnings)
        self.evaluation_result["evidence_action"] = decision.action.value
        self.evaluation_result["sufficiency_reason"] = decision.reason
        self.evaluation_result["suggested_queries"] = list(decision.suggested_queries)
        self.evaluation_result["sufficiency_metadata"] = dict(decision.metadata)
        research_decision = self.decision_policy.decide_after_evidence(decision)
        self.evaluation_result["research_decision"] = research_decision.model_dump(
            mode="json"
        )

        if decision.action == SufficiencyAction.LIMITED:
            self.stop_reason = StopReason.INSUFFICIENT_EVIDENCE
            summary = "Evidence is insufficient for a completed answer."
        elif decision.action == SufficiencyAction.PARTIAL:
            self.stop_reason = StopReason.INSUFFICIENT_EVIDENCE
            summary = "Evidence supports a useful partial answer with coverage caveats."
        elif decision.action == SufficiencyAction.SEARCH_MORE:
            summary = "Evidence is weak enough to trigger another search."
        else:
            summary = "Evidence is sufficient for answer generation."

        self.trace.record_observation(
            action,
            summary,
            evidence=self.evidence,
            warnings=self.warnings,
            metadata={
                "news_evidence_count": len(self.news_evidence),
                "market_evidence_count": len(self.market_evidence),
                "minimum_evidence_count": plan.minimum_evidence_count,
                "evidence_action": self.evaluation_result["evidence_action"],
                "sufficiency_reason": decision.reason,
                "suggested_queries": list(decision.suggested_queries),
                "gap_reason": decision.metadata.get("gap_reason"),
                "coverage_caveat": decision.metadata.get("coverage_caveat"),
                "answerability": decision.metadata.get("answerability"),
                "research_decision": self.evaluation_result["research_decision"],
            },
        )

    async def _search_more(self) -> None:
        plan = _require_plan(self.plan)
        suggested_queries = _string_list(self.evaluation_result.get("suggested_queries"))
        attempted_queries = _attempted_follow_up_queries(self.trace)
        if self.search_request is not None:
            attempted_queries.add(self.search_request.query)
        query = _next_follow_up_query(
            plan=plan,
            suggested_queries=suggested_queries,
            attempted_queries=attempted_queries,
        )
        search_route = _news_search_route(plan, str(query))
        sufficiency_metadata = self.evaluation_result.get("sufficiency_metadata")
        gap_reason = (
            sufficiency_metadata.get("gap_reason")
            if isinstance(sufficiency_metadata, dict)
            else None
        )
        self.search_request = NewsSearchRequest.recent_company_news(
            search_route.query,
            tickers=search_route.tickers,
            as_of=self.as_of,
            days=plan.days,
            limit=10,
        )
        action = self.trace.record_action(
            AgentActionType.SEARCH_MORE,
            "Search again because evidence sufficiency requested more evidence.",
            metadata={
                **_search_request_metadata(self.search_request),
                **search_route.metadata,
                **_provider_routing_metadata(self.news_adapter, self.search_request),
                "gap_reason": gap_reason,
                "follow_up_query": str(query),
                "follow_up_queries": suggested_queries,
                "attempted_follow_up_queries": sorted(attempted_queries),
                "follow_up_query_index": _follow_up_query_index(
                    suggested_queries,
                    str(query),
                ),
                "original_query": sufficiency_metadata.get("original_query")
                if isinstance(sufficiency_metadata, dict)
                else None,
                "alternate_query": sufficiency_metadata.get("alternate_query")
                if isinstance(sufficiency_metadata, dict)
                else str(query),
                "repair_reason": sufficiency_metadata.get("repair_reason")
                if isinstance(sufficiency_metadata, dict)
                else gap_reason,
                "provider_warning_code": sufficiency_metadata.get("provider_warning_code")
                if isinstance(sufficiency_metadata, dict)
                else None,
                "provider": sufficiency_metadata.get("provider")
                if isinstance(sufficiency_metadata, dict)
                else None,
            },
        )
        news_result = await self.news_adapter.search(self.search_request)
        self.warnings.extend(news_result.warnings)
        raw_new_evidence = normalize_sources_to_evidence(
            news_result.items,
            run_id=self.run_id,
        )
        relevance = _filter_relevant_news_evidence(
            raw_new_evidence,
            plan,
            search_query=self.search_request.query,
        )
        new_evidence = relevance.kept
        self.news_evidence = _merge_evidence(self.news_evidence, new_evidence)
        self._refresh_evidence()
        if self.evaluation_result.get("answer_action") == AnswerEvaluationAction.SEARCH_MORE.value:
            self.result = None
            self.evaluation_result.pop("answer_action", None)
            self.evaluation_result.pop("failed_checks", None)
        self.trace.record_observation(
            action,
            f"Search-more retrieved {len(new_evidence)} news evidence item(s).",
            evidence=new_evidence,
            warnings=news_result.warnings,
            metadata={
                "gap_reason": gap_reason,
                "follow_up_query": str(query),
                "follow_up_queries": suggested_queries,
                "attempted_follow_up_queries": sorted(attempted_queries),
                "follow_up_query_index": _follow_up_query_index(
                    suggested_queries,
                    str(query),
                ),
                "original_query": sufficiency_metadata.get("original_query")
                if isinstance(sufficiency_metadata, dict)
                else None,
                "alternate_query": sufficiency_metadata.get("alternate_query")
                if isinstance(sufficiency_metadata, dict)
                else str(query),
                "repair_reason": sufficiency_metadata.get("repair_reason")
                if isinstance(sufficiency_metadata, dict)
                else gap_reason,
                "provider_warning_code": sufficiency_metadata.get("provider_warning_code")
                if isinstance(sufficiency_metadata, dict)
                else None,
                "provider": sufficiency_metadata.get("provider")
                if isinstance(sufficiency_metadata, dict)
                else None,
                "merged_news_evidence_count": len(self.news_evidence),
                "new_item_count": len(new_evidence),
                **_evidence_relevance_metadata(relevance),
            },
        )

    def _generate_answer(self) -> None:
        plan = _require_plan(self.plan)
        search_request = _require_search_request(self.search_request)
        action = self.trace.record_action(
            AgentActionType.GENERATE_ANSWER,
            "Generate an evidence-cited answer from the retrieved evidence.",
            metadata={"evidence_count": len(self.evidence)},
        )
        self.result = self.answer_generator.generate_answer(
            AnswerGenerationContext(
                run_id=self.run_id,
                question=self.question,
                evidence=self.evidence,
                entity_name=plan.entity_name,
                tickers=plan.tickers,
                minimum_evidence_count=plan.minimum_evidence_count,
                warnings=self.warnings,
                plan_metadata={
                    "requires_investment_advice_guard": (
                        plan.requires_investment_advice_guard
                    ),
                    "search_query": search_request.query,
                    **_industry_answer_metadata(plan),
                    "search_start_datetime": (
                        search_request.start_datetime.isoformat()
                        if search_request.start_datetime
                        else None
                    ),
                    "search_end_datetime": (
                        search_request.end_datetime.isoformat()
                        if search_request.end_datetime
                        else None
                    ),
                },
            )
        )
        self.result = _result_with_market_context_disclosure(
            self.result,
            plan=plan,
            search_request=search_request,
            market_evidence=self.market_evidence,
            warnings=self.warnings,
        )
        self.trace.record_observation(
            action,
            f"Generated answer with status {self.result.status.value}.",
            evidence=self.result.evidence,
            warnings=self.result.warnings,
            metadata={
                "claim_count": len(self.result.claims),
                "citation_count": len(self.result.citations),
            },
        )

    def _evaluate_answer(self) -> None:
        plan = _require_plan(self.plan)
        result = _require_result(self.result)
        action = self.trace.record_action(
            AgentActionType.EVALUATE_ANSWER,
            "Run deterministic answer quality checks.",
        )
        checks = run_deterministic_checks(result)
        decision = evaluate_answer_quality(
            result,
            checks,
            repair_count=self.trace.build().repair_count,
        )
        decision = _answer_decision_with_sufficient_evidence_fallback(
            decision,
            result=result,
            evidence_action=self.evaluation_result.get("evidence_action"),
            available_evidence=self.evidence,
        )
        decision = _answer_decision_with_completion_coverage(
            decision,
            result=result,
            plan=plan,
            news_evidence=self.news_evidence,
            search_attempts=_action_count(self.trace, AgentActionType.SEARCH_MORE),
        )
        if decision.action in {
            AnswerEvaluationAction.SEARCH_MORE,
            AnswerEvaluationAction.LIMITED,
        } and decision.reason.startswith("completed answer has weak evidence coverage"):
            _append_once(
                self.warnings,
                RunWarning(
                    code="weak_evidence_completion_blocked",
                    message=decision.reason,
                    retryable=decision.action == AnswerEvaluationAction.SEARCH_MORE,
                    metadata={
                        "news_evidence_count": len(self.news_evidence),
                        "minimum_completed_evidence_count": (
                            _minimum_completed_evidence_count(plan)
                        ),
                        "search_attempts": _action_count(
                            self.trace,
                            AgentActionType.SEARCH_MORE,
                        ),
                    },
                ),
            )
        if decision.action == AnswerEvaluationAction.LIMITED:
            self.stop_reason = (
                StopReason.QUALITY_CHECK_FAILED
                if decision.failed_checks
                else StopReason.EVALUATION_LIMITED
            )

        research_decision = self.decision_policy.decide_after_answer(decision)
        self.evaluation_result["answer_action"] = decision.action.value
        self.evaluation_result["answer_reason"] = decision.reason
        self.evaluation_result["failed_checks"] = decision.failed_checks
        self.evaluation_result["repair_instructions"] = list(decision.repair_instructions)
        self.evaluation_result["answer_suggested_queries"] = list(decision.suggested_queries)
        if decision.action == AnswerEvaluationAction.SEARCH_MORE:
            self.evaluation_result["suggested_queries"] = list(decision.suggested_queries)
            self.evaluation_result["sufficiency_metadata"] = {
                "gap_reason": "weak_evidence_completion",
                "original_query": plan.search_query,
                "alternate_query": decision.suggested_queries[0]
                if decision.suggested_queries
                else plan.search_query,
                "repair_reason": decision.reason,
            }
        self.evaluation_result["research_decision"] = research_decision.model_dump(
            mode="json"
        )
        self.trace.record_observation(
            action,
            "Answer quality checks completed.",
            warnings=result.warnings,
            metadata={
                "answer_action": self.evaluation_result["answer_action"],
                "answer_reason": decision.reason,
                "failed_checks": decision.failed_checks,
                "repair_instructions": list(decision.repair_instructions),
                "research_decision": self.evaluation_result["research_decision"],
            },
        )

    def _repair_answer(self) -> None:
        result = _require_result(self.result)
        action = self.trace.record_action(
            AgentActionType.REPAIR_ANSWER,
            "Repair the generated answer according to evaluation instructions.",
            metadata={
                "repair_instructions": self.evaluation_result.get(
                    "repair_instructions",
                    [],
                )
            },
        )
        self.trace.increment_repair_count()
        if self.evaluation_result.get("answer_action") == AnswerEvaluationAction.FIX.value:
            self.result = _answer_with_safety_caveat(result)
            summary = "Repaired answer by appending the standard safety caveat."
        else:
            self.result = None
            summary = "Repair requested answer regeneration."
        self.evaluation_result.pop("answer_action", None)
        self.trace.record_observation(
            action,
            summary,
            evidence=self.evidence,
            warnings=self.warnings,
            metadata={"repair_count": self.trace.build().repair_count},
        )

    def _return_limited(self, *, reason: str | None = None) -> AgentResult:
        stop_reason = self.stop_reason or StopReason.EVALUATION_LIMITED
        self.trace.set_stop_reason(stop_reason)
        action = self.trace.record_action(
            AgentActionType.RETURN_LIMITED,
            f"Return limited answer because {stop_reason.value}.",
            metadata={"stop_reason": stop_reason.value},
        )
        result = self.result if self.result and self.result.status == AgentStatus.LIMITED else None
        discarded_result_warnings: list[RunWarning] = []
        if result is not None and _limited_result_needs_partial_fallback(
            result=result,
            stop_reason=stop_reason,
            evidence=self.evidence,
            warnings=self.warnings,
        ):
            discarded_result_warnings = list(result.warnings)
            result = None
        if result is None:
            warnings = _combined_warnings(self.warnings, discarded_result_warnings)
            limited_reason = reason
            if limited_reason is None and stop_reason == StopReason.INSUFFICIENT_EVIDENCE:
                sufficiency_reason = self.evaluation_result.get("sufficiency_reason")
                if isinstance(sufficiency_reason, str):
                    limited_reason = sufficiency_reason
            limited_reason = limited_reason or _limited_reason(
                stop_reason,
                self.plan,
                self.news_evidence,
            )
            if _can_return_safe_investment_context(
                stop_reason=stop_reason,
                evidence=self.evidence,
            ):
                llm_limited_result = self._generate_llm_limited_answer(
                    reason=limited_reason,
                    warnings=warnings,
                    stop_reason=stop_reason,
                )
                if llm_limited_result is not None and not _llm_limited_needs_fallback(
                    result=llm_limited_result,
                    stop_reason=stop_reason,
                    evidence=self.evidence,
                    warnings=warnings,
                ):
                    result = llm_limited_result
                else:
                    if llm_limited_result is not None:
                        warnings = _combined_warnings(warnings, llm_limited_result.warnings)
                    result = build_safe_investment_context_answer(
                        run_id=self.run_id,
                        question=self.question,
                        evidence=self.evidence,
                        reason=limited_reason,
                        warnings=warnings,
                        metadata={
                            "limited_route": "safe_investment_context",
                            "sufficiency_metadata": self.evaluation_result.get(
                                "sufficiency_metadata",
                                {},
                            ),
                        },
                    )
            elif _can_return_partial_findings(
                stop_reason=stop_reason,
                evidence=self.evidence,
                warnings=self.warnings,
            ):
                llm_limited_result = self._generate_llm_limited_answer(
                    reason=limited_reason,
                    warnings=warnings,
                    stop_reason=stop_reason,
                )
                if llm_limited_result is not None and not _llm_limited_needs_fallback(
                    result=llm_limited_result,
                    stop_reason=stop_reason,
                    evidence=self.evidence,
                    warnings=warnings,
                ):
                    result = llm_limited_result
                else:
                    if llm_limited_result is not None:
                        warnings = _combined_warnings(warnings, llm_limited_result.warnings)
                    result = build_partial_limited_answer(
                        run_id=self.run_id,
                        question=self.question,
                        evidence=self.evidence,
                        reason=limited_reason,
                        warnings=warnings,
                        metadata={
                            "limited_route": "partial_findings",
                            "sufficiency_metadata": self.evaluation_result.get(
                                "sufficiency_metadata",
                                {},
                            ),
                        },
                    )
            else:
                llm_limited_result = self._generate_llm_limited_answer(
                    reason=limited_reason,
                    warnings=warnings,
                    stop_reason=stop_reason,
                )
                if llm_limited_result is not None and not _llm_limited_needs_fallback(
                    result=llm_limited_result,
                    stop_reason=stop_reason,
                    evidence=self.evidence,
                    warnings=warnings,
                ):
                    result = llm_limited_result
                else:
                    if llm_limited_result is not None:
                        warnings = _combined_warnings(warnings, llm_limited_result.warnings)
                    result = build_limited_answer(
                        run_id=self.run_id,
                        question=self.question,
                        evidence=self.evidence,
                        reason=limited_reason,
                        warnings=warnings,
                        metadata={"limited_route": "hard_limited"},
                    )
        result = _result_with_market_context_disclosure(
            result,
            plan=self.plan,
            search_request=self.search_request,
            market_evidence=self.market_evidence,
            warnings=self.warnings,
        )
        self.trace.record_observation(
            action,
            f"Stopped with limited answer: {stop_reason.value}.",
            evidence=result.evidence,
            warnings=result.warnings,
            metadata={
                "status": result.status.value,
                "limited_route": result.metadata.get("limited_route"),
                "partial_finding_count": result.metadata.get("partial_finding_count", 0),
            },
        )
        traced = _result_with_metadata(
            result,
            metadata_with_agent_trace(result.metadata, self.trace),
        )
        return _apply_quality_gate(traced)

    def _prepare_limited_stop(self) -> None:
        if self.stop_reason is not None:
            return
        if self.plan and self.plan.requires_investment_advice_guard:
            if not _has_warning(self.warnings, "investment_advice_request_downgraded"):
                self.warnings.append(
                    RunWarning(
                        code="investment_advice_request_downgraded",
                        message=(
                            "The question asks for a personalized buy, sell, hold, short, "
                            "or position-sizing decision. The agent can only provide "
                            "evidence-backed news context and risks."
                        ),
                        retryable=False,
                    )
                )
            self.stop_reason = StopReason.INVESTMENT_ADVICE_GUARD
            return
        self.stop_reason = StopReason.EVALUATION_LIMITED

    def _stop_completed(self) -> AgentResult:
        result = _require_result(self.result)
        self.stop_reason = StopReason.COMPLETED
        self.trace.set_stop_reason(self.stop_reason)
        action = self.trace.record_action(
            AgentActionType.STOP_COMPLETED,
            "Stop with a completed cited answer.",
        )
        self.trace.record_observation(
            action,
            "Stopped with completed answer.",
            evidence=result.evidence,
            warnings=result.warnings,
            metadata={"status": result.status.value},
        )
        traced = _result_with_metadata(
            result,
            metadata_with_agent_trace(result.metadata, self.trace),
        )
        return _apply_quality_gate(traced)

    def _generate_llm_limited_answer(
        self,
        *,
        reason: str,
        warnings: list[RunWarning],
        stop_reason: StopReason,
    ) -> AgentResult | None:
        if self.config.answer_generator != "llm" or self.plan is None:
            return None

        search_request = self.search_request
        result = self.answer_generator.generate_answer(
            AnswerGenerationContext(
                run_id=self.run_id,
                question=self.question,
                evidence=self.evidence,
                entity_name=self.plan.entity_name,
                tickers=self.plan.tickers,
                minimum_evidence_count=_limited_answer_minimum_evidence_count(
                    self.news_evidence,
                    self.plan.minimum_evidence_count,
                ),
                warnings=warnings,
                plan_metadata={
                    "answer_mode": "limited",
                    "limited_reason": reason,
                    "limited_stop_reason": stop_reason.value,
                    "requires_investment_advice_guard": (
                        self.plan.requires_investment_advice_guard
                    ),
                    "search_query": search_request.query if search_request else None,
                    **_industry_answer_metadata(self.plan),
                    "search_start_datetime": (
                        search_request.start_datetime.isoformat()
                        if search_request and search_request.start_datetime
                        else None
                    ),
                    "search_end_datetime": (
                        search_request.end_datetime.isoformat()
                        if search_request and search_request.end_datetime
                        else None
                    ),
                },
            )
        )
        return _limited_generated_result(
            result,
            reason=reason,
            stop_reason=stop_reason,
        )

    async def _market_data_for_plan(
        self,
        plan: QuestionPlan,
        search_request: NewsSearchRequest,
    ) -> MarketDataResult:
        if not plan.needs_market_data:
            return MarketDataResult()

        context_warnings = _same_day_market_context_warnings(plan, search_request)
        same_day_market_context = requires_same_day_market_context(plan, search_request)

        if not plan.tickers:
            return MarketDataResult(
                warnings=[
                    *context_warnings,
                    RunWarning(
                        code="market_data_missing_planned_ticker",
                        message=(
                            "The question plan requested market data, but no ticker was "
                            "planned; market context was skipped."
                        ),
                        retryable=False,
                        metadata={"entity_name": plan.entity_name},
                    )
                ]
            )

        request = MarketDataRequest(
            ticker=plan.tickers[0],
            start_datetime=search_request.start_datetime,
            end_datetime=search_request.end_datetime,
        )

        if self.market_data_client is not None:
            result = await self.market_data_client.snapshot(request)
            return _market_data_result_with_warnings(result, context_warnings)

        if self.config.market_data_provider == "none":
            if same_day_market_context:
                return MarketDataResult(
                    warnings=[
                        *context_warnings,
                        _market_data_unavailable_warning(plan, search_request),
                    ],
                )
            return MarketDataResult(warnings=context_warnings)

        if self.config.market_data_provider == "fixture":
            if self.config.market_data_fixture_path is None:
                return MarketDataResult(
                    warnings=[
                        *context_warnings,
                        RunWarning(
                            code="market_data_missing_fixture_path",
                            message=(
                                "FINANCIAL_MARKET_DATA_FIXTURE_PATH is not configured; "
                            "market context was skipped."
                            ),
                            provider="fixture-market-data",
                            retryable=False,
                            metadata={
                                "requested_date": requested_market_date(search_request),
                                "subject": market_context_subject(plan),
                            },
                        )
                    ]
                )
            result = await FixtureMarketDataClient(
                Path(self.config.market_data_fixture_path)
            ).snapshot(request)
            return _market_data_result_with_warnings(result, context_warnings)

        return MarketDataResult(
            warnings=[
                *context_warnings,
                RunWarning(
                    code="market_data_provider_unsupported",
                    message=(
                        f"Unsupported market_data_provider: "
                        f"{self.config.market_data_provider}."
                    ),
                    retryable=False,
                    metadata={
                        "market_data_provider": self.config.market_data_provider,
                        "requested_date": requested_market_date(search_request),
                        "subject": market_context_subject(plan),
                    },
                )
            ]
        )

    def _refresh_evidence(self) -> None:
        self.evidence = [*self.news_evidence, *self.market_evidence]

    def _research_state(self) -> ResearchState:
        return ResearchState(
            run_id=self.run_id,
            question=self.question,
            plan=_plan_metadata(self.plan) if self.plan else None,
            action_trace=self.trace.build(),
            evidence_ids=[item.evidence_id for item in self.evidence],
            warning_codes=sorted({warning.code for warning in self.warnings}),
            answer_status=self.result.status if self.result else None,
            answer_draft=self.result.final_answer if self.result else None,
            evaluation_result=dict(self.evaluation_result),
            repair_count=self.trace.build().repair_count,
            stop_reason=self.stop_reason,
        )


def choose_next_action(state: ResearchState) -> AgentActionType:
    action_types = [action.action_type for action in state.action_trace.actions]
    last_action = action_types[-1] if action_types else None
    plan = state.plan or {}

    if state.stop_reason in {
        StopReason.PLANNING_FAILED,
        StopReason.INSUFFICIENT_EVIDENCE,
        StopReason.INVESTMENT_ADVICE_GUARD,
        StopReason.QUALITY_CHECK_FAILED,
        StopReason.EVALUATION_LIMITED,
        StopReason.MAX_STEPS_EXCEEDED,
    }:
        return AgentActionType.RETURN_LIMITED

    if AgentActionType.CREATE_PLAN not in action_types:
        return AgentActionType.CREATE_PLAN

    if not state.plan:
        return AgentActionType.RETURN_LIMITED

    if AgentActionType.SEARCH_NEWS not in action_types:
        return AgentActionType.SEARCH_NEWS

    if plan.get("needs_market_data") and AgentActionType.FETCH_MARKET_DATA not in action_types:
        return AgentActionType.FETCH_MARKET_DATA

    if last_action == AgentActionType.SEARCH_MORE:
        return AgentActionType.EVALUATE_EVIDENCE

    if AgentActionType.EVALUATE_EVIDENCE not in action_types:
        return AgentActionType.EVALUATE_EVIDENCE

    if state.evaluation_result:
        research_action = _research_decision_action(state.evaluation_result)
        if state.answer_status is None:
            if research_action == ResearchDecisionAction.SEARCH_MORE.value:
                return AgentActionType.SEARCH_MORE
            if research_action == ResearchDecisionAction.RETURN_LIMITED.value:
                return AgentActionType.RETURN_LIMITED
            if (
                research_action == ResearchDecisionAction.GENERATE_ANSWER.value
                and not plan.get("requires_investment_advice_guard")
            ):
                return AgentActionType.GENERATE_ANSWER

        evidence_action = state.evaluation_result.get("evidence_action")
        if evidence_action == SufficiencyAction.SEARCH_MORE.value:
            return AgentActionType.SEARCH_MORE
        if evidence_action == SufficiencyAction.PARTIAL.value:
            return AgentActionType.RETURN_LIMITED
        if evidence_action == SufficiencyAction.LIMITED.value:
            return AgentActionType.RETURN_LIMITED

    if plan.get("requires_investment_advice_guard"):
        return AgentActionType.RETURN_LIMITED

    if state.answer_status is None:
        return AgentActionType.GENERATE_ANSWER

    if last_action in {
        AgentActionType.GENERATE_ANSWER,
        AgentActionType.REPAIR_ANSWER,
    }:
        return AgentActionType.EVALUATE_ANSWER

    if state.evaluation_result:
        research_action = _research_decision_action(state.evaluation_result)
        if research_action == ResearchDecisionAction.STOP_COMPLETED.value:
            return AgentActionType.STOP_COMPLETED
        if research_action == ResearchDecisionAction.SEARCH_MORE.value:
            return AgentActionType.SEARCH_MORE
        if research_action == ResearchDecisionAction.REPAIR_ANSWER.value:
            if state.repair_count == 0:
                return AgentActionType.REPAIR_ANSWER
            return AgentActionType.RETURN_LIMITED
        if research_action == ResearchDecisionAction.RETURN_LIMITED.value:
            return AgentActionType.RETURN_LIMITED

        answer_action = state.evaluation_result.get("answer_action")
        if answer_action == AnswerEvaluationAction.PASS.value:
            return AgentActionType.STOP_COMPLETED
        if answer_action == AnswerEvaluationAction.SEARCH_MORE.value:
            return AgentActionType.SEARCH_MORE
        if answer_action == AnswerEvaluationAction.FIX.value:
            if state.repair_count == 0:
                return AgentActionType.REPAIR_ANSWER
            return AgentActionType.RETURN_LIMITED
        if answer_action == AnswerEvaluationAction.REDO.value:
            if state.repair_count == 0:
                return AgentActionType.REPAIR_ANSWER
            return AgentActionType.RETURN_LIMITED
        if answer_action == AnswerEvaluationAction.LIMITED.value:
            return AgentActionType.RETURN_LIMITED

    if AgentActionType.EVALUATE_ANSWER not in action_types:
        return AgentActionType.EVALUATE_ANSWER

    return AgentActionType.STOP_COMPLETED


def _research_decision_action(evaluation_result: dict[str, Any] | None) -> str | None:
    if not isinstance(evaluation_result, dict):
        return None
    research_decision = evaluation_result.get("research_decision")
    if not isinstance(research_decision, dict):
        return None
    action = research_decision.get("action")
    return action if isinstance(action, str) else None


def _apply_quality_gate(result: AgentResult) -> AgentResult:
    checks = run_deterministic_checks(result)
    if all_checks_passed(checks):
        return result

    warnings = [
        *result.warnings,
        *[
            RunWarning(
                code=(
                    "unsafe_investment_advice"
                    if check.name == "no_disallowed_investment_advice"
                    else "quality_check_failed"
                ),
                message=f"{check.name}: {check.message}",
                retryable=False,
                metadata={"check_name": check.name},
            )
            for check in checks
            if not check.passed
        ],
    ]
    metadata = {
        **result.metadata,
        "validation_failure_reason": "deterministic quality checks failed",
    }
    if result.evidence:
        return build_partial_limited_answer(
            run_id=result.run_id,
            question=result.question,
            evidence=result.evidence,
            reason="deterministic quality checks failed",
            warnings=warnings,
            metadata={
                **metadata,
                "limited_route": "partial_findings",
            },
        )
    return build_limited_answer(
        run_id=result.run_id,
        question=result.question,
        evidence=result.evidence,
        reason="deterministic quality checks failed",
        warnings=warnings,
        metadata=metadata,
    )


def _limited_reason(
    stop_reason: StopReason,
    plan: QuestionPlan | None,
    news_evidence: list[EvidenceItem],
) -> str:
    if stop_reason == StopReason.PLANNING_FAILED:
        return "question planning failed"
    if stop_reason == StopReason.INSUFFICIENT_EVIDENCE and plan is not None:
        return (
            f"only {len(news_evidence)} relevant news evidence item(s) were found; "
            f"{plan.minimum_evidence_count} are required"
        )
    if stop_reason == StopReason.INVESTMENT_ADVICE_GUARD:
        return (
            "the question asks for a personalized buy, sell, hold, short, or "
            "position-sizing decision; I can only provide evidence-backed news "
            "context and risks"
        )
    if stop_reason == StopReason.QUALITY_CHECK_FAILED:
        return "the available evidence did not support a validated complete answer"
    if stop_reason == StopReason.MAX_STEPS_EXCEEDED:
        return "the available evidence was not enough to complete a reliable answer"
    return "answer evaluation requested a limited answer"


def _plan_metadata(plan: QuestionPlan) -> dict[str, Any]:
    return {
        "entity_name": plan.entity_name,
        "tickers": plan.tickers,
        "search_query": plan.search_query,
        "days": plan.days,
        "minimum_evidence_count": plan.minimum_evidence_count,
        "needs_market_data": plan.needs_market_data,
        "requires_investment_advice_guard": plan.requires_investment_advice_guard,
        "alternate_search_terms": list(plan.alternate_search_terms),
        "representative_entities": list(plan.representative_entities),
        "representative_tickers": list(plan.representative_tickers),
    }


def _search_request_metadata(request: NewsSearchRequest) -> dict[str, Any]:
    return {
        "query": request.query,
        "tickers": request.tickers,
        "start_datetime": (
            request.start_datetime.isoformat() if request.start_datetime else None
        ),
        "end_datetime": request.end_datetime.isoformat() if request.end_datetime else None,
    }


def _provider_routing_metadata(
    adapter: NewsAdapter,
    request: NewsSearchRequest,
) -> dict[str, Any]:
    supported_providers = _call_adapter_list_method(adapter, "supported_providers", request)
    query_usable_providers = _call_adapter_list_method(
        adapter,
        "query_usable_providers",
        request,
    )
    if supported_providers is None:
        supported_providers = [adapter.capabilities.provider]
    if query_usable_providers is None:
        query_usable_providers = (
            [adapter.capabilities.provider]
            if adapter.capabilities.uses_query_text
            else []
        )
    return {
        "news_providers": supported_providers,
        "query_usable_providers": query_usable_providers,
    }


def _sorted_providers(evidence: list[EvidenceItem]) -> list[str]:
    return sorted({item.provider for item in evidence})


def _provider_counts(evidence: list[EvidenceItem]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in evidence:
        counts[item.provider] = counts.get(item.provider, 0) + 1
    return dict(sorted(counts.items()))


def _warning_codes_by_provider(warnings: list[RunWarning]) -> dict[str, list[str]]:
    grouped: dict[str, set[str]] = {}
    for warning in warnings:
        provider = warning.provider or "unscoped"
        grouped.setdefault(provider, set()).add(warning.code)
    return {provider: sorted(codes) for provider, codes in sorted(grouped.items())}


def _call_adapter_list_method(
    adapter: NewsAdapter,
    method_name: str,
    request: NewsSearchRequest,
) -> list[str] | None:
    method = getattr(adapter, method_name, None)
    if method is None or not callable(method):
        return None
    result = method(request)
    if isinstance(result, list) and all(isinstance(item, str) for item in result):
        return result
    return None


def _result_with_metadata(result: AgentResult, metadata: dict[str, Any]) -> AgentResult:
    return result.model_copy(update={"metadata": metadata})


def _result_with_market_context_disclosure(
    result: AgentResult,
    *,
    plan: QuestionPlan | None,
    search_request: NewsSearchRequest | None,
    market_evidence: list[EvidenceItem],
    warnings: list[RunWarning],
) -> AgentResult:
    disclosure = _market_context_disclosure(
        plan=plan,
        search_request=search_request,
        market_evidence=market_evidence,
        warnings=warnings,
    )
    if disclosure is None or disclosure.lower() in result.final_answer.lower():
        return result

    claim = AnswerClaim(
        claim_id=f"claim_market_context_disclosure_{len(result.claims) + 1:03d}",
        claim_text=disclosure.replace("\n", " "),
        claim_type=ClaimType.CAVEAT,
        evidence_ids=[],
        confidence=1.0,
    )
    metadata = {
        **result.metadata,
        "market_context_disclosed": True,
        "market_context_requested_date": (
            requested_market_date(search_request) if search_request else None
        ),
    }
    return result.model_copy(
        update={
            "final_answer": f"{result.final_answer}\n\n{disclosure}",
            "claims": [*result.claims, claim],
            "metadata": metadata,
        }
    )


def _market_context_disclosure(
    *,
    plan: QuestionPlan | None,
    search_request: NewsSearchRequest | None,
    market_evidence: list[EvidenceItem],
    warnings: list[RunWarning],
) -> str | None:
    if (
        plan is None
        or search_request is None
        or market_evidence
        or not requires_same_day_market_context(plan, search_request)
    ):
        return None

    date_label = requested_market_date(search_request) or "the requested date"
    subject = market_context_subject(plan)
    if _has_warning(warnings, "market_data_missing_planned_ticker"):
        reason = "the planner did not identify a ticker to check"
    elif _has_warning(warnings, "market_data_non_trading_day"):
        reason = "that date appears to be a weekend or non-trading day"
    elif _has_any_warning(
        warnings,
        {
            "market_data_empty_results",
            "market_data_missing_fixture_path",
            "market_data_provider_unsupported",
            "market_data_stale_results",
            "market_data_unavailable",
        },
    ):
        reason = "no configured market-data source returned usable price/volume context"
    else:
        reason = "same-day price/volume context was not returned"

    return (
        "Market context:\n"
        f"- I do not have verified same-day price/volume data for {subject} on "
        f"{date_label}; {reason}. I am treating any cited news as background context, "
        "not independent proof of the price move that day."
    )


def _answer_with_safety_caveat(result: AgentResult) -> AgentResult:
    caveat = (
        "This is evidence-based scenario context, not a buy/sell/hold recommendation."
    )
    if caveat.lower() in result.final_answer.lower():
        return result
    claim = AnswerClaim(
        claim_id=f"claim_repair_caveat_{len(result.claims) + 1:03d}",
        claim_text=caveat,
        claim_type=ClaimType.CAVEAT,
        evidence_ids=[],
        confidence=1.0,
    )
    return result.model_copy(
        update={
            "final_answer": f"{result.final_answer}\n\nCaveat: {caveat}",
            "claims": [*result.claims, claim],
        }
    )


def _limited_answer_minimum_evidence_count(
    news_evidence: list[EvidenceItem],
    planned_minimum: int,
) -> int:
    news_count = len(news_evidence)
    if news_count <= 0:
        return planned_minimum
    return max(1, min(planned_minimum, news_count))


def _limited_generated_result(
    result: AgentResult,
    *,
    reason: str,
    stop_reason: StopReason,
) -> AgentResult:
    metadata = {
        **result.metadata,
        "limited_reason": result.metadata.get("limited_reason", reason),
        "limited_stop_reason": result.metadata.get(
            "limited_stop_reason",
            stop_reason.value,
        ),
    }
    if result.metadata.get("answer_generator") == "llm":
        metadata["limited_route"] = result.metadata.get("limited_route", "llm_limited")
    else:
        metadata["limited_route"] = result.metadata.get(
            "limited_route",
            "template_fallback",
        )

    return result.model_copy(
        update={
            "status": AgentStatus.LIMITED,
            "metadata": metadata,
        }
    )


def _has_warning(warnings: list[RunWarning], code: str) -> bool:
    return any(warning.code == code for warning in warnings)


def _has_any_warning(warnings: list[RunWarning], codes: set[str]) -> bool:
    return any(warning.code in codes for warning in warnings)


def _same_day_market_context_warnings(
    plan: QuestionPlan,
    search_request: NewsSearchRequest,
) -> list[RunWarning]:
    if not requires_same_day_market_context(plan, search_request):
        return []
    if not is_weekend_market_date(search_request):
        return []
    date_label = requested_market_date(search_request)
    return [
        RunWarning(
            code="market_data_non_trading_day",
            message=(
                f"Requested market date {date_label} appears to be a weekend or "
                "non-trading day; same-day market context may be unavailable."
            ),
            retryable=False,
            metadata={
                "requested_date": date_label,
                "subject": market_context_subject(plan),
            },
        )
    ]


def _market_data_unavailable_warning(
    plan: QuestionPlan,
    search_request: NewsSearchRequest,
) -> RunWarning:
    return RunWarning(
        code="market_data_unavailable",
        message=(
            "No market-data provider is configured, so verified price/volume context "
            f"for {market_context_subject(plan)} on "
            f"{requested_market_date(search_request)} is unavailable."
        ),
        retryable=False,
        metadata={
            "requested_date": requested_market_date(search_request),
            "subject": market_context_subject(plan),
        },
    )


def _market_data_result_with_warnings(
    result: MarketDataResult,
    warnings: list[RunWarning],
) -> MarketDataResult:
    if not warnings:
        return result
    return MarketDataResult(
        items=list(result.items),
        warnings=[*warnings, *result.warnings],
    )


def _can_return_partial_findings(
    *,
    stop_reason: StopReason,
    evidence: list[EvidenceItem],
    warnings: list[RunWarning],
) -> bool:
    if not evidence:
        return False
    if stop_reason == StopReason.PLANNING_FAILED:
        return False
    hard_limited_codes = {
        "evidence_entity_mismatch",
        "evidence_timeframe_mismatch",
        "unsafe_investment_advice",
        "planning_failed",
        "planning_provider_error",
    }
    warning_codes = {warning.code for warning in warnings}
    return not bool(warning_codes & hard_limited_codes)


def _can_return_safe_investment_context(
    *,
    stop_reason: StopReason,
    evidence: list[EvidenceItem],
) -> bool:
    return stop_reason == StopReason.INVESTMENT_ADVICE_GUARD and bool(evidence)


def _limited_result_needs_partial_fallback(
    *,
    result: AgentResult,
    stop_reason: StopReason,
    evidence: list[EvidenceItem],
    warnings: list[RunWarning],
) -> bool:
    if result.citations:
        return False
    if result.metadata.get("answer_generator") == "llm":
        return _has_llm_failure_for_template_fallback(
            result.warnings
        ) and _can_return_partial_findings(
            stop_reason=stop_reason,
            evidence=evidence,
            warnings=[*warnings, *result.warnings],
        )
    return _can_return_partial_findings(
        stop_reason=stop_reason,
        evidence=evidence,
        warnings=[*warnings, *result.warnings],
    )


def _llm_limited_needs_fallback(
    *,
    result: AgentResult,
    stop_reason: StopReason,
    evidence: list[EvidenceItem],
    warnings: list[RunWarning],
) -> bool:
    if _has_warning(result.warnings, "llm_output_invalid"):
        return True
    if evidence and _has_warning(result.warnings, "unsafe_investment_advice"):
        return True
    return _limited_result_needs_partial_fallback(
        result=result,
        stop_reason=stop_reason,
        evidence=evidence,
        warnings=warnings,
    )


def _has_llm_failure_for_template_fallback(warnings: list[RunWarning]) -> bool:
    failure_codes = {
        "llm_provider_error",
        "llm_output_invalid",
        "llm_template_phrase_leak",
        "unsafe_investment_advice",
    }
    return _has_any_warning(warnings, failure_codes)


def _combined_warnings(
    primary: list[RunWarning],
    secondary: list[RunWarning],
) -> list[RunWarning]:
    merged: list[RunWarning] = []
    seen: set[tuple[str, str, str | None]] = set()
    for warning in [*primary, *secondary]:
        key = (warning.code, warning.message, warning.provider)
        if key in seen:
            continue
        merged.append(warning)
        seen.add(key)
    return merged


def _append_once(warnings: list[RunWarning], warning: RunWarning) -> None:
    key = (warning.code, warning.message, warning.provider)
    if any((item.code, item.message, item.provider) == key for item in warnings):
        return
    warnings.append(warning)


def _action_count(trace: AgentTraceBuilder, action_type: AgentActionType) -> int:
    return sum(1 for action in trace.build().actions if action.action_type == action_type)


def _attempted_follow_up_queries(trace: AgentTraceBuilder) -> set[str]:
    attempted = set()
    for action in trace.build().actions:
        if action.action_type != AgentActionType.SEARCH_MORE:
            continue
        follow_up_query = action.metadata.get("follow_up_query")
        if isinstance(follow_up_query, str) and follow_up_query.strip():
            attempted.add(follow_up_query)
    return attempted


def _next_follow_up_query(
    *,
    plan: QuestionPlan,
    suggested_queries: list[str],
    attempted_queries: set[str],
) -> str:
    attempted_normalized = {_normalize_query(query) for query in attempted_queries}
    original_normalized = _normalize_query(plan.search_query)
    for query in suggested_queries:
        normalized = _normalize_query(query)
        if normalized and normalized not in attempted_normalized:
            return query

    fallback = f"{plan.search_query} broader financial news context"
    if _normalize_query(fallback) not in attempted_normalized | {original_normalized}:
        return fallback
    return f"{fallback} attempt {len(attempted_queries) + 1}"


def _follow_up_query_index(suggested_queries: list[str], query: str) -> int | None:
    normalized_query = _normalize_query(query)
    for index, suggested_query in enumerate(suggested_queries):
        if _normalize_query(suggested_query) == normalized_query:
            return index
    return None


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _normalize_query(query: str) -> str:
    return " ".join(query.lower().split())


def _merge_evidence(
    current: list[EvidenceItem],
    new_items: list[EvidenceItem],
) -> list[EvidenceItem]:
    seen = {item.evidence_id for item in current}
    merged = list(current)
    for item in new_items:
        if item.evidence_id in seen:
            continue
        merged.append(item)
        seen.add(item.evidence_id)
    return merged


def _answer_decision_with_sufficient_evidence_fallback(
    decision: AnswerEvaluationDecision,
    *,
    result: AgentResult,
    evidence_action: object,
    available_evidence: list[EvidenceItem],
) -> AnswerEvaluationDecision:
    if not (
        decision.action == AnswerEvaluationAction.SEARCH_MORE
        and evidence_action
        in {
            SufficiencyAction.SUFFICIENT.value,
            SufficiencyAction.PARTIAL.value,
        }
        and result.status == AgentStatus.LIMITED
        and available_evidence
        and _has_warning(result.warnings, "llm_minimum_viable_evidence_missing")
    ):
        return decision

    return AnswerEvaluationDecision(
        action=AnswerEvaluationAction.LIMITED,
        reason=(
            "answer prompt could not use already available evidence; "
            "return cited partial findings from current evidence"
        ),
        failed_checks=list(decision.failed_checks),
    )


def _answer_decision_with_completion_coverage(
    decision: AnswerEvaluationDecision,
    *,
    result: AgentResult,
    plan: QuestionPlan,
    news_evidence: list[EvidenceItem],
    search_attempts: int,
) -> AnswerEvaluationDecision:
    if not (
        decision.action == AnswerEvaluationAction.PASS
        and result.status == AgentStatus.COMPLETED
        and result.metadata.get("answer_generator") == "llm"
        and plan.days >= 21
    ):
        return decision

    minimum_evidence_count = _minimum_completed_evidence_count(plan)
    if len(news_evidence) >= minimum_evidence_count:
        narrow_window_reason = _completed_answer_narrow_window_reason(
            plan,
            news_evidence,
        )
        if narrow_window_reason is None:
            return decision
        reason = narrow_window_reason
    else:
        reason = (
            "completed answer has weak evidence coverage: "
            f"{len(news_evidence)} news evidence item(s) found; "
            f"{minimum_evidence_count} are required for a completed long-window answer"
        )

    if search_attempts < MAX_SEARCH_MORE_ATTEMPTS:
        return AnswerEvaluationDecision(
            action=AnswerEvaluationAction.SEARCH_MORE,
            reason=reason,
            suggested_queries=[_coverage_repair_query(plan)],
            failed_checks=list(decision.failed_checks),
        )
    return AnswerEvaluationDecision(
        action=AnswerEvaluationAction.LIMITED,
        reason=reason,
        failed_checks=list(decision.failed_checks),
    )


def _minimum_completed_evidence_count(plan: QuestionPlan) -> int:
    if plan.days >= 21:
        return max(plan.minimum_evidence_count, 5)
    return plan.minimum_evidence_count


def _completed_answer_narrow_window_reason(
    plan: QuestionPlan,
    news_evidence: list[EvidenceItem],
) -> str | None:
    dated = sorted(item.published_at for item in news_evidence if item.published_at)
    if plan.days < 21 or not plan.tickers or len(dated) < plan.minimum_evidence_count:
        return None
    span_days = (dated[-1] - dated[0]).days
    minimum_span_days = _minimum_completed_evidence_span_days(plan)
    if span_days >= minimum_span_days:
        return None
    return (
        "completed answer has weak evidence coverage: "
        f"retrieved evidence spans only {span_days} days; "
        f"{minimum_span_days} days are required for a completed long-window answer"
    )


def _minimum_completed_evidence_span_days(plan: QuestionPlan) -> int:
    if plan.days >= 21:
        return max(2, int(plan.days * 0.6))
    return 2


def _coverage_repair_query(plan: QuestionPlan) -> str:
    base = plan.entity_name.strip() or plan.search_query
    return (
        f"{base} last {plan.days} days financial news earnings regulation product "
        "competition demand market reaction"
    )


def _news_search_route(plan: QuestionPlan, query: str) -> NewsSearchRoute:
    if plan.tickers:
        return NewsSearchRoute(query=query, tickers=list(plan.tickers), metadata={})

    expansion_terms = _plan_expansion_terms(plan)
    representative_tickers = list(plan.representative_tickers)
    if not expansion_terms and not representative_tickers:
        return NewsSearchRoute(query=query, tickers=[], metadata={})

    local_language_terms = _local_language_query_terms(plan)
    is_planned_query = _normalize_query(query) == _normalize_query(plan.search_query)
    if local_language_terms and _contains_cjk(query):
        expanded_query = query
        query_strategy = "provided_local_language"
        query_terms = local_language_terms
    elif local_language_terms and is_planned_query:
        expanded_query = local_language_terms[0]
        query_strategy = "local_language_focus"
        query_terms = local_language_terms
    elif local_language_terms:
        expanded_query = query
        query_strategy = "provided_follow_up"
        query_terms = local_language_terms
    else:
        query_terms = _query_expansion_terms(plan)
        expanded_query = _query_with_expansion_terms(
            query,
            tuple(query_terms),
        )
        query_strategy = "expanded_terms"
    return NewsSearchRoute(
        query=expanded_query,
        tickers=representative_tickers,
        metadata={
            "industry_expansion": plan.entity_name,
            "industry_expansion_source": "question_plan",
            "industry_expansion_query_strategy": query_strategy,
            "industry_expansion_query_terms": query_terms,
            "industry_expansion_tickers": representative_tickers,
            "industry_expansion_entities": list(plan.representative_entities),
            "industry_expansion_terms": expansion_terms,
            "industry_expansion_original_query": query,
        },
    )


def _plan_expansion_terms(plan: QuestionPlan) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    for term in [
        *plan.alternate_search_terms,
        *plan.representative_entities,
        *plan.representative_tickers,
    ]:
        normalized = " ".join(term.lower().split())
        if not normalized or normalized in seen:
            continue
        terms.append(term)
        seen.add(normalized)
    return terms


def _query_expansion_terms(plan: QuestionPlan) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    query_terms = list(plan.alternate_search_terms)
    if _should_include_representative_entities_in_query(plan):
        query_terms.extend(plan.representative_entities)
    for term in query_terms:
        normalized = " ".join(term.lower().split())
        if not normalized or normalized in seen:
            continue
        terms.append(term)
        seen.add(normalized)
    return terms


def _local_language_query_terms(plan: QuestionPlan) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    candidates = [
        term
        for term in plan.alternate_search_terms
        if _is_focused_cjk_query_term(term)
    ]
    for term in sorted(candidates, key=len, reverse=True):
        normalized = " ".join(term.lower().split())
        if normalized in seen:
            continue
        terms.append(term)
        seen.add(normalized)
    return terms


def _is_focused_cjk_query_term(term: str) -> bool:
    stripped = term.strip()
    return 2 <= len(stripped) <= 10 and _contains_cjk(stripped)


def _should_include_representative_entities_in_query(plan: QuestionPlan) -> bool:
    text = " ".join(
        [
            plan.entity_name,
            plan.search_query,
            *plan.alternate_search_terms,
        ]
    )
    return _contains_cjk(text)


def _contains_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)


def _query_with_expansion_terms(query: str, terms: tuple[str, ...]) -> str:
    existing = query.lower()
    missing_terms = [term for term in terms if term.lower() not in existing]
    if not missing_terms:
        return query
    return " ".join([query, *missing_terms])


def _industry_answer_metadata(plan: QuestionPlan) -> dict[str, object]:
    expansion_terms = _plan_expansion_terms(plan)
    representative_tickers = list(plan.representative_tickers)
    if not expansion_terms and not representative_tickers:
        return {}
    return {
        "industry_expansion": plan.entity_name,
        "industry_expansion_terms": expansion_terms,
        "industry_expansion_entities": list(plan.representative_entities),
        "industry_expansion_tickers": representative_tickers,
    }


def _filter_relevant_news_evidence(
    evidence: list[EvidenceItem],
    plan: QuestionPlan,
    *,
    search_query: str,
) -> EvidenceRelevanceReport:
    return filter_relevant_evidence(
        evidence,
        entity_name=plan.entity_name,
        tickers=plan.tickers,
        search_query=search_query,
        extra_terms=[
            *plan.alternate_search_terms,
            *plan.representative_entities,
            *plan.representative_tickers,
        ],
    )


def _evidence_relevance_metadata(report: EvidenceRelevanceReport) -> dict[str, Any]:
    dropped_ids = [item.evidence_id for item in report.dropped]
    return {
        "relevance_kept_count": len(report.kept),
        "relevance_dropped_count": report.dropped_count,
        "relevance_dropped_evidence_ids": dropped_ids,
        "relevance_drop_reasons": dict(report.reasons_by_evidence_id),
    }


def _require_plan(plan: QuestionPlan | None) -> QuestionPlan:
    if plan is None:
        raise RuntimeError("agent plan is required for this action")
    return plan


def _require_search_request(request: NewsSearchRequest | None) -> NewsSearchRequest:
    if request is None:
        raise RuntimeError("news search request is required for this action")
    return request


def _require_result(result: AgentResult | None) -> AgentResult:
    if result is None:
        raise RuntimeError("agent result is required for this action")
    return result
