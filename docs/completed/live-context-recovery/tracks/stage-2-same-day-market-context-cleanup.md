# Stage 2: Same-Day Market Context Cleanup

Status: completed

Completed on: 2026-05-24

Iteration: `live-context-recovery`

## Implemented

- Changed same-day non-trading-day market gaps to foreground that the requested date cannot verify a
  stock move.
- Returned market-context-missing as the primary limited reason even when no relevant news evidence
  was found.
- Rephrased weak news around same-day moves as background context rather than catalyst context.
- Kept market-data warning codes and trace metadata intact.
- Added/updated integration assertions for weekday missing market data and weekend non-trading-day
  behavior.

## Exit Criteria

- Non-trading-day price-move answer says the move cannot be verified on the requested date: met.
- The answer remains limited and avoids causal overclaim: met.
- Focused tests pass: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_market_context.py tests/integration/test_agentic_orchestrator.py
```

Result: 22 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent/sufficiency.py src/financial_news_agent/answering/template.py src/financial_news_agent/agent/orchestrator.py tests/integration/test_market_context.py tests/integration/test_agentic_orchestrator.py
```

Result: all checks passed.

## Deferred Work

- This stage does not add live market data.
- Live Tesla quality still depends on retrieval relevance and provider coverage in the final
  harness run.
