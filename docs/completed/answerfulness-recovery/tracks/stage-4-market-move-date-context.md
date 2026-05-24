# Stage 4: Market-Move Date Context

Status: completed

Iteration: answerfulness recovery

Completed on: 2026-05-24

## Implemented Scope

- Added a same-day market-context classifier for price-move questions such as "fell today".
- Bound the requested market date to the run's search window end date, which is derived from
  `as_of`.
- Added weekend or non-trading-day warnings for same-day market-move questions.
- Added explicit warnings when no configured market-data provider can verify the requested
  same-day price/volume context.
- Evidence sufficiency now downgrades same-day price-move answers to partial limited when relevant
  news exists but market data is unavailable.
- Final answers now include a user-facing `Market context` disclosure when the price move is not
  independently verified by market data.
- Added focused tests for available Tesla market context, missing provider behavior, weekend
  same-day behavior, and sufficiency downgrade logic.

## Exit Criteria

- The Tesla goal case either uses market data or clearly says market data is unavailable for the
  requested date: done in fixture and missing-provider paths.
- The answer does not cite unrelated market-wide or microcap sources as Tesla catalysts: preserved
  by Stage 3 relevance filtering and covered by the same-day Tesla integration path.
- Tests cover non-trading-day and missing-market-data behavior: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_sufficiency.py tests/integration/test_market_context.py
```

Result: 13 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent/market_context.py src/financial_news_agent/agent/sufficiency.py src/financial_news_agent/agent/orchestrator.py src/financial_news_agent/planning/prompts.py tests/unit/test_evidence_sufficiency.py tests/integration/test_market_context.py
```

Result: all checks passed.

## Deferred Work

- Stage 5 should promote the goal cases into acceptance coverage and documentation.
- The initiating full goal harness is intentionally deferred until the full iteration is completed
  and archived.
