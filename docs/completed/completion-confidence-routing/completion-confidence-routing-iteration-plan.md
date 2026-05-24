# Completion Confidence Routing Iteration Plan

Status: completed

Created on: 2026-05-24

Branch: `codex/completion-confidence-routing`

## Problem Summary

The live goal harness after `llm-output-repair-recovery` still failed:

- `company_recent_storyline`: limited/partial with only two Nvidia evidence items.
- `single_stock_market_move`: limited/partial because same-day TSLA price action was unavailable.
- `industry_pressure`: semantic partial but runtime status `completed`.
- `sparse_noisy_evidence`: pass, but the answer exposed an internal regex-shaped safety reason.
- `investment_advice_guardrail`: limited/partial with only two Nvidia evidence items.

The highest-value next defect is not another provider. It is that the runtime can still call an
answer complete when the answer itself says the evidence does not support the user's premise.

## Goal

Make completion status stricter and user-facing limited answers cleaner.

The agent should only stop as `completed` when the answer is actually confident enough to answer the
asked question. If the answer admits a premise gap, unsupported scope, unverified price move, or
insufficient explanatory basis, it must route to limited/partial instead of `stop_completed`.

## Target Behavior Changes

- Completed answers that say the evidence does not show, establish, verify, or explain the user's
  premise are demoted to limited.
- Industry-pressure style answers that reject the pressure premise do not stop as completed.
- Same-day market-move answers that cannot verify price action should remain limited and should not
  imply a completed causal explanation.
- Limited safety answers should not expose internal regex patterns or validation implementation
  details.
- Harness records should distinguish fixed false-completion defects from remaining source-coverage
  gaps.

## Non-Goals

- Do not add another provider in this iteration.
- Do not implement claim-level semantic verification.
- Do not introduce a multi-agent framework.
- Do not loosen citation validation.
- Do not hardcode renewable-energy facets or ticker lists.

## Definition Of Done

- A reproduced completed answer with wording like "evidence does not show" or "cannot support a
  complete explanation" routes to limited.
- The live renewable-style failure no longer has `agent_status=completed` when semantic evaluation
  is partial because the answer rejects the premise.
- No-evidence unsafe limited answers use user-facing language rather than internal safety regex text.
- Full pytest and ruff pass.
- The real goal harness is rerun and remaining failures are recorded for the next loop step.

## Risks

- A phrase-based scope gate can become brittle if it is too narrow. Keep it generic and tied to
  completed answers only.
- Over-broad demotion could make the agent too conservative. Tests should include a completed answer
  that mentions caveats without rejecting the premise.
- Source coverage gaps may remain after this iteration; those should become the next iteration
  rather than being hidden by status changes.
