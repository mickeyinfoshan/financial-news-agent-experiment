# Provider Expansion Completion Summary

Status: completed

Completed on: 2026-05-24

## Summary

The provider expansion iteration added Marketaux as the second live news source and made provider
capability explicit in the news adapter layer. Finnhub remains the ticker/company-news source;
Marketaux supplies keyword, ticker, and industry-shaped retrieval; `multi` mode routes each request
only to providers that can use that request shape.

The practical improvement is narrower than answer-quality repair: no-ticker and industry questions
now have a provider path that is not Finnhub company-news, and partial provider failures no longer
discard successful evidence from another provider.

## Completed Scope

- Stage 1 added explicit `NewsProviderCapabilities` and request/provider compatibility checks.
- Stage 2 added `MarketauxNewsAdapter`, `MARKETAUX_API_KEY`, response normalization, and structured
  warning handling.
- Stage 3 added `MultiSourceNewsAdapter`, `news_provider="marketaux"`, `news_provider="multi"`,
  provider-aware routing metadata, and partial-provider failure behavior.
- Stage 4 documented provider modes, added safe smoke commands, exposed provider fields in
  regression reports, and added opt-in live Marketaux smoke coverage.

## Stage Commits

```text
4ac3c30 feat(stage-1): add news provider capabilities
c72b5b7 feat(stage-2): add marketaux news adapter
45d9ced feat(stage-3): add multi-source news routing
3605dfd feat(stage-4): document provider expansion smoke
```

This archive commit contains the completion summary and completed package move.

## Verification Results

Final verification included:

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- full pytest: 161 passed, 3 skipped.
- ruff: all checks passed.
- whitespace check: passed.

## Known Limitations

- Marketaux still requires `MARKETAUX_API_KEY`; free plan quota and access limits can still produce
  limited answers.
- Provider expansion improves retrieval coverage, not semantic claim verification.
- The iteration did not add a live answer-quality benchmark across Meta, Apple, and industry
  questions.
- `multi` mode only includes Finnhub and Marketaux; no additional public/no-key source was added.

## Deferred Work

- Live behavior comparison using real LLM and real provider credentials.
- Answer-quality repair after retrieval, especially storyline and future impact structure.
- Claim-level verification or LLM-as-judge evaluation once answer behavior is stronger.
- Further source expansion if Marketaux coverage or quota is still insufficient.

## Archive Location

The completed package lives under:

```text
docs/completed/provider-expansion/
```
