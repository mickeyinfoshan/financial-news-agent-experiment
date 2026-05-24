# Stage 1: Industry Answer Viability

Status: completed

Iteration: long-window answer recovery

Completed on: 2026-05-24

## Implemented Scope

- Added industry-aware prompt evidence matching for no-ticker industry questions.
- The prompt builder now accepts strong industry expansion terms such as `solar`, `clean energy`,
  `wind`, `First Solar`, and `SolarEdge` without loosening ticker/company matching.
- Answer-generation plan metadata now carries the industry expansion terms into the LLM prompt
  path.
- Added an orchestrator fallback so `llm_minimum_viable_evidence_missing` after sufficient evidence
  returns cited partial findings instead of looping into repeated `search_more` actions.
- Added focused unit and integration tests for representative industry evidence and the no-loop
  fallback.

## Exit Criteria

- Industry representative-company evidence with renewable/solar/clean-energy overlap is accepted by
  the prompt minimum-viable check: done.
- A minimum-viable LLM failure after sufficient evidence returns useful partial findings without a
  max-step loop: done.
- Focused tests pass: done.
- Ruff and relevant tests pass: done.

## Verification

```text
uv --cache-dir .uv-cache run pytest tests/unit/test_llm_prompt_builder.py tests/integration/test_agentic_orchestrator.py tests/unit/test_agent_evaluation_policy.py
```

Result: 19 passed.

```text
uv --cache-dir .uv-cache run ruff check src/financial_news_agent/answering/prompts.py src/financial_news_agent/agent/orchestrator.py tests/unit/test_llm_prompt_builder.py tests/integration/test_agentic_orchestrator.py
```

Result: all checks passed.

## Deferred Work

- Stage 2 will improve long-window Finnhub company retrieval for the Nvidia month-storyline case.
- Full goal harness rerun remains deferred until after the whole iteration is archived.
