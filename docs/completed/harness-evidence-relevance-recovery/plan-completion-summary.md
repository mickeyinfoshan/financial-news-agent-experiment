# Harness Evidence Relevance Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

## Completed Scope

- Tightened ticker/entity relevance so broad search-query words do not keep noisy ticker-wrapper
  results.
- Reduced partial support verbosity and improved readable fallback topic labels.
- Routed limited and investment-guardrail answers through the configured LLM path when
  `answer_generator="llm"`, including no-evidence refusals.
- Refined the safety check so unsupported-outcome refusals can repeat user framing such as
  `will double` without triggering the unsafe-advice fallback.
- Refined direct-advice safety matching so explicit refusals can quote `you should buy` style
  user framing without triggering fallback.
- Preserved template fallback only for provider degradation, provider failure, or unusable LLM
  output.

## Stage Commits

- `babaf19 feat(stage-1): tighten evidence relevance filtering`
- `1f89faf feat(stage-2): route limited answers through llm`

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result after direct-advice refusal refinement: 208 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src tests
```

Result: passed.

## Known Limitations

- Live provider quota and coverage can still make the goal harness partial or blocked.
- This iteration does not add a new provider or fabricate missing market data.

## Harness Return

Return to `docs/rules/agent-harness-auto-loop.md` and rerun the goal cases against the actual agent
entry point.
