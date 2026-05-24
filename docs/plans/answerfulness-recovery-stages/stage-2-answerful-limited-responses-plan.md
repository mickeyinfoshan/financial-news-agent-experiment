# Stage 2: Answerful Limited Responses Plan

## Goal

Make limited and partial responses read like useful answers to the user's question, not generic
fallback templates.

## Implement

- Rewrite hard-limited and partial-limited answer builders to lead with a direct, question-specific
  response.
- Preserve cited partial findings when evidence exists.
- Explain the missing evidence in user-facing language.
- Ensure investment-advice questions are reframed into safe context rather than blank refusals.
- Add answerfulness checks for limited, partial, and completed routes.

## Suggested files

- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/evaluation/checks.py`
- `tests/unit/test_answer_quality_checks.py`
- `tests/integration/test_agent_repair_actions.py`

## Do not implement

- Do not loosen citation validation.
- Do not allow direct buy, sell, hold, short, price-target, or position-sizing advice.
- Do not make limited answers appear completed when evidence is insufficient.

## Exit criteria

- Limited answers no longer begin as generic harness/fallback prose.
- Partial answers explicitly answer what can be answered and state what cannot.
- Deterministic checks fail outputs that are safe but not answerful.
