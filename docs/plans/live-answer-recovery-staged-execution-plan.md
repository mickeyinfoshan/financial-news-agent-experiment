# Live Answer Recovery Staged Execution Plan

Status: active

Created on: 2026-05-24

## Stages

| Stage | Plan | Purpose |
| --- | --- | --- |
| 1 | [Live Limited Answer Cleanup](live-answer-recovery-stages/stage-1-live-limited-answer-cleanup-plan.md) | Stop returning broken generic limited answers when live evidence exists |
| 2 | [Provider-Aware Retrieval Repair](live-answer-recovery-stages/stage-2-provider-aware-retrieval-repair-plan.md) | Make search-more meaningfully change Marketaux-usable queries after empty/low evidence |
| 3 | [Live Evidence Sufficiency Policy](live-answer-recovery-stages/stage-3-live-evidence-sufficiency-policy-plan.md) | Separate completed-answer sufficiency from useful-partial answerability |
| 4 | [Live Acceptance Smoke Harness](live-answer-recovery-stages/stage-4-live-acceptance-smoke-harness-plan.md) | Verify default live behavior with real providers, real model, and inspectable output |

## Sequencing

Stage 1 lands first because the current fallback answer is visibly wrong even before retrieval
improves. Stage 2 then improves the one repair action that can affect Marketaux results. Stage 3
adjusts the evidence decision policy so live evidence can become useful partial answers instead of
being discarded. Stage 4 closes the loop with live acceptance checks, not fixture-only assertions.

## Verification Baseline

Each stage should run focused tests for touched files. The final iteration should run:

```text
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

The final live smoke should also run the three acceptance questions with:

```text
AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none")
```
