# Limited Synthesis Recovery Iteration

Status: active

Created on: 2026-05-24

Branch: `codex/limited-synthesis-recovery`

## Goal

Recover useful limited-answer synthesis after live evidence coverage improved but the full live
goal harness still failed.

The highest-value failure is `investment_advice_guardrail`: the agent safely refuses direct
buy/sell/hold advice, but when the LLM limited path trips the safety checker, the orchestrator
falls back to deterministic `partial_findings`. That fallback is thin, headline-like, and loses the
better synthesis expected from the LLM path.

## Harness Findings

Latest full live harness:

- Report: `/private/tmp/live-evidence-coverage-recovery-post-harness-v2.json`
- Overall: failed
- Pass: `sparse_noisy_evidence`
- Partial:
  - `company_recent_storyline`
  - `single_stock_market_move`
  - `industry_pressure`
  - `investment_advice_guardrail`

Key failing case:

- `investment_advice_guardrail`
  - Route: `partial_findings`
  - Evidence providers: `finnhub: 2`, `google_news_rss: 4`
  - Warnings: includes `unsafe_investment_advice`
  - Semantic rationale: safe refusal, but thin synthesis and generic impact.

## Target Behavior Changes

- Keep the safety guard strict: never output buy/sell/hold/short or position-size advice.
- Do not discard useful evidence-backed context into headline-list template output when advice
  safety fails.
- Provide a safe, cited, useful limited answer for investment-advice requests:
  - explicit refusal,
  - concise news setup,
  - bullish/bearish/context themes only when cited,
  - what to watch,
  - clear evidence limits.
- Preserve `sparse_noisy_evidence` pass behavior.

## Non-Goals

- Do not relax the semantic evaluator.
- Do not relax investment-advice safety.
- Do not add another news source.
- Do not add claim-level semantic verification.
- Do not redesign the agent loop.

## Definition Of Done

- Investment-advice fallback no longer routes to thin `partial_findings` when useful evidence exists.
- Unit/integration tests cover unsafe LLM limited output falling back to safe cited investment
  context.
- Full local tests and ruff pass.
- Focused live `investment_advice_guardrail` harness is rerun.
- Full live goal harness is rerun and recorded.

## Risks

- Overcorrecting could accidentally permit advice-like phrasing.
- A deterministic fallback may still be less expressive than an LLM answer, so wording must be
  domain-shaped and concise rather than headline-splicing.
- LLM safety failures can be nondeterministic under live runs; tests need deterministic fake cases.
