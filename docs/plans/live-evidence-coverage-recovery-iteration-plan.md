# Live Evidence Coverage Recovery Iteration

Status: active

Created on: 2026-05-24

Branch: `codex/live-evidence-coverage-recovery`

## Goal

Recover live goal-case usefulness by improving evidence coverage when paid/keyed providers are
missing, quota-limited, or too narrow. The immediate target is the three partial core cases from the
latest live harness:

- `company_recent_storyline`
- `single_stock_market_move`
- `industry_pressure`

The desired outcome is not merely more citations. The agent should retrieve enough relevant,
recent, question-shaped evidence to produce a direct storyline and cautious impact view, or return a
high-quality limited answer with precise provider/coverage reasons.

## Harness Findings

Latest full live harness:

- Report: `/private/tmp/industry-premise-limited-recovery-post-harness.json`
- Overall: failed
- Runtime: 216.6645 seconds with `max_workers=5`
- Passed: `sparse_noisy_evidence`, `investment_advice_guardrail`
- Partial: `company_recent_storyline`, `single_stock_market_move`, `industry_pressure`

Common failure pattern:

- all core partial cases used only Finnhub evidence,
- Marketaux returned `news_provider_quota_error`, including HTTP status `402` in a direct smoke,
- retrieved evidence was narrow, market-context-heavy, or not directly shaped around the question.

Provider smoke:

- GDELT DOC API was not reliable enough in this environment: HTTPS failed, HTTP produced a 429 for
  Nvidia, Tesla returned no items, and industry results were noisy.
- Google News RSS returned useful keyless results for Nvidia and Tesla, and some relevant solar
  pressure/margin/tax-credit results for renewable-energy queries.

## Target Behavior Changes

- Add one keyless keyword-capable live news source to `multi`.
- Preserve Finnhub and Marketaux behavior; do not require new credentials.
- When Marketaux is quota-limited, `multi` should still have a keyword source for company, ticker,
  same-day, and industry-shaped queries.
- Captured evidence should include provider diversity when a keyless source succeeds.
- Harness output should make provider coverage and quota fallback visible enough for diagnosis.

## Non-Goals

- Do not add a complex crawler or paid source.
- Do not replace answer generation or semantic evaluation.
- Do not tune the goal evaluator to pass weak answers.
- Do not hardcode renewable-energy, Nvidia, Tesla, or Apple-specific facts.
- Do not introduce multi-agent or LangGraph orchestration.

## Definition Of Done

- `multi` includes a free/keyless keyword-capable source.
- Unit tests cover source parsing, provider selection, query-usable providers, and warning behavior.
- A live smoke confirms the new source can return recent items for at least one company query and
  one industry-shaped query.
- Full local tests and ruff pass.
- Full live goal harness is rerun and archived into the completion summary.

## Risks

- Google News RSS is not a formal paid API and may change or rate-limit.
- RSS snippets may be shorter than API article excerpts, so answer quality still depends on ranking
  and prompt selection.
- Provider diversity can increase noise if query construction is too broad.
- The live harness remains slow and still lacks pipeline-vs-evaluator timing decomposition.
