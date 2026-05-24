# Live Context Recovery Iteration Plan

Status: completed

Created on: 2026-05-24

Branch: `codex/live-context-recovery`

## Problem Summary

The live goal harness after `completion-confidence-routing` still failed:

- `company_recent_storyline` remained partial and exposed `max_steps_exceeded` in the user-facing
  answer. Its trace also contained duplicate `return_limited` actions.
- `single_stock_market_move` remained partial because the harness date was Sunday, 2026-05-24, so
  same-day TSLA market data was unavailable. The answer still mixed weakly relevant catalyst
  summaries into a "why did it fall" response.
- `industry_pressure` was now honestly limited, not completed, but remained partial due narrow
  sector evidence.

The next highest-value fix is live context recovery: when required context is missing or the loop
hits a runtime budget, the agent should fail cleanly in user language instead of exposing mechanics
or weakly implying causality.

## Goal

Make limited answers for runtime-budget and same-day market-context failures cleaner, more direct,
and less mechanically confused.

## Target Behavior Changes

- Max-step fallback should not mention `max_steps_exceeded` or "agent stopped after exceeding the
  maximum step count" in the final answer.
- The orchestrator should not record duplicate terminal limited actions for the same run.
- Same-day market-move questions on a non-trading day should foreground that no same-day move can be
  verified, rather than trying to explain an unverified fall from loose news context.
- Weak evidence can still be cited as background, but final status must remain limited and the
  answer must not imply causality without market data.

## Non-Goals

- Do not add a new provider.
- Do not implement live market-data APIs in this iteration.
- Do not change the goal harness evaluator.
- Do not hardcode Tesla-specific headlines or ticker behavior.

## Definition Of Done

- A max-step-limited run returns a user-facing reason about evidence or iteration budget without
  exposing internal stop codes.
- Max-step fallback records only one terminal `return_limited` action.
- Same-day non-trading-day market-move limited answers state that the market move cannot be verified
  on the requested date.
- Full pytest and ruff pass.
- The real goal harness is rerun and remaining failures are recorded for the next loop step.

## Risks

- Cleaning up max-step fallback can mask useful debugging data if metadata is removed. Preserve
  trace metadata while changing only user-facing language and duplicate actions.
- Same-day market context can be overcorrected into a blank refusal. Keep concise background context
  when evidence exists, but do not call it a causal explanation.
