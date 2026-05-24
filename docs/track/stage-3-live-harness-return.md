# Stage 3: Live Harness Return

Status: completed

Completed on: 2026-05-24

Iteration: `evidence-backed-limited-recovery`

## Implemented

- Ran full pytest after unsafe limited fallback and partial synthesis cleanup.
- Ran ruff after the changes.
- Ran the real goal harness with `.env`, live LLM evaluation, and live providers.
- Compared the result with `/private/tmp/live-context-recovery-post-harness.json`.

## Exit Criteria

- Full pytest passes: met.
- Ruff passes: met.
- Live goal harness result is recorded: met.
- Remaining failures are converted into the next iteration recommendation: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 230 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path /private/tmp/evidence-backed-limited-recovery-post-harness.json --as-of 2026-05-24T00:00:00+00:00
```

Result: failed goal harness, `passed=false`.

## Live Harness Results

Report path: `/private/tmp/evidence-backed-limited-recovery-post-harness.json`

| Case | Current status | Change |
| --- | --- | --- |
| `company_recent_storyline` | partial, limited | Still partial because Nvidia coverage is narrow; answer is cleaner. |
| `single_stock_market_move` | partial, limited | Still partial because the same-day move cannot be verified; answer is more useful and less causal. |
| `industry_pressure` | fail, limited | Still fail; fallback remains too weak for broad industry pressure and still contains a title-fragment theme. |
| `sparse_noisy_evidence` | pass, limited | Still pass. |
| `investment_advice_guardrail` | pass, limited | Recovered from generic refusal to useful cited Nvidia context. |

## What Improved

- Evidence-present unsafe LLM limited output now recovers to a cited partial instead of generic
  refusal.
- Investment-advice guardrail returned to pass.
- Tesla answer quality improved, though it remains partial because market data is missing.

## Remaining Gaps

- The renewable industry-pressure case is now the clearest fail.
- The fallback still tries to synthesize a broad sector-pressure answer from mixed evidence that
  often includes positive stock moves, project wins, utility consolidation, and tangential AI/power
  stories.
- A better limited answer for broad industry pressure should say the retrieved evidence does not
  establish broad pressure, then give only cautious background themes.
- Nvidia remains limited by source coverage and still sees only Finnhub evidence in live runs.

## Next Iteration Recommendation

Initiate an industry premise-limited recovery iteration:

1. For broad industry-pressure questions, if evidence is mixed or mostly not pressure-supporting,
   lead with "the evidence does not establish a broad pressure thesis."
2. Avoid using fallback topic labels as a substitute for an actual sector explanation.
3. Keep cited evidence as background, but do not present it as a completed or near-completed
   industry pressure storyline.

Source coverage is still a problem, but the immediate failing case has enough evidence to decide the
premise is not supported; the answer should say that cleanly.
