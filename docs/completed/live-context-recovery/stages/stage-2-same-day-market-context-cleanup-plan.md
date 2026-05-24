# Stage 2: Same-Day Market Context Cleanup Plan

Status: draft

Iteration: `live-context-recovery`

## Goal

Make same-day market-move answers more direct when market data is unavailable or the requested date
is a non-trading day.

## Implement

- Ensure same-day price-move questions with `market_data_non_trading_day` or
  `market_data_unavailable` foreground that the move cannot be verified.
- Avoid phrasing weak news context as a causal explanation.
- Add focused tests for non-trading-day market-move output.

## Suggested files

- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `tests/integration/test_market_context.py`
- `tests/integration/test_agentic_orchestrator.py`
- `docs/track/stage-2-same-day-market-context-cleanup.md`

## Do not implement

- Do not add a live market-data provider.
- Do not hardcode Tesla.
- Do not remove cited background findings when they are available.

## Exit criteria

- Non-trading-day price-move answer says the move cannot be verified on the requested date.
- The answer remains limited and avoids causal overclaim.
- Focused tests pass.
- Ruff passes.
