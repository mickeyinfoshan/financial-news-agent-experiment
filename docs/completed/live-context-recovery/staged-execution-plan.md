# Live Context Recovery Staged Execution Plan

Status: completed

Created on: 2026-05-24

Iteration: `live-context-recovery`

## Stage Index

1. [Stage 1: Max Step Limited Cleanup](live-context-recovery-stages/stage-1-max-step-limited-cleanup-plan.md)
2. [Stage 2: Same-Day Market Context Cleanup](live-context-recovery-stages/stage-2-same-day-market-context-cleanup-plan.md)
3. [Stage 3: Live Harness Return](live-context-recovery-stages/stage-3-live-harness-return-plan.md)

## Execution Notes

Stage 1 targets the Nvidia failure shape: max-step fallback should remain traceable but not appear
as a user-facing excuse or duplicate terminal action. Stage 2 targets the Tesla failure shape:
non-trading-day and missing market data should dominate the answer's framing. Stage 3 reruns the
real harness and decides the next auto-loop action.
