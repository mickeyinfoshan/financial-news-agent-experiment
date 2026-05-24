# Stage 3: Evidence Relevance And Routing

Status: completed

Iteration: answerfulness recovery

Completed on: 2026-05-24

## Implemented Scope

- Added evidence relevance filtering before news evidence is promoted into agent evidence.
- The filter requires title, excerpt, or URL text to match ticker, entity, or industry-specific
  terms rather than trusting provider request metadata.
- Noisy ticker results, such as unrelated microcap or unrelated company stories returned for a
  ticker request, are dropped before answer generation.
- No-ticker industry requests keep entity-specific industry evidence and drop broad market noise.
- Search and search-more trace observations now record kept count, dropped count, dropped evidence
  IDs, and drop reasons.
- Added focused tests for noisy ticker evidence, sparse industry relevance, and trace metadata.

## Exit Criteria

- Irrelevant headlines no longer appear as cited findings for Tesla, Nvidia, or renewable-energy
  questions: done for the relevance filter and focused orchestrator path.
- Industry questions can produce theme-shaped partial findings when relevant sources are available:
  done at the filtering layer; broader live provider coverage remains Stage 5 validation.
- Trace metadata explains why evidence was kept or dropped: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_ranking.py tests/integration/test_agentic_orchestrator.py
```

Result: 9 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/evidence.py src/financial_news_agent/agent/orchestrator.py tests/unit/test_evidence_ranking.py tests/integration/test_agentic_orchestrator.py
```

Result: all checks passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 175 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Deferred Work

- Stage 4 still needs same-day market-move date and market-data context handling.
- Stage 5 should rerun documented acceptance coverage after all planned behavior changes are in.
- The initiating full goal harness is intentionally deferred until iteration completion.
