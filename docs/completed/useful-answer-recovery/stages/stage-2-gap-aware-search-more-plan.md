# Stage 2: Gap-Aware Search More Plan

Status: draft

## Goal

Make `search_more` a real research action instead of a generic second search.

The agent should use the reason evidence was weak to choose a meaningfully different follow-up
query or scope.

## Implement

- Represent the evidence gap in sufficiency metadata with a small set of generic gap reasons:
  - low evidence count,
  - evidence window too narrow,
  - entity or ticker mismatch,
  - provider warning or incomplete retrieval,
  - missing market context when market data was requested.
- Generate follow-up search requests from the gap reason and original plan.
- Avoid repeating the same query unless there is a clear reason.
- Record the follow-up query, gap reason, and merged evidence count in action observations.
- Keep the number of follow-up searches bounded.

## Suggested files

- `src/financial_news_agent/agent/sufficiency.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/planning/models.py`
- `src/financial_news_agent/adapters/news/base.py`
- `tests/unit/test_evidence_sufficiency.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`
- `tests/integration/test_agent_action_trace.py`

## Do Not Implement

- Do not hardcode company-specific or sector-specific search facets.
- Do not add new providers.
- Do not add unbounded search loops.
- Do not make search-more depend on a live LLM for offline tests.
- Do not build a comprehensive coverage model.

## Exit Criteria

- Search-more queries differ from the first query when the gap reason calls for a different scope.
- Evidence-window gaps trigger a query or request that tries to broaden the time coverage.
- Low-count gaps trigger a query or request that broadens terms without losing the target entity.
- Search-more observations record the gap reason and follow-up query.
- Tests prove repeated generic search-more is not the default behavior.
