# Stage 3: Usefulness Evaluation Routing Plan

Status: draft

## Goal

Make answer evaluation judge user-facing usefulness, not just mechanical validity.

An answer can have valid citations and still be useless. This stage should route thin, blank, or
generic answers into repair, useful-partial, search-more, or hard limited.

## Implement

- Extend answer evaluation with usefulness outcomes:
  - pass completed,
  - repair answer,
  - search more,
  - return useful partial,
  - return hard limited.
- Add deterministic checks for obvious useless output:
  - blank refusal when evidence exists,
  - generic framework with no citations,
  - missing storyline or impact in completed answers,
  - final answer that cites no evidence despite available evidence,
  - completed answer that admits it cannot cover the requested scope.
- Ensure evaluation decisions drive orchestrator routing.
- Keep existing safety and citation checks as hard gates.

## Suggested files

- `src/financial_news_agent/agent/evaluation.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/evaluation/checks.py`
- `src/financial_news_agent/answering/llm.py`
- `src/financial_news_agent/answering/prompts.py`
- `tests/unit/test_agent_evaluation_policy.py`
- `tests/unit/test_answer_quality_checks.py`
- `tests/integration/test_agent_repair_actions.py`

## Do Not Implement

- Do not add LLM-as-judge scoring in this stage.
- Do not implement claim-level verification.
- Do not make usefulness depend on a fixed answer section template for every question.
- Do not allow generic uncited analysis to pass as useful partial output.

## Exit Criteria

- Blank limited answers fail usefulness when relevant evidence exists.
- Generic uncited frameworks fail usefulness for evidence-backed financial-news questions.
- Completed answers still require storyline and cautious future-impact analysis when appropriate.
- Evaluation action is visible in metadata and changes the final route.
- Tests cover pass, repair, useful-partial, search-more, and hard-limited outcomes.
