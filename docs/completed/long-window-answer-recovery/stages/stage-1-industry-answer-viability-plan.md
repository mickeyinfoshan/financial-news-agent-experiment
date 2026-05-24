# Stage 1: Industry Answer Viability Plan

Status: draft

## Goal

Allow industry-shaped evidence discovered through representative companies to become viable LLM
answer prompt evidence, and stop gracefully if answer generation still cannot produce a complete
answer after evidence sufficiency has already passed.

## Implement

- Adjust LLM prompt evidence viability so no-ticker industry questions can match strong industry
  terms from the entity name and user question, not only exact full-phrase entity matches.
- Keep ticker and exact entity matching behavior unchanged for company and ticker-shaped questions.
- Preserve citation and safety requirements: only included evidence should be available to the LLM,
  and weak evidence should still produce limited answers.
- Add a graceful orchestrator fallback for LLM minimum-viable evidence failures after evidence
  sufficiency has passed, so the agent returns cited partial findings instead of looping to
  `max_steps_exceeded`.
- Add focused tests for industry prompt viability and the fallback behavior.

## Suggested Files

- `src/financial_news_agent/answering/prompts.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `tests/unit/test_llm_prompt_builder.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do Not Implement

- Do not loosen company evidence requirements.
- Do not make broad market or unrelated technology coverage viable merely because it shares generic
  words such as `sector`, `market`, or `stock`.
- Do not rerun the full goal harness as a Stage 1 exit check.

## Exit Criteria

- Industry representative-company evidence with strong renewable/solar/clean-energy overlap is
  accepted by the prompt minimum-viable check.
- A minimum-viable LLM failure after sufficient evidence returns useful partial findings without a
  max-step loop.
- Focused tests pass.
- Ruff and the relevant unit/integration tests pass.
- A Stage 1 track record is written and committed with the implementation.
