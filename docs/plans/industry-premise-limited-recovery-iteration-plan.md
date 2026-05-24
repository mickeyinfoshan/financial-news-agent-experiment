# Industry Premise Limited Recovery Iteration Plan

Status: active

Created on: 2026-05-24

Branch: `codex/industry-premise-limited-recovery`

## Problem Summary

The latest live goal harness after `evidence-backed-limited-recovery` still failed only one case:
`industry_pressure`.

The agent had seven evidence items, but the final answer still tried to synthesize a broad
renewable-sector pressure storyline from mixed evidence. The evidence included positive stock moves,
utility/power-market context, company-specific items, and stale or provider warnings. The semantic
evaluator correctly failed the answer because it mostly listed snippets and did not explain why the
sector was under pressure.

The right limited behavior is not to invent a sector-pressure explanation. It should state that the
retrieved evidence does not establish a broad industry-pressure premise, then give cautious cited
background themes.

## Goal

Make broad industry-pressure limited answers premise-aware.

If retrieved evidence is mixed, mostly company-specific, or includes positive/tangential items, the
answer should clearly say the evidence does not establish the broad pressure thesis. It can still
cite relevant background, but it must not pretend those items add up to a coherent sector-wide
pressure explanation.

## Target Behavior Changes

- Industry-pressure partial answers lead with unsupported-premise framing when evidence is mixed.
- Storyline and impact sections avoid presenting weak topic labels as a real sector explanation.
- Evidence snippets remain cited, but the answer separates "what the evidence shows" from "what it
  does not establish."
- The `industry_pressure` goal case should improve from `fail` to at least `partial`.

## Non-Goals

- Do not add a provider.
- Do not hardcode renewable tickers or facets.
- Do not change goal-harness scoring.
- Do not implement semantic claim verification.

## Definition Of Done

- Unit tests cover an industry-pressure limited answer with mixed positive/company-specific evidence.
- The generated answer says the evidence does not establish broad sector pressure.
- The generated answer avoids title-fragment themes in storyline and impact.
- Focused `industry_pressure` live harness is rerun.
- Full pytest and ruff pass.
