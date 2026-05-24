# Agentic Retrieval Repair Completion Summary

Status: completed

Completed on: 2026-05-24

## Completed Scope

- Added a typed `ResearchDecision` contract and deterministic decision policy.
- Recorded research decisions in evidence and answer evaluation trace observations.
- Replaced single-query `SEARCH_MORE` behavior with a bounded two-attempt query queue.
- Generalized industry expansion through plan-supplied alternate terms, representative entities,
  and representative tickers.
- Removed the runtime dependency on a renewable-energy-only hardcoded expansion list.
- Added CJK-aware relevance term support for expanded industry retrieval.
- Prevented weak long-window LLM answers with fewer than five news evidence items from stopping as
  completed.
- Prevented completed answers that explicitly admit unsupported premise or insufficient evidence
  from stopping as completed.
- Allowed provider-blocked no-evidence cases with expansion terms to attempt bounded search-more
  before returning limited.

## Stage Commits

- `fb4f975 feat(stage-1): add research decision contract`
- `c735f41 feat(stage-2): execute bounded search more queue`
- `81c1e71 feat(stage-3): generalize industry expansion`
- `0eb38dd feat(stage-4): route weak coverage away from completion`

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 221 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Live Smoke Summary

Smoke result file:

```text
/private/tmp/agentic-retrieval-repair-stage4-smoke.json
```

- Apple: `completed`, semantic `pass`, 8 evidence items, 32 citations.
- Meta: `limited`, semantic `partial`, 4 evidence items, 10 citations; no longer promotes weak
  evidence to `completed`.
- Baijiu: `limited`, semantic `partial`, zero evidence; now executes two bounded `search_more`
  attempts before returning limited.

## Known Limitations

- Meta still does not pass as a complete answer when live source coverage remains narrow.
- Baijiu still has no usable live evidence when configured providers return auth or quota failures.
- The iteration improves agentic routing and honest completion status; it does not add a new source
  provider or claim-level semantic verification.
- The LLM-backed research decision policy remains deferred; this iteration uses deterministic
  decision mapping plus runtime coverage gates.

## Harness Return

Return to `docs/rules/agent-harness-auto-loop.md` and rerun the goal cases against the actual agent
entry point. If the harness still reports partial or failed cases, initiate the next iteration from
those fresh results.
