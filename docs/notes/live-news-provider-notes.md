# Live News Provider Notes: Finnhub

Status: stage-3 implementation

Reviewed on: 2026-05-21

## Provider

Stage 3 promotes the Finnhub company-news spike into a production-shaped adapter:

```text
src/financial_news_agent/adapters/news/finnhub.py
```

The fixture provider remains the default path for tests and local runs.

## Endpoint Shape

The adapter uses Finnhub `GET /company-news` with:

- `symbol`,
- `from`,
- `to`,
- `X-Finnhub-Token` header.

Official docs: https://www.finnhub.io/docs/api/company-news

The official API docs also state that GET requests require a token either as `token=apiKey`
or via `X-Finnhub-Token`.

## Configuration

```text
FINANCIAL_NEWS_PROVIDER=finnhub
FINNHUB_API_KEY=<token>
FINANCIAL_NEWS_REQUEST_TIMEOUT_SECONDS=10
```

If `FINNHUB_API_KEY` is absent, the adapter returns a structured warning instead of raising.

## Warning Behavior

The adapter returns `NewsSearchResult(items, warnings)`.

Implemented warning codes:

- `news_provider_missing_api_key`,
- `news_provider_missing_ticker`,
- `news_provider_missing_date_window`,
- `news_provider_timeout`,
- `news_provider_transport_error`,
- `news_provider_auth_error`,
- `news_provider_quota_error`,
- `news_provider_http_error`,
- `news_provider_invalid_json`,
- `news_provider_unexpected_payload`,
- `news_provider_item_parse_error`,
- `news_provider_empty_results`,
- `news_provider_stale_results`.

The pipeline converts provider warnings into `AgentResult.warnings` and returns a limited
answer when live news cannot produce enough evidence.

## Retry And Freshness

- Timeout and transport failures use bounded retries.
- HTTP 429 and 5xx responses are retried up to the configured attempt limit.
- Empty results and stale latest article timestamps become warnings, not crashes.

## License And Quota Notes

Pricing, quota, and redistribution terms can change. Before production use, verify the current
Finnhub plan and upstream publisher redistribution rights. The MVP stores normalized metadata,
short excerpts, and source URLs rather than redistributing full articles.
