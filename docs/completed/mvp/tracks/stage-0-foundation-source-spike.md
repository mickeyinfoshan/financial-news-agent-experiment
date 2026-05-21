# Stage 0 Track: Foundation And Source Spike

Status: implemented

Updated on: 2026-05-21

## Scope

This track implements the current-stage plan from
`docs/completed/mvp/staged-execution-plan.md`: create an importable package, define the core data
contracts, add a fixture news source, add a live-provider spike, and wire basic tests/lint config.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Create `src/financial_news_agent/` package | Done | `src/financial_news_agent/__init__.py` |
| Add minimal config loading | Done | `src/financial_news_agent/config.py` |
| Add Pydantic models for source, evidence, claims, citations, result | Done | `src/financial_news_agent/models.py` |
| Add `NewsAdapter` protocol/request shape | Done | `src/financial_news_agent/adapters/news/base.py` |
| Add fixture-backed news adapter | Done | `src/financial_news_agent/adapters/news/fixture.py` |
| Add Nvidia smoke fixture with at least 5 source items | Done | `tests/fixtures/news/nvidia_recent.json` |
| Add one live provider spike behind the same adapter shape | Done | `src/financial_news_agent/adapters/news/finnhub_spike.py` |
| Document live provider auth/quota/license/freshness risks | Done | `docs/notes/news-provider-spike.md` |
| Add pytest and ruff config | Done | `pyproject.toml` |
| Add unit tests for models and fixture adapter | Done | `tests/unit/test_models.py`, `tests/unit/test_fixture_news_adapter.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Package imports cleanly | Verified | `uv --cache-dir .uv-cache run --extra dev python -c 'import financial_news_agent; print(financial_news_agent.__name__)'` printed `financial_news_agent`. |
| `pytest` passes | Verified | 5 tests passed on Python 3.12.13. |
| `ruff check .` passes | Verified | `uv --cache-dir .uv-cache run --extra dev ruff check .` passed. |
| Fixture adapter returns at least 5 Nvidia source items | Covered by test | `test_fixture_adapter_returns_at_least_five_nvidia_items`. |
| Provider spike documents auth, quota, license constraints, ticker/date support, freshness | Done | See `docs/notes/news-provider-spike.md`. |

## Next Stage

Stage 1 should build the offline proof slice:

- normalize `SourceItem` objects into evidence,
- construct a short timeline/storyline,
- generate a limited or cited `AgentResult`,
- add deterministic citation and safety checks.
