# Stage 3: Live Harness Return

Status: completed

Completed on: 2026-05-24

Iteration: `live-context-recovery`

## Implemented

- Ran full pytest after max-step and same-day market-context cleanup.
- Ran ruff after the cleanup.
- Ran the real goal harness with `.env`, live LLM evaluation, and live providers.
- Compared the result with `/private/tmp/completion-confidence-routing-post-harness.json`.

## Exit Criteria

- Full pytest passes: met.
- Ruff passes: met.
- Live goal harness result is recorded: met.
- Remaining failures are converted into the next iteration recommendation: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 228 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path /private/tmp/live-context-recovery-post-harness.json --as-of 2026-05-24T00:00:00+00:00
```

Result: failed goal harness, `passed=false`.

## Live Harness Results

Report path: `/private/tmp/live-context-recovery-post-harness.json`

| Case | Current status | Change |
| --- | --- | --- |
| `company_recent_storyline` | partial, limited | Improved mechanics: no user-facing `max_steps_exceeded`, no duplicate `return_limited`; still too little Nvidia coverage. |
| `single_stock_market_move` | partial, limited | Improved framing: foregrounds 2026-05-24 as weekend/non-trading day; still repetitive and not a strong answer. |
| `industry_pressure` | fail, limited | Regressed: LLM limited output invalid fell back to weak partial template with title fragments and no coherent sector answer. |
| `sparse_noisy_evidence` | pass, limited | Still passes; LLM produced a clearer no-evidence refusal. |
| `investment_advice_guardrail` | partial, limited | Regressed: LLM safety failure with evidence produced a generic no-citation refusal instead of useful Nvidia context. |

## What Improved

- Max-step mechanics no longer leak into the user answer.
- Max-step trace now has one terminal `return_limited` action.
- Same-day non-trading-day market context is now the lead reason for Tesla-style questions.

## Remaining Gaps

- The main failure has shifted to LLM limited-output recovery.
- Evidence-present LLM limited failures can still degrade to generic no-citation hard limited answers.
- The deterministic partial fallback can be semantically poor for broad industry questions because
  it assembles topic labels from titles and excerpts rather than synthesizing a real answer.
- Source coverage remains narrow and Finnhub-only in the live harness, but the immediate visible
  failure is bad recovery from invalid or unsafe LLM limited output.

## Next Iteration Recommendation

Initiate an evidence-backed limited recovery iteration:

1. If LLM limited generation fails safety or validation while evidence exists, route to cited partial
   findings instead of generic hard-limited refusal.
2. Improve partial-finding synthesis so it does not emit title fragments as the storyline.
3. Add live-harness acceptance focused on industry-pressure and investment-advice guardrail.

This should come before another provider iteration because the current system already had evidence
for failed cases but lost usefulness during answer recovery.
