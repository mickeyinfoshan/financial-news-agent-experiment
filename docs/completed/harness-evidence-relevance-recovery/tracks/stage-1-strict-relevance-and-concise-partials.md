# Stage 1 Track: Strict Relevance And Concise Partials

Status: completed

Completed on: 2026-05-24

## Implemented

- Changed relevance-term construction so ticker/entity plans match evidence by planned entity or
  ticker terms instead of broad search-query words.
- Kept search-query relevance terms as a fallback only when no specific entity or ticker terms are
  available.
- Reduced partial limited answer support to the strongest three evidence items by default.
- Shortened partial support lines and improved fallback topic labels for stock momentum,
  mega-cap valuation competition, AI infrastructure demand, and analyst sentiment.
- Added tests for broad-query ticker noise and readable fallback topic labels.

## Exit Criteria

- Focused tests pass: done.
- Full local tests pass: done.
- Goal harness rerun after archive: pending at track creation time.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_ranking.py tests/unit/test_template_answer_generator.py tests/integration/test_agentic_orchestrator.py
```

Result: 23 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 201 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src tests
```

Result: passed.

## Deferred Work

- Live provider evidence can still be too narrow for core completed cases even after noise filtering.
