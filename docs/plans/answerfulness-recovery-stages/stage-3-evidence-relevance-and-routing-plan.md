# Stage 3: Evidence Relevance And Routing Plan

## Goal

Reduce noisy cited findings and improve provider routing so the agent retrieves evidence that
matches company, market-move, and industry questions.

## Implement

- Add relevance filtering before evidence is used as a cited finding.
- Treat irrelevant retrieved items as gaps rather than usable evidence.
- Improve no-ticker and industry routing toward providers that support keyword searches.
- Record dropped evidence counts and reasons in trace metadata.
- Add tests for noisy Finnhub and sparse Marketaux responses.

## Suggested files

- `src/financial_news_agent/evidence.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/adapters/news/multi.py`
- `tests/unit/test_evidence_ranking.py`
- `tests/unit/test_news_provider_selection.py`

## Do not implement

- Do not discard evidence solely because it is negative or cautious.
- Do not require perfect semantic matching before returning partial findings.
- Do not add a new provider unless routing and filtering are insufficient after this stage.

## Exit criteria

- Irrelevant headlines no longer appear as cited findings for Tesla, Nvidia, or renewable-energy
  questions.
- Industry questions can produce theme-shaped partial findings when multiple relevant sources are
  available.
- Trace metadata explains why evidence was kept or dropped.
