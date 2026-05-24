# Stage 3: Industry Provider Expansion Plan

## Goal

Give no-ticker industry questions a transparent provider-routable path when keyword-only provider
coverage is unavailable, quota-limited, or empty.

## Implement

- Add bounded industry-to-representative-company expansion for supported sectors, starting with
  renewable energy.
- Preserve the user's industry-shaped entity and answer framing while using representative tickers
  only for retrieval.
- Ensure multi-source routing can gather evidence from multiple representative tickers when a
  ticker-only provider is the available route.
- Record expansion metadata in search traces.
- Add tests that renewable-energy industry questions retrieve multiple relevant company sources
  without collapsing into one-company answer framing.

## Suggested Files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/adapters/news/finnhub.py`
- `src/financial_news_agent/adapters/news/base.py`
- `tests/integration/test_agentic_orchestrator.py`
- `tests/unit/test_finnhub_news_adapter.py`

## Do Not Implement

- Do not claim representative-company evidence covers the whole industry without caveats.
- Do not add broad hard-coded industry essays or uncited background text.
- Do not require Marketaux live success for the offline suite.

## Exit Criteria

- Renewable-energy no-ticker questions can route to representative company retrieval when needed.
- Search trace metadata identifies the expansion terms or tickers.
- Answers keep the industry label and cite retrieved representative-company evidence.
