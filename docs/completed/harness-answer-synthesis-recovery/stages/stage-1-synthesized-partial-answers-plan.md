# Stage 1 Plan: Synthesized Partial Answers And Noisy-Evidence Filtering

## Goal

Make evidence-present limited answers useful enough for the updated goal harness, while keeping
traceability and safety gates intact.

## Implement

- Replace excerpt-dump partial answers with a synthesized answer shape:
  - direct bottom line,
  - cited supported evidence,
  - cited storyline and possible impact,
  - explicit unresolved gaps and self-evaluation.
- Allow investment-advice guardrail cases to return cited non-advisory partial context when evidence
  exists.
- Make ticker relevance filtering ignore provider URLs so noisy ticker-wrapper results are not kept
  solely because the URL or provider route contains the ticker.
- Add or update tests for partial synthesis, investment guardrail behavior, and relevance filtering.

## Suggested files

- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/evidence.py`
- `tests/unit/test_template_answer_generator.py`
- `tests/unit/test_evidence_ranking.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do not implement

- Do not add a new external provider or credential.
- Do not change goal harness scoring to force a pass.
- Do not add handcrafted case-specific answers for Nvidia, Tesla, or renewable energy.

## Exit criteria

- Focused tests pass.
- Full local regression tests pass or any failure is documented as an external-access blocker.
- The track file records the verification commands and results.
