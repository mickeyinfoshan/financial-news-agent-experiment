# Stage 3 Multi-Source Retrieval Routing Plan

Status: draft

## Goal

Wire provider capability routing into the pipeline so multi-source live retrieval can use Finnhub,
Marketaux, or both without turning one provider failure into total failure.

## Implement

- Add `MultiSourceNewsAdapter`.
- Add `news_provider="marketaux"` and `news_provider="multi"` pipeline modes.
- Route no-ticker/industry requests away from Finnhub company-news in multi-source mode.
- Query all capable configured providers and merge/deduplicate results by URL.
- Preserve provider warnings while keeping successful evidence from other providers.
- Adjust evidence sufficiency so provider warnings do not hard-limit when usable evidence exists.
- Record multi-source routing metadata in warnings or adapter result metadata where practical.

## Suggested Files

- `src/financial_news_agent/adapters/news/multi.py`
- `src/financial_news_agent/pipeline.py`
- `src/financial_news_agent/agent/sufficiency.py`
- `tests/unit/test_multi_source_news_adapter.py`
- `tests/unit/test_answer_generator_selection.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`

## Do Not Implement

- Do not change LLM answer prompts.
- Do not add semantic support verification.
- Do not add provider-specific ranking beyond dedupe and recency order.

## Exit Criteria

- Multi-source mode can return Finnhub evidence even when Marketaux returns a quota/auth warning.
- Multi-source mode can answer no-ticker requests using Marketaux capability without Finnhub
  missing-ticker warnings.
- Search-more metadata does not pretend query changes help ticker-only providers.
- Focused routing tests pass.
