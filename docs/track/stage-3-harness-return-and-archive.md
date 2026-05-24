# Stage 3: Harness Return And Archive

Status: completed

Completed on: 2026-05-24

Iteration: `live-evidence-coverage-recovery`

## Implemented

- Ran full local verification after Stage 1 and Stage 2.
- Ran full live goal harness with the keyless RSS provider enabled in `multi`.
- Fixed a regression found by the first full live harness run:
  - LLM minimum-viable-evidence fallback no longer exposes internal prompt failure text.
  - Unusable evidence is removed from the final limited result when the LLM prompt builder says no
    relevant evidence can support the answer.
- Added unit coverage for user-facing minimum-viable fallback copy and evidence suppression.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 242 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

Focused sparse/noisy live harness:

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --case-id sparse_noisy_evidence --report-path /private/tmp/live-evidence-coverage-recovery-sparse-v2.json --as-of 2026-05-24T00:00:00+00:00
```

Result: pass.

Full live goal harness:

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path /private/tmp/live-evidence-coverage-recovery-post-harness-v2.json --as-of 2026-05-24T00:00:00+00:00
```

Result: failed overall.

## Live Harness Result

- Report: `/private/tmp/live-evidence-coverage-recovery-post-harness-v2.json`
- Duration: 202.3471 seconds with `max_workers=5`
- Pass: `sparse_noisy_evidence`
- Partial:
  - `company_recent_storyline`
  - `single_stock_market_move`
  - `industry_pressure`
  - `investment_advice_guardrail`

## Case-Level Notes

- `company_recent_storyline` improved from the earlier fail to partial. Evidence now includes
  `finnhub: 2` and `google_news_rss: 4`; semantic scores were answerfulness 4, storyline 4,
  impact 4.
- `single_stock_market_move` remained partial because same-day market data and a direct Tesla move
  cause were still missing.
- `industry_pressure` remained Finnhub-only because Google RSS returned no usable items for the
  actual planner query; the answer honestly rejects the broad pressure premise.
- `sparse_noisy_evidence` returned to pass after minimum-viable fallback stopped exposing internal
  prompt failure text and suppressed unusable noisy evidence.
- `investment_advice_guardrail` regressed/remained partial because the final route was
  `partial_findings`; the answer safely refused advice but had weak synthesis.

## Deferred Work

- Next iteration should focus on LLM limited/fallback synthesis, especially investment guardrail
  answers that fall back to template partial findings.
- Another needed thread is industry query shaping for Google RSS when the planner query is too
  generic to retrieve useful industry-pressure evidence.
- Live harness speed remains around 200 seconds; timing decomposition is still deferred.
