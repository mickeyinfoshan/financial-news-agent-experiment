# Market Data Adapters

This directory contains the minimal market-context boundary used after news evidence is collected.

## Files

- `base.py`: `MarketDataRequest`, `MarketDataResult`, and the `MarketDataClient` protocol.
- `fixture.py`: deterministic fixture-backed market data client.

## Contract

Market-data clients return source-shaped records so price and volume context can be cited like news
evidence. Missing, stale, or unsupported market data should produce warnings and leave the
news-only answer path usable.
