# Stage 2 Provider-Aware Retrieval Repair Plan

Status: draft

## Goal

Make `search_more` a real retrieval repair action for live providers, especially Marketaux.

The current follow-up query can be a generic append-only rewrite that does not reliably improve
Marketaux results. This stage makes retrieval repair respond to observed provider gaps without
hardcoding company or industry taxonomies.

## Implement

- Add a small provider-gap interpretation step using existing warnings, evidence count, provider
  capabilities, and the current plan.
- When Marketaux returns empty results or low evidence, generate one alternate provider-usable
  query from existing plan fields:
  - entity name,
  - planned tickers,
  - original user topic,
  - generic financial-news terms such as earnings, revenue, guidance, regulation, demand, and
    market reaction.
- Keep alternate query generation deterministic and source-agnostic; do not add industry-specific
  facet lists.
- Record the repair reason, provider warning, original query, alternate query, and usable providers
  in trace metadata.
- Avoid repeating the same query twice.

## Suggested Files

- `src/financial_news_agent/agent/sufficiency.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/planning/models.py`
- `tests/unit/test_evidence_sufficiency.py`
- `tests/unit/test_multi_source_news_adapter.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`
- `tests/integration/test_agent_action_trace.py`

## Do Not Implement

- Do not create hardcoded technology-company facets.
- Do not add Chinese industry taxonomy.
- Do not call an LLM judge to decide query repair.
- Do not retry indefinitely; keep the existing bounded repair shape.
- Do not make Marketaux empty results a fatal error when other evidence exists.

## Exit Criteria

- Marketaux empty/low-evidence warnings can produce a different follow-up query.
- Search-more metadata shows why the alternate query was chosen.
- The same provider-usable query is not repeated.
- Multi-source mode preserves evidence from other providers when Marketaux remains empty.
- Focused tests pass.
