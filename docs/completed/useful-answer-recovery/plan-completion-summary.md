# Useful Answer Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

## Summary

The useful answer recovery iteration turned the agentic research loop from a mostly safe
gatekeeper into a more useful answer producer when evidence is incomplete.

The key behavior change is that weak evidence no longer collapses into an empty refusal. When
some relevant evidence exists, the agent returns cited partial findings, names the evidence window,
states what is missing, and records the final route as `useful-partial`. When no relevant evidence
or a hard safety/provider/planning constraint exists, it still returns `hard-limited`.

## Completed Scope

- Stage 1 added cited partial findings for insufficient-evidence limited answers.
- Stage 2 added gap-aware search-more metadata and follow-up query generation.
- Stage 3 added deterministic usefulness checks and routing for blank, uncited, or
  scope-failing answers.
- Stage 4 exposed completed/useful-partial/hard-limited routes in regression reports and README
  behavior-smoke documentation.

## Stage Commits

```text
8520391 feat(stage-1): add partial findings limited answers
56632ea feat(stage-2): add gap-aware search more
c2ac9ed feat(stage-3): add usefulness evaluation routing
898ead0 feat(stage-4): expose useful answer regression routes
```

This archive commit contains the completion summary and completed package move.

## Verification Results

Final verification included:

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- full pytest: 143 passed, 2 skipped.
- ruff: all checks passed.
- whitespace check: passed.

## Known Limitations

- Gap-aware search is still deterministic and provider-limited; it does not solve poor live
  coverage by itself.
- Useful partial answers are based on cited excerpts, not semantic claim-level verification.
- No new provider, large benchmark, LangGraph workflow, or LLM-as-judge evaluator was added.
- Some live industry questions can still end as hard-limited when the configured provider returns
  no usable evidence.

## Deferred Work

- Broader provider coverage and better industry retrieval.
- Claim-level verification and semantic support checks.
- LLM-as-judge usefulness evaluation after deterministic behavior stabilizes.
- Larger live behavior benchmark.

## Archive Location

The completed package lives under:

```text
docs/completed/useful-answer-recovery/
```
