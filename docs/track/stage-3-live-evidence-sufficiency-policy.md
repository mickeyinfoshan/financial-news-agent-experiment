# Stage 3 Live Evidence Sufficiency Policy

Status: completed

Plan: `../plans/live-answer-recovery-stages/stage-3-live-evidence-sufficiency-policy-plan.md`

Completed on: 2026-05-24

## Implemented

- Added explicit `partial` evidence sufficiency action for evidence that is useful but not enough
  for a completed answer.
- Kept no-evidence cases on the hard-limited path.
- Converted post-repair low-evidence and narrow-window decisions with evidence into partial
  answerability decisions.
- Added `answerability="partial"` and `coverage_caveat` metadata to evidence evaluation traces.
- Exposed `coverage_caveat` in regression harness reports.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Runs with evidence but narrow coverage can return cited partial findings | Done |
| Runs with sufficient diverse evidence can still return completed answers | Done |
| Runs with no evidence remain hard-limited with concrete failure reasons | Done |
| Regression output exposes final route and coverage caveat | Done |
| Focused tests pass | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py tests/unit/test_regression_harness_unit.py tests/integration/test_regression_harness.py tests/unit/test_agent_evaluation_policy.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent/sufficiency.py src/financial_news_agent/agent/orchestrator.py src/financial_news_agent/evaluation/harness.py tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py tests/unit/test_regression_harness_unit.py
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
set -a && source .env && uv --cache-dir .uv-cache run python -c 'from financial_news_agent import AgentConfig, run_financial_news_answer; cfg=AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none"); res=run_financial_news_answer("What happened to Meta over the last month?", cfg); obs=[o for o in res.metadata.get("agent_trace", {}).get("observations", []) if o.get("summary", "").startswith("Evidence")]; print(res.status.value, res.metadata.get("limited_route"), sorted({item.provider for item in res.evidence}), len(res.citations)); print(obs[-1].get("metadata") if obs else None)'
```

Results:

- focused pytest: 24 passed.
- full pytest: 165 passed, 3 skipped.
- focused ruff: all checks passed.
- full ruff: all checks passed.
- whitespace check: passed.
- live Meta smoke: `limited`, `partial_findings`, provider `['finnhub']`, 5 citations, final
  evidence metadata included `evidence_action: partial`, `answerability: partial`, and a coverage
  caveat for narrow evidence.

## Deferred

- Live acceptance smoke harness across Meta, Apple, and industry questions.
- Better completed-answer promotion when evidence is broad enough.
