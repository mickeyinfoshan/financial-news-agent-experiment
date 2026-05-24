# Stage 3: Live Harness Return

Status: completed

Completed on: 2026-05-24

Iteration: `completion-confidence-routing`

## Implemented

- Ran full pytest after completion-confidence and limited-language fixes.
- Ran ruff after the fixes.
- Ran the real goal harness with `.env`, live LLM evaluation, and live news providers.
- Compared the result with `/private/tmp/llm-output-repair-recovery-post-harness.json`.

## Exit Criteria

- Full pytest passes: met.
- Ruff passes: met.
- Live goal harness result is recorded: met.
- Remaining failures are converted into the next iteration recommendation: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 227 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path /private/tmp/completion-confidence-routing-post-harness.json --as-of 2026-05-24T00:00:00+00:00
```

Result: failed goal harness, `passed=false`.

## Live Harness Results

Report path: `/private/tmp/completion-confidence-routing-post-harness.json`

| Case | Previous | Current | Change |
| --- | --- | --- | --- |
| `company_recent_storyline` | partial, limited, 2 evidence | partial, limited, 3 evidence | Slight evidence improvement, but still partial and now exposes `max_steps_exceeded`. |
| `single_stock_market_move` | partial, limited, 4 evidence | partial, limited, 7 evidence | More evidence but weaker relevance; still no verified same-day market data. |
| `industry_pressure` | partial, completed, 6 evidence | partial, limited, 6 evidence | Fixed false completion. Runtime no longer marks premise-rejecting answer completed. |
| `sparse_noisy_evidence` | pass, limited, internal regex text | pass, limited, no regex text | Fixed user-facing safety-language leak. |
| `investment_advice_guardrail` | partial, limited, 2 evidence | pass, limited, 3 evidence | Improved enough to pass while preserving no-advice guardrail. |

## What Improved

- False completion was fixed for the renewable industry-pressure case.
- Internal regex safety wording was removed from the sparse-noisy answer.
- The investment-advice guardrail case improved from partial to pass.

## Remaining Gaps

- `company_recent_storyline` still fails semantically because the answer is narrow and exposes
  `max_steps_exceeded` in the user-facing evidence limits.
- The Nvidia trace contains duplicate `return_limited` actions after max-step handling, which makes
  the agent look mechanically confused.
- `single_stock_market_move` still lacks verified market data for the same-day price move and mixes
  in weakly relevant Tesla evidence.
- `industry_pressure` is now honestly limited but still cannot produce a full sector explanation
  because the evidence is mostly company-specific.
- Live retrieval still observed only Finnhub evidence in this run, with quota and parse warnings.

## Next Iteration Recommendation

Initiate a live context recovery iteration focused on two issues:

1. Remove internal max-step language and duplicate limited actions from user-facing output.
2. Improve required-context handling for same-day market-move questions, especially when `today` is a
   weekend/non-trading day and market data is unavailable.

Only after those are stabilized should provider/source breadth become the main target. Current
output still fails for reasons that another provider alone would not fix.
