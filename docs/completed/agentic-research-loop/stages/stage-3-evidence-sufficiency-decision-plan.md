# Stage 3: Evidence Sufficiency Decision Plan

Status: draft

## Goal

Make the agent decide whether evidence is sufficient before allowing a completed answer.

## Implement

- Add a small sufficiency decision that can return:
  - sufficient,
  - search_more,
  - limited.
- Check low-risk mechanical conditions first:
  - evidence count versus plan minimum,
  - source dates versus requested timeframe,
  - obvious entity or ticker mismatch,
  - provider warnings that make the retrieved set incomplete,
  - evidence window too narrow for the question.
- Allow the decision to suggest follow-up search queries when evidence is weak.
- Make timeframe mismatch and overly narrow evidence windows fail sufficiency when they materially
  prevent answering the question.

## Suggested files

- `src/financial_news_agent/agent/sufficiency.py`
- `src/financial_news_agent/agent/models.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `tests/unit/test_evidence_sufficiency.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`
- `tests/fixtures/news/`

## Do not implement

- Do not hardcode company- or industry-specific facet lists.
- Do not implement claim-level support verification.
- Do not require a comprehensive coverage model.
- Do not let a caveat alone convert insufficient evidence into `completed`.

## Exit criteria

- Insufficient evidence can trigger `search_more`.
- Insufficient evidence can return `limited` when no useful repair is available.
- A completed answer requires sufficient evidence, not just valid citations.
- Tests cover timeframe mismatch, low evidence count, and evidence-window-too-narrow behavior.
