# Stage 2 Provider-Aware Retrieval Repair

Status: completed

Plan: `../plans/live-answer-recovery-stages/stage-2-provider-aware-retrieval-repair-plan.md`

Completed on: 2026-05-24

## Implemented

- Added provider-gap interpretation for `news_provider_empty_results`.
- Changed provider-repair follow-up queries to use entity/ticker plus generic financial-news terms:
  earnings, revenue, guidance, regulation, demand, and market reaction.
- Kept unknown-entity low-evidence repairs conservative to avoid broad generic queries causing
  irrelevant fixture matches.
- Added search-more trace metadata for original query, alternate query, repair reason, provider
  warning code, and provider name.
- Preserved multi-source evidence when Marketaux returns empty results.
- Treated generic financial repair terms as fixture stopwords so offline fixtures do not match
  unrelated evidence only because a repair query contains broad finance words.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Marketaux empty/low-evidence warnings can produce a different follow-up query | Done |
| Search-more metadata shows why the alternate query was chosen | Done |
| The same provider-usable query is not repeated | Done |
| Multi-source mode preserves evidence from other providers when Marketaux remains empty | Done |
| Focused tests pass | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_agent_action_trace.py tests/unit/test_multi_source_news_adapter.py tests/unit/test_fixture_news_adapter.py tests/integration/test_regression_harness.py tests/unit/test_regression_harness_unit.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/adapters/news/fixture.py src/financial_news_agent/agent/sufficiency.py src/financial_news_agent/agent/orchestrator.py tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
set -a && source .env && uv --cache-dir .uv-cache run python -c 'from financial_news_agent import AgentConfig, run_financial_news_answer; cfg=AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none"); res=run_financial_news_answer("What happened to Meta over the last month?", cfg); trace=res.metadata.get("agent_trace", {}); print(res.status.value, res.metadata.get("limited_route"), sorted({item.provider for item in res.evidence}), len(res.citations)); print([a.get("metadata") for a in trace.get("actions", []) if a.get("action_type") == "search_more"])'
```

Results:

- focused pytest: 25 passed.
- full pytest: 164 passed, 3 skipped.
- focused ruff: all checks passed.
- full ruff: all checks passed.
- whitespace check: passed.
- live Meta smoke: search-more used `Meta META financial news earnings revenue guidance
  regulation demand market reaction`; metadata recorded original query, alternate query,
  provider warning `news_provider_empty_results`, provider `marketaux`, and retained Finnhub
  evidence with cited partial findings.

## Deferred

- Evidence sufficiency policy for promoting partial evidence directly to useful partial instead of
  answer-generation or hard-limited routes.
- Live acceptance smoke harness across Meta, Apple, and industry questions.
