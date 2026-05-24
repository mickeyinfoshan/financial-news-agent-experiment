# Stage 1: Partial Findings Limited Answer Plan

Status: draft

## Goal

Make limited answers useful when the agent has relevant evidence but not enough evidence for a
completed answer.

The current failure mode is a blank refusal after evidence sufficiency fails. Stage 1 should turn
that into a cited partial answer:

```text
what I found -> what this supports -> what is missing -> why this is limited
```

## Implement

- Add a partial-answer path for insufficient evidence after retrieval and search-more attempts.
- Use existing `EvidenceItem`, `AnswerClaim`, `Citation`, and warning contracts.
- Include cited factual findings for the strongest retrieved evidence.
- Include evidence-window metadata, such as earliest/latest source dates when available.
- Include explicit missing coverage reasons from sufficiency decisions.
- Preserve a hard limited answer when no relevant evidence exists.
- Keep investment-advice safety checks and citation checks active.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/agent/sufficiency.py`
- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/answering/base.py`
- `src/financial_news_agent/models.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`
- `tests/integration/test_news_proof_slice.py`
- `tests/unit/test_template_answer_generator.py`

## Do Not Implement

- Do not generate unsupported generic industry frameworks.
- Do not call an LLM to invent missing findings.
- Do not implement claim-level verification.
- Do not change live provider behavior.
- Do not turn every limited answer into a long essay.

## Exit Criteria

- A limited run with some relevant evidence returns cited partial findings.
- A limited run with zero evidence remains short and explicit about missing evidence.
- The final answer identifies found facts, missing coverage, and limited-answer reason.
- Citations in partial findings resolve to existing evidence.
- Tests cover partial limited answer and hard limited answer paths.
