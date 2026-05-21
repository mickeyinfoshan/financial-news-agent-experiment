# MarketDataSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [EntityResolutionSkill Design](entity-resolution-skill.md)
- [Core Technology Selection: Financial News Agent](../../plans/core-technology-selection.md)

Reviewed on: 2026-05-20

## 1. Purpose

`MarketDataSkill` retrieves structured market and company data needed to explain financial news.

It answers:

- How did price, volume, volatility, or relative performance move during the research window?
- What structured context is needed for earnings, guidance, fundamentals, or sector comparison?
- Which API snapshots support later claims?
- Which data gaps or stale values should the final answer caveat?

It should not explain causality by itself, generate the final answer, or present investment advice.

## 2. Skill vs Node Boundary

`MarketDataSkill` is a reusable skill. It does not know LangGraph state.

`market_data_retrieval_node` reads graph state, calls the skill, writes market snapshots and retrieval metadata, and emits LangSmith trace metadata.

```text
market_data_retrieval_node
- reads: research_plan, resolved_entities, source_queries
- calls: MarketDataSkill.retrieve(...)
- writes: market_data_snapshots, market_retrieval_warnings
- routes: usually to evidence_normalization_node

MarketDataSkill
- input: MarketDataRequest
- output: MarketDataResult
- dependencies: list[MarketDataAdapter], optional fundamentals adapter, clock
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Retrieve price, volume, and benchmark-relative movement.
- Retrieve selected fundamentals and earnings calendar data when requested.
- Retrieve corporate action and event date context when available.
- Normalize currency, exchange, and timestamp metadata.
- Preserve raw API identifiers, retrieval time, and payload hashes.
- Return structured snapshots suitable for evidence normalization and citation.
- Report provider failures, stale data, and missing fields.

### Out of Scope

- Searching news.
- Forecasting stock price.
- Recommending buy, sell, or hold actions.
- Inferring causality without evidence.
- Auditing final answer citations.

## 4. Inputs

### `MarketDataRequest`

```text
MarketDataRequest
- run_id: str
- entities: list[ResolvedEntity]
- source_queries: list[SourceQuery]
- time_window: TimeWindow
- benchmark_entities: list[ResolvedEntity]
- metrics: list[MarketMetric]
- frequency: intraday | daily | weekly | latest
- source_policy: SourcePolicy
- as_of_datetime: datetime
```

### Market Metrics

```text
MarketMetric
- price_return
- volume_change
- volatility
- benchmark_relative_return
- fundamentals_snapshot
- earnings_calendar
- analyst_estimates
- market_cap
- short_interest
```

Use only metrics supported by configured adapters and licenses.

## 5. Outputs

### `MarketDataResult`

```text
MarketDataResult
- snapshots: list[MarketDataSnapshot]
- time_series: list[MarketTimeSeries]
- event_dates: list[MarketEventDate]
- retrieval_warnings: list[MarketDataWarning]
- trace: MarketDataTrace
```

### `MarketDataSnapshot`

```text
MarketDataSnapshot
- snapshot_id: str
- entity_id: str
- provider: str
- as_of_datetime: datetime
- metric: MarketMetric
- value: float | str | null
- unit: str | null
- currency: str | null
- period: str | null
- source_url_or_uri: str | null
- raw_payload_hash: str
- license_metadata: LicenseMetadata
- quality_flags: list[str]
```

## 6. Retrieval Strategy

Run a metric-aware retrieval pass:

1. Validate resolved entities.
   - Require ticker and exchange for public-company market data.
2. Select metrics.
   - Use research plan intent and source queries to decide required and optional metrics.
3. Query provider adapters.
   - Fetch required metrics first; fetch optional context only if quota and latency allow.
4. Normalize values.
   - Normalize date, currency, split adjustment, and timezone metadata.
5. Compare to benchmarks.
   - Compute relative return only when benchmark data is available and comparable.
6. Return snapshots and warnings.

## 7. Data Quality Rules

Hard validation:

- Every market snapshot must include provider, entity ID, metric, as-of time, and payload hash.
- Time-series points must be ordered and inside the requested window.
- Currency must be present for monetary metrics when provider supplies it.
- Split-adjustment status must be recorded for price series.

Soft validation:

- Warn when latest data is delayed.
- Warn when different providers disagree materially.
- Warn when a metric is unavailable for an entity.
- Warn when market data coverage does not overlap news coverage.

## 8. Traceability

`MarketDataSkill` should emit `MarketDataTrace`:

```text
MarketDataTrace
- skill_name
- skill_version
- provider_names
- entity_ids
- requested_metrics
- request_hash
- result_hash
- provider_statuses
- stale_data_flags
- validation_warnings
```

LangSmith trace should include:

- Node name: `market_data_retrieval_node`.
- Skill name: `MarketDataSkill`.
- Providers, metrics, entity IDs, and data freshness.
- Missing or stale metric warnings.

## 9. Examples

### Example 1: Market Move Question

Question:

```text
Why did Tesla fall today?
```

Expected behavior:

- Retrieve same-day price movement when provider supports it.
- Retrieve volume and benchmark-relative movement.
- Return warnings if the market day is still open or data is delayed.

### Example 2: Earnings Context

Question:

```text
What happened to Nvidia around earnings?
```

Expected behavior:

- Retrieve price movement around the earnings date.
- Retrieve earnings calendar or reported date when available.
- Return snapshots for later evidence normalization.

## 10. Testing Plan

Unit tests:

- Missing ticker prevents market-data retrieval with a clear warning.
- Daily time series is ordered and bounded by the time window.
- Stale provider data is flagged.
- Benchmark-relative return is computed only with comparable dates.
- Unsupported metric returns a warning instead of failing the whole request.

Benchmark metrics:

- Metric availability.
- Data freshness.
- Provider failure resilience.
- Correctness of derived return calculations.
- Trace completeness.

## 11. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/market_data.py
src/financial_news_agent/adapters/market_data/base.py
src/financial_news_agent/adapters/market_data/mock.py
src/financial_news_agent/models/market_data.py
tests/unit/skills/test_market_data.py
```

Suggested public interface:

```text
class MarketDataSkill:
    async def retrieve(self, request: MarketDataRequest) -> MarketDataResult:
        ...
```
