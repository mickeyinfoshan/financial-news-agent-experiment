# Provider Expansion Staged Execution Plan

Status: active

Created on: 2026-05-24

## Stages

| Stage | Plan | Purpose |
| --- | --- | --- |
| 1 | [Provider Capability Contract](provider-expansion-stages/stage-1-provider-capability-contract-plan.md) | Make source capabilities explicit before adding another adapter |
| 2 | [Marketaux Keyword Adapter](provider-expansion-stages/stage-2-marketaux-keyword-adapter-plan.md) | Add a real keyword/industry-capable financial-news adapter |
| 3 | [Multi-Source Retrieval Routing](provider-expansion-stages/stage-3-multi-source-retrieval-routing-plan.md) | Aggregate providers and degrade gracefully when one source fails |
| 4 | [Provider Smoke And Documentation](provider-expansion-stages/stage-4-provider-smoke-and-documentation-plan.md) | Document provider modes and capture behavior in tests/harness |

## Sequencing

Stage 1 must land before Stage 2 so Marketaux does not inherit Finnhub's implicit ticker-only shape.
Stage 2 can be tested independently with mocked HTTP responses. Stage 3 wires provider selection
into the pipeline and makes multi-source behavior observable. Stage 4 closes the iteration with
safe live-smoke commands, docs, and regression visibility.

## Verification Baseline

Each stage should run focused tests for touched files. The final iteration should run:

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```
