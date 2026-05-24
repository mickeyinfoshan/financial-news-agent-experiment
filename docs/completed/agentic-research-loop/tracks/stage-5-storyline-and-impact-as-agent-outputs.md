# Stage 5: Storyline And Impact As Agent Outputs

Status: completed

Completed on: 2026-05-24

## Implemented

- Updated the LLM answer prompt contract to require:
  - what happened,
  - storyline,
  - cautious future-impact analysis,
  - evidence limits and caveats.
- Bumped the answer prompt version to `llm_answer_v2`.
- Added an industry/sector prompt instruction that prevents company-specific drivers, tickers, or
  market data from being assumed unless present in evidence.
- Updated the template generator to produce separate `What happened`, storyline, potential-impact,
  and caveat content.
- Replaced the hardcoded AI-infrastructure storyline with evidence-topic-derived summaries so
  industry answers use industry evidence rather than company assumptions.
- Added `claim_potential_impact` and indirect citations for impact analysis.
- Added a deterministic completed-answer quality check for storyline, future-impact language, and
  caveat/uncertainty language.
- Updated answer evaluation so repeated deterministic-check failures return limited after the repair
  budget.
- Added fake LLM scenarios for:
  - Stage 5 success output,
  - missing safety caveat repair,
  - thin headline summary downgrade.

## Exit Criteria

- Completed company and industry answers include storyline and future-impact analysis: met.
- Thin headline summaries fail evaluation or return limited: met.
- Smoke outputs for company and industry questions are materially more useful than the previous
  single-pass headline summary: met through template, fake LLM, and regression coverage.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check src tests
```

Results:

- full pytest: 136 passed, 2 skipped.
- full ruff: all checks passed.

## Deferred Work

- Stage 6 will extend regression reports with action sequences, decision reasons, sufficiency
  results, evaluation action, repair count, final status, and warning codes.
- Claim-level verification and semantic entailment remain deferred.
