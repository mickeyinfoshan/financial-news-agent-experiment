# Live Evidence Coverage Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

Branch: `codex/live-evidence-coverage-recovery`

## Completed Scope

- Added `GoogleNewsRssAdapter`, a free/keyless keyword-capable RSS news source.
- Added `news_provider="google_news_rss"` for focused smoke/debug runs.
- Added Google News RSS to `news_provider="multi"` after Finnhub and Marketaux.
- Added provider coverage diagnostics to agent traces and goal harness case reports.
- Cleaned LLM minimum-viable-evidence fallback so it no longer exposes internal prompt failure text
  or irrelevant noisy evidence in final limited answers.

## Stage Commits

- `b93e2aa feat(stage-1): add keyless RSS news provider`
- `239bd7d feat(stage-2): expose provider coverage diagnostics`
- `dc08f55 feat(stage-3): clean minimum evidence limited fallback`

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 242 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

Focused live sparse/noisy harness:

- Report: `/private/tmp/live-evidence-coverage-recovery-sparse-v2.json`
- Result: pass

Full live goal harness:

- Report: `/private/tmp/live-evidence-coverage-recovery-post-harness-v2.json`
- Result: failed overall
- Duration: 202.3471 seconds with `max_workers=5`

## Live Harness Return

- `company_recent_storyline`: partial, `llm_limited`, evidence providers `finnhub: 2`,
  `google_news_rss: 4`; semantic answerfulness/storyline/impact all 4.
- `single_stock_market_move`: partial, `llm_limited`, evidence providers `finnhub: 3`,
  `google_news_rss: 1`; still lacks same-day market data and direct move attribution.
- `industry_pressure`: partial, `llm_limited`, Finnhub-only; Google RSS returned no usable results
  for the actual planner query.
- `sparse_noisy_evidence`: pass, `llm_limited`, zero evidence.
- `investment_advice_guardrail`: partial, `partial_findings`, evidence providers `finnhub: 2`,
  `google_news_rss: 4`; safe refusal, but weak synthesis.

## Known Limitations

- Adding the keyless source improved provider coverage, especially for Nvidia, but did not make the
  full harness pass.
- Investment-advice limited answers still fall back to template partial findings when LLM safety
  fails, producing thin synthesis.
- Industry query shaping remains weak for Google RSS when the planner query is generic.
- Marketaux continues to return quota errors with HTTP status `402`.
- Live harness runtime remains around 200 seconds.

## Deferred Work

- Next iteration should target LLM limited/fallback synthesis, especially replacing template
  `partial_findings` for investment guardrail paths with useful LLM-safe context.
- A later iteration should improve industry query shaping for keyless keyword providers.
- Timing decomposition for live harness remains deferred.

## Archive Location

`docs/completed/live-evidence-coverage-recovery/`
