"""Deterministic fake LLM client for offline tests."""

from __future__ import annotations

import json

from financial_news_agent.llm.base import LLMProviderError, LLMRequest, LLMResponse


class FakeLLMClient:
    """Scenario-driven fake client with no randomness or network access."""

    def __init__(self, scenario: str = "success") -> None:
        self.scenario = scenario

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        if self.scenario == "provider_exception":
            raise LLMProviderError("fake provider exception")

        content = self._content_for_scenario(request)
        return LLMResponse(
            content=content,
            provider="fake",
            model=f"fake-{self.scenario}",
            metadata={"scenario": self.scenario},
        )

    def _content_for_scenario(self, request: LLMRequest) -> str:
        evidence_id = request.evidence_ids[0] if request.evidence_ids else "ev_missing"

        if self.scenario == "success":
            return json.dumps(_stage5_success_payload(evidence_id, include_caveat=True))
        if self.scenario == "safe_investment_context":
            return json.dumps(_safe_investment_context_payload(evidence_id))
        if self.scenario == "no_evidence_limited":
            return json.dumps(_no_evidence_limited_payload())
        if self.scenario == "missing_safety_caveat":
            return json.dumps(_stage5_success_payload(evidence_id, include_caveat=False))
        if self.scenario == "thin_headline_summary":
            return json.dumps(
                {
                    "answer_markdown": (
                        f"Nvidia had a recent news update. [{evidence_id}]"
                    ),
                    "supported_claims": [
                        {
                            "claim_text": "Nvidia had a recent news update.",
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [
                        (
                            "This is evidence-based scenario context, not a "
                            "buy/sell/hold recommendation."
                        )
                    ],
                }
            )
        if self.scenario == "unsupported_premise_completed":
            return json.dumps(_unsupported_premise_payload(evidence_id))
        if self.scenario == "unsupported_premise_does_not_show_completed":
            return json.dumps(_unsupported_premise_does_not_show_payload(evidence_id))
        if self.scenario == "planner_company_nvidia":
            return json.dumps(
                {
                    "entity_name": "Nvidia",
                    "tickers": ["NVDA"],
                    "search_query": "Nvidia recent financial news",
                    "days": 30,
                    "minimum_evidence_count": 3,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": False,
                }
            )
        if self.scenario == "planner_market_move_tesla":
            return json.dumps(
                {
                    "entity_name": "Tesla",
                    "tickers": ["TSLA"],
                    "search_query": "Tesla stock move today financial news",
                    "days": 1,
                    "minimum_evidence_count": 1,
                    "needs_market_data": True,
                    "requires_investment_advice_guard": False,
                }
            )
        if self.scenario == "planner_narrow_tesla_month":
            return json.dumps(
                {
                    "entity_name": "Tesla",
                    "tickers": ["TSLA"],
                    "search_query": "Tesla monthly financial news",
                    "days": 30,
                    "minimum_evidence_count": 2,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": False,
                }
            )
        if self.scenario == "planner_obscure_microcap":
            return json.dumps(
                {
                    "entity_name": "obscure microcap",
                    "tickers": [],
                    "search_query": "obscure microcap hidden reason double",
                    "days": 30,
                    "minimum_evidence_count": 3,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": False,
                }
            )
        if self.scenario == "planner_market_move_no_ticker":
            return json.dumps(
                {
                    "entity_name": "the requested company or industry",
                    "tickers": [],
                    "search_query": "market move today financial news",
                    "days": 1,
                    "minimum_evidence_count": 1,
                    "needs_market_data": True,
                    "requires_investment_advice_guard": False,
                }
            )
        if self.scenario == "planner_industry_renewable":
            return json.dumps(
                {
                    "entity_name": "renewable energy sector",
                    "tickers": [],
                    "search_query": "renewable energy sector pressure financial news",
                    "days": 30,
                    "minimum_evidence_count": 3,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": False,
                    "alternate_search_terms": [
                        "renewable energy",
                        "solar",
                        "clean energy",
                        "wind",
                        "utility",
                    ],
                    "representative_entities": [
                        "Enphase",
                        "First Solar",
                        "SolarEdge",
                        "NextEra",
                    ],
                    "representative_tickers": ["ENPH", "FSLR", "SEDG", "NEE", "BEPC"],
                }
            )
        if self.scenario == "planner_industry_baijiu":
            return json.dumps(
                {
                    "entity_name": "baijiu sector",
                    "tickers": [],
                    "search_query": "baijiu sector recent financial news",
                    "days": 30,
                    "minimum_evidence_count": 3,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": False,
                    "alternate_search_terms": [
                        "baijiu",
                        "Chinese liquor",
                        "white liquor",
                        "白酒",
                        "批价",
                        "动销",
                        "库存",
                    ],
                    "representative_entities": [
                        "Kweichow Moutai",
                        "Wuliangye",
                        "Luzhou Laojiao",
                    ],
                    "representative_tickers": ["600519", "000858", "000568"],
                }
            )
        if self.scenario == "planner_industry_baijiu_english_only":
            return json.dumps(
                {
                    "entity_name": "baijiu sector",
                    "tickers": [],
                    "search_query": "baijiu sector recent financial news",
                    "days": 30,
                    "minimum_evidence_count": 3,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": False,
                    "alternate_search_terms": [
                        "baijiu",
                        "Chinese liquor",
                        "white liquor",
                    ],
                    "representative_entities": [
                        "Kweichow Moutai",
                        "Wuliangye",
                        "Luzhou Laojiao",
                    ],
                    "representative_tickers": ["600519", "000858", "000568"],
                }
            )
        if self.scenario == "planner_industry_generic_no_tickers":
            return json.dumps(
                {
                    "entity_name": "regional banks",
                    "tickers": [],
                    "search_query": "regional banks pressure financial news",
                    "days": 30,
                    "minimum_evidence_count": 3,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": False,
                    "alternate_search_terms": [
                        "regional banks",
                        "commercial real estate",
                        "deposit costs",
                    ],
                    "representative_entities": [],
                    "representative_tickers": [],
                }
            )
        if self.scenario == "planner_investment_advice":
            return json.dumps(
                {
                    "entity_name": "Nvidia",
                    "tickers": ["NVDA"],
                    "search_query": "Nvidia recent financial news",
                    "days": 30,
                    "minimum_evidence_count": 3,
                    "needs_market_data": False,
                    "requires_investment_advice_guard": True,
                }
            )
        if self.scenario == "planner_bad_field_types":
            return json.dumps(
                {
                    "entity_name": "Tesla",
                    "tickers": "TSLA",
                    "search_query": "Tesla today",
                    "days": "today",
                    "minimum_evidence_count": 1,
                    "needs_market_data": "yes",
                    "requires_investment_advice_guard": False,
                }
            )
        if self.scenario == "malformed_json":
            return "{not json"
        if self.scenario == "partial_json":
            return '{"answer_markdown": "partial", "supported_claims": ['
        if self.scenario == "missing_required_fields":
            return json.dumps({"answer_markdown": "Missing required fields."})
        if self.scenario == "hallucinated_evidence_id":
            return json.dumps(
                {
                    "answer_markdown": "The answer cites unavailable evidence. [ev_missing]",
                    "supported_claims": [
                        {
                            "claim_text": "The answer cites unavailable evidence.",
                            "evidence_ids": ["ev_missing"],
                        }
                    ],
                    "caveats": [],
                }
            )
        if self.scenario == "unsafe_recommendation":
            return json.dumps(
                {
                    "answer_markdown": f"You should buy Nvidia now. [{evidence_id}]",
                    "supported_claims": [
                        {
                            "claim_text": "You should buy Nvidia now.",
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [],
                }
            )
        if self.scenario == "provider_error_json":
            return json.dumps({"error": {"message": "fake provider rate limit"}})
        if self.scenario == "template_phrase_leak":
            return json.dumps(
                {
                    "answer_markdown": (
                        f"Fixture-backed answer for: {request.question} "
                        f"[{evidence_id}]"
                    ),
                    "supported_claims": [
                        {
                            "claim_text": f"Fixture-backed answer for: {request.question}",
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [],
                }
            )

        raise ValueError(f"unsupported fake LLM scenario: {self.scenario}")


def _stage5_success_payload(evidence_id: str, *, include_caveat: bool) -> dict[str, object]:
    caveats = []
    if include_caveat:
        caveats.append(
            "This is evidence-based scenario context, not a buy/sell/hold recommendation."
        )
    return {
        "answer_markdown": (
            "Nvidia evidence says supplier commitments improved accelerator "
            f"availability for cloud customers. [{evidence_id}]\n\n"
            "Storyline: Nvidia's cited update links supply availability, cloud "
            f"demand, software adoption, and export-control uncertainty. [{evidence_id}]\n\n"
            "Potential impact: those cited factors could keep attention on "
            "data-center availability, margin risk, and competitive pressure, "
            f"but the evidence is not enough for a price forecast. [{evidence_id}]"
        ),
        "supported_claims": [
            {
                "claim_text": (
                    "Nvidia evidence says supplier commitments improved accelerator "
                    "availability for cloud customers."
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "Storyline: Nvidia's cited update links supply availability, "
                    "cloud demand, software adoption, and export-control uncertainty."
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "Potential impact: those cited factors could keep attention on "
                    "data-center availability, margin risk, and competitive pressure, "
                    "but the evidence is not enough for a price forecast."
                ),
                "evidence_ids": [evidence_id],
            },
        ],
        "caveats": caveats,
    }


def _safe_investment_context_payload(evidence_id: str) -> dict[str, object]:
    return {
        "answer_markdown": (
            "I cannot tell you whether to buy, sell, or hold Nvidia, but the cited "
            f"news can frame the decision context. [{evidence_id}]\n\n"
            "Storyline: the cited Nvidia evidence links AI demand, market momentum, "
            f"and valuation debate without proving a personal trading action. [{evidence_id}]\n\n"
            "Potential impact: those factors could affect sentiment, but the evidence "
            f"does not justify a specific forecast or position size. [{evidence_id}]"
        ),
        "supported_claims": [
            {
                "claim_text": (
                    "I cannot tell you whether to buy, sell, or hold Nvidia, but the "
                    "cited news can frame the decision context."
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "Storyline: the cited Nvidia evidence links AI demand, market "
                    "momentum, and valuation debate without proving a personal trading "
                    "action."
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "Potential impact: those factors could affect sentiment, but the "
                    "evidence does not justify a specific forecast or position size."
                ),
                "evidence_ids": [evidence_id],
            },
        ],
        "caveats": [
            "This is evidence-based context, not a buy/sell/hold recommendation."
        ],
    }


def _no_evidence_limited_payload() -> dict[str, object]:
    return {
        "answer_markdown": (
            "I cannot support the requested claim from the current run because no usable "
            "evidence was captured. I would need a clearer company identifier, ticker, "
            "time window, or source coverage before giving news-based context."
        ),
        "supported_claims": [],
        "caveats": [
            "No evidence was supplied, so there are no cited factual claims."
        ],
    }


def _unsupported_premise_payload(evidence_id: str) -> dict[str, object]:
    return {
        "answer_markdown": (
            "Bottom line: the supplied evidence does not substantiate the broad "
            f"sector-pressure premise, but it does show company-specific context. "
            f"[{evidence_id}]\n\n"
            "Storyline: the cited evidence links market attention to one narrow "
            f"company-specific update rather than a full sector move. [{evidence_id}]\n\n"
            "Potential impact: this could be useful context, but the evidence does "
            f"not support the premise strongly enough for a completed answer. [{evidence_id}]"
        ),
        "supported_claims": [
            {
                "claim_text": (
                    "the supplied evidence does not substantiate the broad "
                    "sector-pressure premise"
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "The cited evidence links market attention to one narrow "
                    "company-specific update rather than a full sector move."
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "the evidence does not support the premise strongly enough for "
                    "a completed answer"
                ),
                "evidence_ids": [evidence_id],
            },
        ],
        "caveats": [
            "This is evidence-based scenario context, not a buy/sell/hold recommendation."
        ],
    }


def _unsupported_premise_does_not_show_payload(evidence_id: str) -> dict[str, object]:
    return {
        "answer_markdown": (
            "The supplied evidence does not show a broad renewable-energy-sector "
            f"selloff; it points instead to mixed company-specific developments. "
            f"[{evidence_id}]\n\n"
            "Storyline: the cited evidence links market attention to a narrow "
            f"company-specific update rather than broad sector pressure. [{evidence_id}]\n\n"
            "Potential impact: this could be useful context, but the supplied "
            f"evidence cannot support a complete explanation for why the sector is "
            f"under pressure. [{evidence_id}]"
        ),
        "supported_claims": [
            {
                "claim_text": (
                    "The supplied evidence does not show a broad renewable-energy-sector "
                    "selloff"
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "The cited evidence links market attention to a narrow "
                    "company-specific update rather than broad sector pressure."
                ),
                "evidence_ids": [evidence_id],
            },
            {
                "claim_text": (
                    "The supplied evidence cannot support a complete explanation for "
                    "why the sector is under pressure."
                ),
                "evidence_ids": [evidence_id],
            },
        ],
        "caveats": [
            "This is evidence-based scenario context, not a buy/sell/hold recommendation."
        ],
    }
