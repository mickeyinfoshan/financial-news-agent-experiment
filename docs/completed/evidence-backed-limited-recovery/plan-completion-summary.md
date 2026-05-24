# Evidence-Backed Limited Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

## Completed Scope

- Routed evidence-present unsafe LLM limited failures to cited partial findings.
- Preserved safety warnings while keeping useful cited context.
- Improved deterministic partial synthesis for industry-pressure questions.
- Reran the real goal harness with live LLM evaluation and live providers.

## Stage Commits

- `29d5b58 feat(stage-1): recover unsafe limited answers with citations`
- `c455821 feat(stage-2): clean partial finding synthesis`
- `c6ccb2e feat(stage-3): verify evidence-backed limited recovery`

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 230 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path /private/tmp/evidence-backed-limited-recovery-post-harness.json --as-of 2026-05-24T00:00:00+00:00
```

Result: failed goal harness, `passed=false`.

## Live Harness Outcome

- `investment_advice_guardrail` recovered to pass with cited Nvidia context.
- `sparse_noisy_evidence` stayed pass.
- `single_stock_market_move` stayed partial because same-day price action is unverifiable.
- `company_recent_storyline` stayed partial because source coverage is narrow.
- `industry_pressure` stayed fail because the answer still tries to synthesize a broad pressure
  story from mixed evidence.

## Known Limitations

- Industry premise handling is still not strong enough.
- Source coverage remains Finnhub-only in live harness runs.
- Same-day market-move questions cannot fully pass without verified market data.

## Harness Return

Return to `docs/rules/agent-harness-auto-loop.md`. Since the post-iteration harness did not pass,
the next iteration should target industry premise-limited recovery.
