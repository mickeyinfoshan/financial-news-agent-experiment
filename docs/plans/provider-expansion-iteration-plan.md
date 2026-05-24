# Provider Expansion Iteration Plan

Status: active

Created on: 2026-05-24

## Goal

Add a second live news source in a way that improves actual answer behavior instead of only adding
another provider name.

The current live path depends on Finnhub company-news. That source is useful for ticker-backed
company news, but it is not a keyword or industry search engine. As a result, follow-up queries can
look different while hitting the same provider capability, industry questions can hard-limit before
retrieval becomes useful, and a single provider's coverage window can decide whether the agent
answers at all.

This iteration adds provider-aware retrieval:

- Finnhub remains the ticker/company-news source.
- NewsAPI is added as a keyword/industry news source.
- Multi-source retrieval can tolerate one provider failing or being rate-limited while still using
  evidence from another provider.
- `search_more` becomes capability-aware, so query changes are only treated as meaningful when a
  provider can actually use the query.

## Architecture Direction

Keep the existing `NewsAdapter` boundary, but make provider capability explicit.

The target shape is:

```text
QuestionPlan
  -> NewsSearchRequest(query, tickers, date window)
  -> provider capability routing
      -> Finnhub for ticker/company-news requests
      -> NewsAPI for keyword and industry requests
  -> merged/deduped SourceItem set
  -> existing evidence sufficiency and answer generation
```

## Non-Goals

- Do not add claim-level semantic verification.
- Do not introduce LangGraph or a multi-agent framework.
- Do not change the default answer generator.
- Do not make NewsAPI the default offline path.
- Do not solve Chinese industry taxonomy beyond allowing keyword-provider retrieval.
- Do not make live tests mandatory without credentials.

## Definition Of Done

- `AgentConfig(news_provider="newsapi")` can run through a NewsAPI keyword adapter.
- `AgentConfig(news_provider="multi")` can query Finnhub and NewsAPI behind one adapter.
- Provider capability is recorded in code, not implied by adapter names.
- Industry/no-ticker requests do not call Finnhub company-news through the multi-source adapter.
- NewsAPI 429 or missing credentials does not discard Finnhub evidence in multi-source mode.
- `search_more` metadata reflects whether the follow-up query is actually usable by configured
  providers.
- Offline tests cover provider routing, NewsAPI normalization, and partial provider failure.
- README documents provider modes and safe live smoke commands.

## Acceptance Smoke Questions

Use these as behavior checks during the iteration:

```text
What happened to Meta over the last month?
What happened to Apple over the last month?
What happened to Nvidia over the last month?
最近一个月白酒板块发生了什么？
```

The company cases should be able to use both Finnhub and NewsAPI when credentials are available.
The industry case must not rely on Finnhub company-news requiring a ticker.

## Risks

- NewsAPI free-tier quota can return 429; multi-source retrieval must treat that as one-provider
  degradation, not total failure.
- NewsAPI article relevance can be noisy; later iterations may still need better ranking.
- Live-provider behavior depends on available credentials and quotas, so deterministic tests must
  use mocked providers.
- If provider capability is only documented but not enforced, `search_more` can remain a fake
  action.

## Source Notes

NewsAPI `/v2/everything` is used for keyword article discovery with bounded date windows and
language/sort parameters. Finnhub company-news remains ticker/date-window based.
