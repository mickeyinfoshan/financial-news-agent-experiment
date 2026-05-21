# News Provider Spike: Finnhub Company News

Status: stage-0 spike

Reviewed on: 2026-05-21

## Candidate

Finnhub `company-news` is the first live-provider spike because it is shaped like the MVP
question: a ticker, a start date, an end date, and a list of article-like records.

Current adapter file:

```text
src/financial_news_agent/adapters/news/finnhub_spike.py
```

## Source Shape

Official docs describe `GET /company-news` with:

- required `symbol`,
- required `from` date in `YYYY-MM-DD`,
- required `to` date in `YYYY-MM-DD`,
- response fields including `category`, `datetime`, `headline`, `id`, `image`, `related`,
  `source`, `summary`, and `url`.

Docs link: https://www.finnhub.io/docs/api/company-news

## Authentication

Finnhub requires an API token. The spike adapter reads a caller-provided API key; local config
uses `FINNHUB_API_KEY`.

The default test path does not require the key.

## Coverage And Freshness Notes

- Company-news docs state the endpoint is available for North American companies.
- The free-tier docs snippet observed on 2026-05-21 says company news includes one year of
  historical news and new updates.
- The endpoint supports the MVP date window directly.
- The response includes URLs to original articles, which can become citation metadata.

## Quota And License Risks

- Pricing and quota should be verified before production use because plan limits can change.
- Redistribution rights are not settled by the API shape. Before showing article text beyond
  short excerpts, review Finnhub's current commercial terms and the upstream publisher terms.
- For the MVP, store only summary/excerpt metadata and source URLs.

## Stage-0 Decision

Use Finnhub only as a live spike behind `NewsAdapter`. Keep fixture news as the default until
Stage 3 adds production retry, warning, quota, and credential behavior.
