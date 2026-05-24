# Stage 1 Live Limited Answer Cleanup

Status: completed

Plan: `../plans/live-answer-recovery-stages/stage-1-live-limited-answer-cleanup-plan.md`

Completed on: 2026-05-24

## Implemented

- Removed fixture-specific wording from generic limited answers unless all available evidence is
  fixture-backed.
- Escaped square brackets inside evidence excerpts before rendering partial findings, so article
  text cannot create fake citation markers.
- Changed final quality-gate fallback to return cited partial findings when evidence exists.
- Changed limited-answer reuse so an existing limited result without citations is rebuilt as cited
  partial findings when current evidence is available.
- Kept no-evidence runs on the hard-limited path.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Live-provider limited answer with evidence does not contain "fixture evidence" | Done |
| Partial findings include citations resolving to real evidence IDs | Done |
| Quality-gate failure with evidence returns cited partial findings | Done |
| No-evidence runs still return short hard-limited answers | Done |
| Focused tests pass | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/integration/test_llm_answer_path_fake.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_agent_repair_actions.py tests/integration/test_agentic_orchestrator.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/answering/template.py src/financial_news_agent/agent/orchestrator.py tests/unit/test_template_answer_generator.py tests/integration/test_llm_answer_path_fake.py
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
set -a && source .env && uv --cache-dir .uv-cache run python -c 'from financial_news_agent import AgentConfig, run_financial_news_answer; cfg=AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none"); res=run_financial_news_answer("What happened to Meta over the last month?", cfg); print(res.status.value, res.metadata.get("limited_route"), sorted({item.provider for item in res.evidence}), len(res.citations)); print(res.final_answer[:2200])'
```

Results:

- focused pytest: 19 passed.
- full pytest: 163 passed, 3 skipped.
- focused ruff: all checks passed.
- full ruff: all checks passed.
- whitespace check: passed.
- live Meta smoke: `limited`, `partial_findings`, providers `['finnhub']`, 5 citations, no
  fixture wording or citation-marker failure.

## Deferred

- Marketaux empty-result query repair.
- Evidence sufficiency policy that can classify evidence as useful partial vs completed.
- Live acceptance smoke harness for Meta, Apple, and industry questions.
