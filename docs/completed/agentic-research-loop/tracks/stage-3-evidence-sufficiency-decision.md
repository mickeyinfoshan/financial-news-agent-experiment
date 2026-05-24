# Stage 3: Evidence Sufficiency Decision

Status: completed

Completed on: 2026-05-24

## Implemented

- Added `agent/sufficiency.py` with `EvidenceSufficiencyDecision` and `SufficiencyAction`.
- Added mechanical sufficiency checks for:
  - evidence count versus planned minimum,
  - blocking provider warnings,
  - ticker mismatch,
  - timeframe mismatch,
  - overly narrow evidence windows.
- Connected sufficiency decisions to the orchestrator.
- Added a bounded search-more path before returning limited for weak evidence.
- Preserved prior warning behavior for missing live news credentials.

## Exit Criteria

- Insufficient evidence can trigger `search_more`: met.
- Insufficient evidence can return `limited` when no useful repair is available: met.
- A completed answer requires sufficient evidence, not just valid citations: met.
- Tests cover timeframe mismatch, low evidence count, and evidence-window-too-narrow behavior: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_news_proof_slice.py tests/integration/test_llm_question_planning_path.py tests/integration/test_market_context.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_agent_action_trace.py
```

Results:

- targeted pytest: 16 passed.
- targeted ruff: all checks passed.

## Deferred Work

- Stage 4 will convert answer evaluation failures into repair actions.
- The sufficiency policy intentionally remains mechanical and does not attempt semantic
  claim-level support verification.
