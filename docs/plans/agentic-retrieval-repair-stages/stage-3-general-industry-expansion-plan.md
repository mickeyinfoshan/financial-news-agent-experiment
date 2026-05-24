# Stage 3: General Industry Expansion Plan

Status: draft

Iteration: `agentic-retrieval-repair`

## Goal

Generalize industry and no-ticker retrieval repair so the agent can handle questions such as a
baijiu sector question without a one-off hardcoded renewable-energy list.

The system should execute a validated expansion contract supplied by planning or research decision,
not depend on a built-in sector taxonomy.

## Implement

- Extend the plan or research decision contract to carry optional:
  - alternate search terms,
  - representative company names,
  - representative tickers,
  - bilingual or region-specific terms when the model proposes them.
- Update search routing so keyword-capable providers use query terms and ticker-capable providers
  can use representative tickers when available.
- Keep expansion bounded and traceable.
- Require expansion terms/entities to appear in trace metadata.
- Add fake planner or fake decision scenarios for:
  - baijiu sector,
  - a generic industry with no representative tickers,
  - an industry expansion that returns noisy irrelevant evidence.
- Keep relevance filtering active after expansion.

## Suggested files

- `src/financial_news_agent/planning/models.py`
- `src/financial_news_agent/planning/llm.py`
- `src/financial_news_agent/planning/prompts.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/evidence.py`
- `src/financial_news_agent/llm/fake.py`
- `tests/unit/test_llm_question_planner.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do not implement

- Do not add a large static sector dictionary.
- Do not hardcode baijiu as a special product-only branch.
- Do not remove the existing renewable-energy regression coverage until the generalized path covers
  the same behavior.
- Do not assume every industry has reliable ticker coverage.

## Exit criteria

- The renewable-energy industry test passes through the generalized expansion path or has an
  explicit compatibility reason.
- A baijiu-like fake planner or fake decision test proves the agent searches representative terms or
  entities before returning limited.
- No-ticker industry questions do not fail immediately solely because market data is unavailable.
- Expansion metadata appears in action trace.
- Focused tests pass:
  - `uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_llm_question_planner.py tests/integration/test_agentic_orchestrator.py`
- `uv --cache-dir .uv-cache run --extra dev ruff check .` passes.
