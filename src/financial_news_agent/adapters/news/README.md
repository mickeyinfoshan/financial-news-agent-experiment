# News Adapters

This directory contains the news-source contract and implementations used by the proof slice.

## Files

- `base.py`: `NewsSearchRequest`, `NewsSearchResult`, and the `NewsAdapter` protocol.
- `fixture.py`: deterministic fixture-backed adapter for default tests and local runs.
- `finnhub_spike.py`: early Finnhub spike retained as provider-risk evidence.
- `finnhub.py`: production-shaped Finnhub adapter with bounded retries and structured warnings.

## Contract

News adapters accept a bounded request with query text, optional tickers, dates, and a limit. They
return `NewsSearchResult` with zero or more `SourceItem` records and any warnings raised during
retrieval or normalization.

Provider failures should become warnings rather than uncaught exceptions when the pipeline can still
return a limited answer.
