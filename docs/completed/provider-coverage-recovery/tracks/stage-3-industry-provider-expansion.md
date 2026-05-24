# Stage 3: Industry Provider Expansion

Status: completed

Iteration: provider coverage recovery

Completed on: 2026-05-24

## Implemented Scope

- Added bounded representative-company expansion for renewable-energy industry queries.
- The agent keeps the planned industry entity for answer framing while using representative tickers
  only for news retrieval.
- Search trace metadata records the industry expansion key, representative tickers, expansion
  terms, and original query.
- Finnhub company-news can now query and merge multiple tickers for one request.
- Relevance filtering now includes specific query terms as well as entity and ticker terms, which
  keeps representative-company industry evidence without trusting provider ticker metadata alone.
- Added focused tests for multi-ticker Finnhub retrieval and renewable-energy expansion through a
  ticker-only provider.

## Exit Criteria

- Renewable-energy no-ticker questions can route to representative company retrieval when needed:
  done.
- Search trace metadata identifies the expansion terms or tickers: done.
- Answers keep the industry label and cite retrieved representative-company evidence: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_finnhub_news_adapter.py tests/unit/test_evidence_ranking.py tests/integration/test_agentic_orchestrator.py
```

Result: 16 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/adapters/news/finnhub.py src/financial_news_agent/agent/orchestrator.py src/financial_news_agent/evidence.py tests/unit/test_finnhub_news_adapter.py tests/integration/test_agentic_orchestrator.py
```

Result: all checks passed.

## Deferred Work

- Stage 4 will add acceptance coverage, documentation, completion summary, archive, and the
  post-archive initiating harness rerun.
- The representative-company list is intentionally small and should expand only when backed by
  acceptance needs.
