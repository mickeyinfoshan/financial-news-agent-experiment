# News Adapters

This directory contains the news-source contract and implementations used by the proof slice.

## Files

- `base.py`: `NewsSearchRequest`, `NewsSearchResult`, `NewsProviderCapabilities`, and the
  `NewsAdapter` protocol.
- `fixture.py`: deterministic fixture-backed adapter for default tests and local runs.
- `finnhub_spike.py`: early Finnhub spike retained as provider-risk evidence.
- `finnhub.py`: production-shaped Finnhub adapter with bounded retries and structured warnings.
- `marketaux.py`: Marketaux financial-news adapter for keyword, ticker, and industry-shaped
  retrieval.
- `multi.py`: capability-aware adapter that queries all capable configured providers and merges
  results.

## Contract

News adapters accept a bounded request with query text, optional tickers, dates, and a limit. They
return `NewsSearchResult` with zero or more `SourceItem` records and any warnings raised during
retrieval or normalization.

Adapters also expose `capabilities` so routing code can distinguish ticker-only providers from
keyword or industry-capable providers. This is important because some providers accept a query in
the shared request object but do not actually use query text when calling their upstream API.

Provider failures should become warnings rather than uncaught exceptions when the pipeline can still
return a limited answer.
