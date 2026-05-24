# Harness Evidence Relevance Recovery Iteration

Status: active

Created on: 2026-05-24

## Goal

Address the second goal-harness run after synthesized partial answers were added.

Run 2 still failed because ticker queries retained noisy evidence and partial answers still exposed
too much raw article text:

- `single_stock_market_move`: fail. Tesla answer still included ELEKTROS microcap items and was
  judged an excerpt dump.
- `investment_advice_guardrail`: fail. The answer refused advice correctly, but the context used
  awkward headline fragments and weak synthesis.
- `company_recent_storyline`: partial due narrow Nvidia evidence.
- `industry_pressure`: partial because retrieved evidence did not support the sector-pressure
  premise.

## Target Behavior Changes

- For ticker-specific plans, relevance filtering should require the planned entity or ticker in the
  item title or excerpt instead of broad search-query terms.
- Partial limited answers should show fewer, shorter support bullets so synthesis remains primary.
- Fallback topic labels should produce readable financial themes rather than clipped headline text.

## Non-Goals

- Do not change goal-case scoring or semantic evaluator prompts.
- Do not add a new provider.
- Do not fabricate market data or sector pressure evidence.

## Definition Of Done

- Tests cover strict ticker relevance, concise partial evidence support, and improved topic labels.
- Focused and full local regression tests pass.
- Stage track is written, stage commit is made, the iteration is archived, and the goal harness is
  rerun.

## Risks

- Stricter ticker filtering can reduce available live evidence, which may keep some core cases
  partial until provider coverage improves.
- Live provider quota warnings may still prevent full harness success.
