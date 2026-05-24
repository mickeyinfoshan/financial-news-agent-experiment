# Useful Answer Recovery Staged Execution Plan

Status: active

## Stages

| Stage | Plan | Outcome |
| --- | --- | --- |
| 1 | [Partial Findings Limited Answer](useful-answer-recovery-stages/stage-1-partial-findings-limited-answer-plan.md) | Replace empty limited responses with cited partial findings and explicit gaps |
| 2 | [Gap-Aware Search More](useful-answer-recovery-stages/stage-2-gap-aware-search-more-plan.md) | Make follow-up searches target the observed evidence gap instead of repeating generic queries |
| 3 | [Usefulness Evaluation Routing](useful-answer-recovery-stages/stage-3-usefulness-evaluation-routing-plan.md) | Route thin, blank, or generic answers into repair, useful-partial, search-more, or hard limited |
| 4 | [Behavior Smoke And Regression](useful-answer-recovery-stages/stage-4-behavior-smoke-and-regression-plan.md) | Capture useful-answer behavior in regression reports and live-smoke inspection tooling |

## Execution Notes

Start with Stage 1. It gives the largest immediate user value because the current agent already
detects weak evidence but returns an almost content-free limited answer. Do not start by expanding
trace, adding provider abstractions, or implementing semantic claim verification.

Each stage should produce one implementation commit and one track file under `docs/track/` after
verification.
