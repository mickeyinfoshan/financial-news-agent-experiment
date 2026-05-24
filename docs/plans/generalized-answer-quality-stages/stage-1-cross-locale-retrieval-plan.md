# Stage 1: Cross-Locale Retrieval Plan

## Goal

Make retrieval robust for non-English and regional industry questions without hardcoding specific
acceptance cases.

The stage should preserve original-language search intent when the LLM planner emits an English
query, and should avoid over-constrained keyword queries that return no articles.

## Implement

- Preserve useful original-language terms from non-English questions in `alternate_search_terms`.
- Extract short CJK sector terms from CJK questions for retrieval and relevance filtering.
- Route no-ticker CJK sector searches through focused local-language queries instead of concatenating
  all English aliases, representative entities, and CJK phrases into one query.
- Keep explicit follow-up queries intact; do not overwrite a search-more query with the first local
  language term.
- Avoid appending multiple representative tickers into Google News RSS keyword queries.
- Record query strategy metadata in the agent trace.

## Suggested Files

- `src/financial_news_agent/planning/llm.py`
- `src/financial_news_agent/planning/prompts.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/agent/sufficiency.py`
- `src/financial_news_agent/adapters/news/google_news_rss.py`
- `tests/unit/test_llm_question_planner.py`
- `tests/unit/test_google_news_rss_adapter.py`
- `tests/integration/test_agentic_orchestrator.py`
- `docs/track/stage-1-cross-locale-retrieval.md`

## Do Not Implement

- Do not add a new provider.
- Do not add LLM fallback behavior.
- Do not hardcode baijiu, Hong Kong internet, or Japanese auto as special cases.
- Do not change answer generation policy beyond metadata needed for this stage.
- Do not tune completed/limited answer thresholds in this stage.

## Exit Criteria

- Focused tests for planner term preservation, Google News RSS query construction, and orchestrator
  route strategy pass.
- Ruff passes for touched files.
- A live or live-adjacent RSS smoke shows at least three non-English/regional sector examples can
  retrieve evidence without fixture data.
- Search-more does not repeat the immediately previous query when alternate local-language terms are
  available.
- Stage track file records implementation, verification, live smoke examples, and deferred work.
