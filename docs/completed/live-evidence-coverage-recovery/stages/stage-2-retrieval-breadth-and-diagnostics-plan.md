# Stage 2: Retrieval Breadth And Diagnostics Plan

Status: planned

Iteration: `live-evidence-coverage-recovery`

## Goal

Use the new keyless provider without letting it become noise, and make provider coverage failures
visible in traces and harness reports.

## Implement

- Improve provider diagnostics in trace/harness metadata where necessary:
  - configured providers,
  - supported providers for the query,
  - providers that returned usable evidence,
  - provider warning codes.
- If Stage 1 live smoke shows query terms are too broad, adjust query construction or adapter query
  shaping generically.
- Keep provider diversity visible in goal harness summaries.

## Suggested Files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/evaluation/goal_harness.py`
- `src/financial_news_agent/adapters/news/google_news_rss.py`
- `tests/unit/test_goal_harness.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do Not Implement

- Do not change the semantic evaluator scoring.
- Do not make a weak answer pass by relaxing expectations.
- Do not add per-case special casing for Nvidia, Tesla, or renewable energy.

## Exit Criteria

- Harness case reports expose enough provider coverage metadata to explain why an answer was
  Finnhub-only or multi-source.
- Focused live smoke shows the new provider contributes evidence to at least one core question.
- Tests and ruff pass for touched files.
