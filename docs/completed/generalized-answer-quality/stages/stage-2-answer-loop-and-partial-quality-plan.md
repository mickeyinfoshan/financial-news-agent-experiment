# Stage 2: Answer Loop And Partial Quality Plan

## Goal

Stop the agent from turning useful evidence into repeated search-more loops or `max_steps_exceeded`
when answer generation returns limited output.

The stage should improve behavior when evidence exists but the LLM answer path fails deterministic
minimum-viable checks.

## Implement

- Convert repeated answer-generation limited results with existing evidence into a terminal limited
  or useful partial answer instead of unbounded search-more.
- Respect the search-more budget across evidence and answer evaluation.
- Ensure `llm_minimum_viable_evidence_missing` does not cause repeated searches after useful evidence
  is already available and recent follow-up queries have been tried.
- Improve partial fallback wording so it summarizes the visible storyline instead of saying generic
  phrases such as "the cited developments" whenever evidence titles/excerpts provide clearer context.
- Keep trace metadata clear enough to show whether the stop came from evidence insufficiency,
  answer-generation insufficiency, or max-step protection.

## Suggested Files

- `src/financial_news_agent/agent/evaluation.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/answering/template.py`
- `tests/unit/test_agent_evaluation_policy.py`
- `tests/integration/test_agentic_orchestrator.py`
- `tests/integration/test_agent_repair_actions.py`
- `docs/track/stage-2-answer-loop-and-partial-quality.md`

## Do Not Implement

- Do not add LLM provider fallback.
- Do not hide LLM provider failures.
- Do not add claim-level semantic verification.
- Do not make completed answers pass by lowering evidence requirements blindly.
- Do not special-case individual questions or companies.

## Exit Criteria

- A case with evidence plus `llm_minimum_viable_evidence_missing` stops as limited/useful partial,
  not `max_steps_exceeded`.
- Search-more is attempted only when it can plausibly improve evidence, and does not repeat ineffective
  queries.
- Limited/partial answers with evidence include concrete cited findings rather than generic template
  filler.
- Focused tests and ruff pass.
- Stage track file records implementation, verification, residual limitations, and deferred work.
