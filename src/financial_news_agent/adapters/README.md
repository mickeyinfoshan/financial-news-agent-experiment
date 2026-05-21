# Adapters

Adapters isolate data-source access from the pipeline. They return normalized `SourceItem` records
plus structured `RunWarning` objects so the rest of the package can handle fixture and live sources
through the same shape.

## Subdirectories

- [`news/`](news/README.md): company-news retrieval contracts and implementations.
- [`market_data/`](market_data/README.md): minimal market-context retrieval contracts and fixtures.

Adapters should keep provider-specific auth, transport, parsing, retry, and warning behavior inside
the adapter layer. The pipeline should consume adapter results, not provider payloads.
