# Stage 3: General Industry Expansion

Status: completed

Completed on: 2026-05-24

Iteration: `agentic-retrieval-repair`

## Implemented

- Extended `QuestionPlan` with optional retrieval expansion fields:
  - `alternate_search_terms`,
  - `representative_entities`,
  - `representative_tickers`.
- Extended the LLM planner schema and prompt so industry questions can carry bounded
  representative entities, tickers, and regional or bilingual search terms.
- Updated fake planner scenarios for:
  - renewable energy,
  - baijiu,
  - generic no-ticker industry queries.
- Removed the orchestrator's renewable-energy-only expansion dependency.
- Changed search routing to execute plan-supplied expansion:
  - representative tickers are routed to ticker-capable providers,
  - alternate terms and representative entities are appended to keyword queries,
  - expansion source and terms are recorded in action metadata.
- Updated answer metadata to include generalized industry expansion fields.
- Extended relevance filtering with extra expansion terms, including CJK term support.
- Added integration coverage proving:
  - renewable energy still expands through the generalized contract,
  - baijiu expansion searches representative tickers and terms,
  - noisy baijiu evidence is dropped by relevance filtering,
  - generic industry expansion can run without representative tickers.

## Exit Criteria

- Renewable-energy industry test passes through generalized expansion: met.
- Baijiu-like fake planner test proves representative terms and tickers are searched before
  limited: met.
- No-ticker industry questions do not fail immediately solely because market data is unavailable:
  met.
- Expansion metadata appears in action trace: met.
- Focused pytest passes: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_llm_question_planner.py tests/integration/test_agentic_orchestrator.py
```

Result: 24 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Deferred Work

- Live planner quality still controls whether real questions receive useful expansion terms.
- Stage 4 still needs to prevent weak or semantically partial evidence from being promoted to a
  completed answer.
- This stage does not add any provider or provider retry logic.
