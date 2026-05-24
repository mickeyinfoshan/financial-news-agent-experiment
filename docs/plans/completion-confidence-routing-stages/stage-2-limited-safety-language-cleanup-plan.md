# Stage 2: Limited Safety Language Cleanup Plan

Status: draft

Iteration: `completion-confidence-routing`

## Goal

Remove implementation-shaped safety details from user-facing limited answers.

## Implement

- Normalize safety-check failure reasons before inserting them into no-evidence limited answers.
- Preserve structured warning codes and metadata for debugging.
- Add tests proving the answer does not expose regex patterns, disallowed-pattern text, or LLM
  validation internals.

## Suggested files

- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `tests/unit/test_template_answer_generator.py`
- `tests/integration/test_agentic_orchestrator.py`
- `docs/track/stage-2-limited-safety-language-cleanup.md`

## Do not implement

- Do not suppress warning metadata.
- Do not weaken the safety refusal.
- Do not add provider or retrieval changes.

## Exit criteria

- Unsafe no-evidence answers remain limited.
- User-facing answer uses plain evidence/safety language.
- Internal regex or validation phrases are absent from final answers.
- Focused tests pass.
- Ruff passes.
