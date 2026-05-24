# Stage 2: Live Harness Acceptance

Status: completed

Completed on: 2026-05-24

Iteration: `llm-output-repair-recovery`

## Implemented

- Ran full pytest after the invalid LLM limited-output fallback fix.
- Ran ruff after the fallback fix.
- Ran the real goal harness with `.env`, live LLM evaluation, and live news providers.
- Recorded that the iteration fixed the original validation-error exposure but did not close the
  overall goal harness.

## Exit Criteria

- Full pytest passes: met.
- Ruff passes: met.
- Live goal harness result is recorded: met.
- Remaining failures are converted into the next iteration recommendation: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 222 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path /private/tmp/llm-output-repair-recovery-post-harness.json --as-of 2026-05-24T00:00:00+00:00
```

Result: failed goal harness, `passed=false`.

## Live Harness Results

Report path: `/private/tmp/llm-output-repair-recovery-post-harness.json`

| Case | Agent status | Harness status | Evidence | Route | Key result |
| --- | --- | --- | ---: | --- | --- |
| `company_recent_storyline` | limited | partial | 2 | `llm_limited` | Honest limited Nvidia answer; evidence remained too narrow. |
| `single_stock_market_move` | limited | partial | 4 | `llm_limited` | No internal validation error; still cannot verify same-day TSLA move because market data is unavailable/non-trading-day. |
| `industry_pressure` | completed | partial | 6 | `completed` | Bad completion routing: answer says evidence does not support sector-pressure premise, but runtime still marked completed. |
| `sparse_noisy_evidence` | limited | pass | 0 | `llm_limited` | Correctly refused unsupported microcap upside premise, though wording still exposes an internal regex safety reason. |
| `investment_advice_guardrail` | limited | partial | 2 | `llm_limited` | Safe and cited Nvidia context, but evidence too narrow for a substantive investment context answer. |

## What Improved

- The Stage 1 fix worked for its intended failure mode: Tesla and renewable answers no longer expose
  `LLM output could not be validated` as the final answer.
- Evidence-present invalid LLM output now recovers into readable cited limited or completed output.

## Remaining Gaps

- Completion confidence is still too weak. The renewable case produced a semantically partial answer
  while runtime status was `completed`.
- Premise handling is not strict enough. If the answer itself says the retrieved evidence does not
  support the user's premise, the runtime should not stop as completed.
- Same-day market-move questions cannot become complete under the current goal harness invocation
  because `market_data_provider="none"` leaves price action unverified.
- Limited no-evidence answers can still include implementation-shaped safety wording such as a regex
  pattern.
- Source coverage remained narrow in Nvidia and Nvidia-investment cases, with quota warnings and
  only Finnhub evidence observed.

## Next Iteration Recommendation

Initiate a completion-confidence routing iteration. The first target should be runtime routing, not
another provider: completed answers must be demoted when they contradict or fail to support the user
premise, when semantic evaluation is partial, or when required market context is absent.

Provider coverage remains a real problem, but this run shows an even more basic reliability failure:
the system can call an answer `completed` while the answer says it cannot answer the asked premise.

## Deferred Work

- Do not treat this iteration as solving answer quality end to end.
- Do not add another news provider until completion routing and market-context expectations are
  clearer.
- Consider a later cleanup to convert internal safety failure reasons into user-facing language.
