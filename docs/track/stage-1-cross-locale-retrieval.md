# Stage 1: Cross-Locale Retrieval Track

Status: completed

Iteration: `generalized-answer-quality`

Stage plan:

- `docs/plans/generalized-answer-quality-stages/stage-1-cross-locale-retrieval-plan.md`

Completed on: 2026-05-25

## Implemented

- Preserved original-language terms from non-English user questions after LLM planning.
- Added CJK term extraction for compact sector phrases such as local market or industry names.
- Updated Google News RSS query parameters to use Chinese locale settings for CJK queries.
- Avoided appending multiple representative tickers into Google News RSS keyword queries.
- Added local-language focused routing for no-ticker CJK sector plans.
- Preserved explicit follow-up queries so answer/evidence repair searches are not overwritten by the
  first local-language term.
- Added local-language follow-up candidates and prevented search-more from immediately repeating the
  active query.
- Added trace metadata for industry query strategy and selected query terms.

## Exit Criteria Status

- Focused planner, RSS adapter, and orchestrator tests: passed.
- Ruff for touched Stage 1 files: passed.
- Live-adjacent RSS smoke with three non-English/regional sector examples: passed.
- Search-more repeat check: passed in unit/integration tests and live-adjacent smoke.
- Stage track record: completed in this file.

## Verification

```bash
uv --cache-dir .uv-cache run --extra dev pytest \
  tests/integration/test_agentic_orchestrator.py \
  tests/unit/test_google_news_rss_adapter.py \
  tests/unit/test_llm_question_planner.py
```

Result:

```text
40 passed in 0.39s
```

```bash
uv --cache-dir .uv-cache run --extra dev ruff check \
  src/financial_news_agent/agent/orchestrator.py \
  src/financial_news_agent/agent/sufficiency.py \
  src/financial_news_agent/adapters/news/google_news_rss.py \
  src/financial_news_agent/planning/llm.py \
  src/financial_news_agent/planning/prompts.py \
  src/financial_news_agent/llm/fake.py \
  tests/integration/test_agentic_orchestrator.py \
  tests/unit/test_google_news_rss_adapter.py \
  tests/unit/test_llm_question_planner.py
```

Result:

```text
All checks passed!
```

Live-adjacent RSS smoke used real Google News RSS with template answers and injected planner outputs
so the check isolated retrieval behavior from live LLM answer generation.

Result summary:

```text
CASE baijiu STATUS completed STOP completed EVIDENCE 10 WARNINGS ['evidence_search_more']
  ACTION search_news 白酒板块 follow_up= None strategy= local_language_focus
  ACTION search_more 白酒 follow_up= 白酒 strategy= provided_local_language

CASE hk_internet STATUS completed STOP completed EVIDENCE 3 WARNINGS []
  ACTION search_news 港股互联网板块 follow_up= None strategy= local_language_focus

CASE japan_auto STATUS completed STOP completed EVIDENCE 5 WARNINGS ['evidence_search_more']
  ACTION search_news 日本汽车板块 follow_up= None strategy= local_language_focus
  ACTION search_more 日本汽车 follow_up= 日本汽车 strategy= provided_local_language
```

## Deferred Work

- Stage 2 must handle answer-generation limited loops where useful evidence exists but the LLM answer
  path returns `llm_minimum_viable_evidence_missing`.
- Stage 2 must improve partial fallback wording so it does not read like generic template filler.
- Stage 3 must rerun broader live smoke with the configured LLM and real multi-source provider setup.
