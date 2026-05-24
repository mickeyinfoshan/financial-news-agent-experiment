# Stage 4: Market-Move Date Context Plan

## Goal

Handle same-day market-move questions with explicit date and market-data context.

## Implement

- Detect questions such as "fell today" and bind `today` to the run's `as_of` date.
- Identify non-trading-day or missing-market-data situations and disclose them directly.
- Use available market data when configured.
- Avoid claiming a stock fell when no price movement evidence exists.
- Keep market-move explanations separate from news catalysts unless both are supported.

## Suggested files

- `src/financial_news_agent/planning/llm.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/answering/template.py`
- `tests/integration/test_market_context.py`
- `tests/integration/live/test_live_answer_acceptance.py`

## Do not implement

- Do not invent market prices or intraday moves.
- Do not require a live market-data provider if an explicit unavailable-data answer is the current
  supported behavior.
- Do not turn market-move questions into generic company-news summaries.

## Exit criteria

- The Tesla goal case either uses market data or clearly says market data is unavailable for the
  requested date.
- The answer does not cite unrelated market-wide or microcap sources as Tesla catalysts.
- Tests cover non-trading-day and missing-market-data behavior.
