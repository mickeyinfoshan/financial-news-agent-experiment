# Stage 2: Partial Finding Synthesis Cleanup Plan

Status: draft

Iteration: `evidence-backed-limited-recovery`

## Goal

Improve deterministic partial findings so they read like a limited answer rather than title
fragments.

## Implement

- Avoid clipped article titles as topic labels in storyline and impact text.
- Prefer generic evidence-based themes when topic extraction is weak.
- Add tests covering industry-style partial findings with mixed or weak evidence.

## Suggested files

- `src/financial_news_agent/answering/template.py`
- `tests/unit/test_template_answer_generator.py`
- `docs/track/stage-2-partial-finding-synthesis-cleanup.md`

## Do not implement

- Do not add industry-specific hardcoded facet lists.
- Do not remove cited finding lines.
- Do not claim a complete sector explanation.

## Exit criteria

- Partial storyline avoids obvious title fragments.
- Industry partial answer says evidence is mixed/company-specific when appropriate.
- Focused tests pass.
- Ruff passes.
