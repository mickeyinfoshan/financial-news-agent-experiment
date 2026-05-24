# Stage 3 Live Evidence Sufficiency Policy Plan

Status: draft

## Goal

Separate "enough for a completed answer" from "enough for a useful partial answer".

The current policy can retrieve many live news items and still block answer generation because the
evidence window is concentrated. That may be correct for a completed answer, but it should not
erase available findings.

## Implement

- Introduce an explicit decision distinction between:
  - no usable evidence,
  - partial but answerable evidence,
  - sufficient evidence for completed answer.
- Treat narrow evidence windows as a coverage caveat when evidence exists, not automatically as a
  hard stop.
- Pass coverage caveats into answer generation or partial-answer generation.
- Preserve hard-limited behavior for no evidence, safety constraints, planning failure, and hard
  provider failure with no alternative evidence.
- Ensure the final route metadata distinguishes completed, useful partial, and hard limited.

## Suggested Files

- `src/financial_news_agent/agent/sufficiency.py`
- `src/financial_news_agent/agent/models.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/answering/llm.py`
- `src/financial_news_agent/evaluation/harness.py`
- `tests/unit/test_evidence_sufficiency.py`
- `tests/unit/test_agent_evaluation_policy.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`
- `tests/integration/test_regression_harness.py`

## Do Not Implement

- Do not promote thin evidence to a completed answer without caveats.
- Do not remove safety or investment-advice guards.
- Do not use semantic claim verification.
- Do not hide provider warnings from the final metadata or trace.

## Exit Criteria

- Runs with evidence but narrow coverage can return cited partial findings.
- Runs with sufficient diverse evidence can still return completed answers.
- Runs with no evidence remain hard-limited with concrete failure reasons.
- Regression output exposes final route and coverage caveat.
- Focused tests pass.
