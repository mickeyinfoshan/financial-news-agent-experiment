# Stage 5: Storyline And Impact As Agent Outputs Plan

Status: draft

## Goal

Make the final answer useful for the original task by requiring storyline and cautious
future-impact analysis when evidence is sufficient.

## Implement

- Update answer instructions and evaluation criteria so completed answers include:
  - what happened,
  - storyline,
  - cautious future-impact analysis,
  - caveats when evidence is narrow or uncertain.
- Ensure industry questions do not inherit company-specific assumptions.
- Keep answer format readable; do not expose internal action records as the user answer.
- Use evidence sufficiency and self-evaluation to prevent thin headline summaries from passing.

## Suggested files

- `src/financial_news_agent/answering/prompts.py`
- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/answering/llm.py`
- `src/financial_news_agent/evaluation/checks.py`
- `tests/unit/test_llm_prompt_builder.py`
- `tests/unit/test_template_answer_generator.py`
- `tests/integration/test_regression_harness.py`

## Do not implement

- Do not force answers into claim-list format.
- Do not produce buy/sell/hold advice, price targets, or portfolio recommendations.
- Do not require all questions to use the same section titles when a simpler answer is better.

## Exit criteria

- Completed company and industry answers include storyline and future-impact analysis.
- Thin headline summaries fail evaluation or return limited.
- Smoke outputs for a small mix of company and industry questions are materially more useful than
  the prior single-pass pipeline output.
