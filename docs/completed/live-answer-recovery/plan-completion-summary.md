# Live Answer Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

## Summary

The live answer recovery iteration fixed the most visible default-path failure: when live evidence
exists, the agent no longer falls back to a blank generic limited answer that mentions fixture
evidence or loses citations.

The live path now distinguishes no evidence, useful partial evidence, and sufficient completed
evidence. Provider/query repair is recorded in trace metadata, and the acceptance smoke makes Meta,
Apple, and a Chinese industry question inspectable with real providers and the configured LLM.

## Completed Scope

- Stage 1 cleaned up limited-answer wording, citation-marker handling, and quality-gate fallback
  so evidence-present failures become cited partial findings.
- Stage 2 made search-more provider-aware for Marketaux empty results and low-evidence gaps while
  avoiding generic fixture false positives.
- Stage 3 added explicit partial evidence sufficiency and coverage caveat metadata.
- Stage 4 added live acceptance smoke for Meta, Apple, and baijiu questions and documented the
  command.

## Stage Commits

```text
43aa8a0 feat(stage-1): clean up live limited answers
350ec07 feat(stage-2): add provider-aware retrieval repair
161e157 feat(stage-3): distinguish partial evidence sufficiency
034997a feat(stage-4): add live answer acceptance smoke
```

This archive commit contains the completion summary and completed package move.

## Verification Results

Final verification included:

```text
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- full pytest with `.env`: 171 passed.
- ruff: all checks passed.
- whitespace check: passed.
- live acceptance smoke: 3 passed.

## Live Acceptance Results

- Meta: `limited`, `partial_findings`, Finnhub evidence, 5 citations; Marketaux returned empty.
- Apple: `limited`, `partial_findings`, Finnhub evidence, 5 citations; Marketaux returned empty.
- Baijiu: `limited`, `hard_limited`, no evidence; answer stated the concrete insufficient-evidence
  gap.

## Known Limitations

- Meta and Apple are still useful partial answers, not completed storyline/future-impact answers.
- Marketaux returned empty for the tested Meta, Apple, and baijiu queries during final smoke.
- Baijiu remains hard-limited because no configured provider returned usable evidence.
- The iteration did not add claim-level semantic verification or an LLM-as-judge evaluator.

## Deferred Work

- Improve query planning and provider selection for Chinese industry questions.
- Add or replace sources if Marketaux coverage remains too weak.
- Promote completed answers only when evidence coverage supports the requested time window.
- Add semantic answer evaluation after retrieval and answer quality are stronger.

## Archive Location

The completed package lives under:

```text
docs/completed/live-answer-recovery/
```
