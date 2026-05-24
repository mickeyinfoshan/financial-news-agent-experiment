# Stage 1 Plan: Strict Relevance And Concise Partials

## Goal

Remove noisy ticker evidence from partial answers and keep partial support concise enough that the
synthesized answer remains primary.

## Implement

- Change relevance-term construction so ticker/entity plans do not keep evidence based on broad
  search-query words alone.
- Keep search-query terms as fallback for entityless industry or obscure-company plans.
- Reduce partial support bullets to the strongest few items and clip each line more aggressively.
- Improve fallback topic labels for common financial-news patterns seen in the harness run.

## Suggested files

- `src/financial_news_agent/evidence.py`
- `src/financial_news_agent/answering/template.py`
- `tests/unit/test_evidence_ranking.py`
- `tests/unit/test_template_answer_generator.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do not implement

- Do not use case-specific hardcoded final answers.
- Do not remove citations or traceability metadata.
- Do not suppress provider quota warnings.

## Exit criteria

- Focused tests pass.
- Full local tests pass.
- The goal harness is rerun after archive.
