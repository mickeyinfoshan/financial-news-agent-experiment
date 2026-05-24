# Stage 1: Industry Premise Partial Answer Plan

Status: draft

Iteration: `industry-premise-limited-recovery`

## Goal

Make industry-pressure partial findings explicitly premise-aware.

## Implement

- Add industry-pressure-specific bottom-line, storyline, impact, and self-evaluation wording.
- State that the evidence does not establish a broad sector-pressure thesis when the cited items are
  mixed or company-specific.
- Keep cited evidence lines and citations intact.
- Add unit tests with mixed positive/company-specific evidence.

## Suggested files

- `src/financial_news_agent/answering/template.py`
- `tests/unit/test_template_answer_generator.py`
- `docs/track/stage-1-industry-premise-partial-answer.md`

## Do not implement

- Do not add provider logic.
- Do not hardcode renewable tickers.
- Do not hide evidence snippets.
- Do not mark the answer complete.

## Exit criteria

- Generated answer says the evidence does not establish broad sector pressure.
- Storyline and impact avoid title-fragment themes.
- Focused unit tests pass.
- Ruff passes.
