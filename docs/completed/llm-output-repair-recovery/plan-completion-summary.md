# LLM Output Repair Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

## Completed Scope

- Added runtime fallback from invalid LLM limited-output results to cited partial findings when
  usable evidence exists.
- Preserved invalid-output warnings for traceability while preventing validation details from
  becoming the user-facing answer.
- Kept no-evidence and hard-safety limited behavior intact.
- Reran the real goal harness with live LLM evaluation and live providers.

## Stage Commits

- `e0baf59 feat(stage-1): recover invalid llm limited output`
- `febdb69 feat(stage-2): verify llm output repair recovery`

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

## Known Limitations

- The original internal-validation-error exposure is fixed, but the overall goal harness still
  reports partial cases.
- The renewable industry-pressure case still incorrectly stops as `completed` even though the
  answer says the evidence does not support the user's premise.
- Nvidia and Nvidia-investment cases remain limited or partial because live coverage stayed narrow.
- Tesla remains partial because the harness invocation has no live market-data provider and cannot
  verify same-day price action.
- Sparse no-evidence safety wording still exposes an implementation-shaped regex reason.

## Harness Return

Return to `docs/rules/agent-harness-auto-loop.md`. Since the post-iteration harness did not pass,
the next iteration should target completion-confidence routing before adding more providers.
