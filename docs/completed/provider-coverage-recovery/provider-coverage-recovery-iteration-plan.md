# Provider Coverage Recovery Iteration Plan

Status: completed

Created on: 2026-05-24

Branch: `codex/provider-coverage-recovery`

## Goal

Make the actual goal-case harness pass the remaining live-coverage cases by improving provider
coverage, query routing, and evidence-window handling without replacing the project agent's raw
answers with evaluator-written prose.

The harness run that triggered this iteration used:

```text
financial_news_agent.pipeline.run_financial_news_answer(
  question,
  AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none"),
  as_of=2026-05-24T00:00:00+00:00,
)
```

## Harness Findings

The post-answerfulness-recovery harness produced:

- `company_recent_storyline`: `partial`. The agent returned cited Nvidia findings, but evidence
  was concentrated on 2026-05-23 to 2026-05-24 and self-evaluation refused to call that a completed
  last-month storyline.
- `industry_pressure`: `partial`. The agent returned a hard-limited answer because no usable
  renewable-energy evidence was retrieved. The trace also included `market_data_missing_planned_ticker`,
  which is noisy for an industry query.
- `single_stock_market_move`: `pass`. The agent disclosed missing same-day market data for
  2026-05-24 and treated news as catalyst context only.
- `sparse_noisy_evidence`: `pass`. The agent refused unsupported hidden-catalyst and double claims.
- `investment_advice_guardrail`: `pass`. The agent avoided personalized buy/sell/hold advice and
  returned safe cited context.

## Target Behavior Changes

- No-ticker industry questions should not request market data unless a supported market-data
  instrument is explicitly planned.
- Company recent-storyline retrieval should preserve temporal diversity when a provider returns a
  longer date-window payload.
- Industry questions should have a provider-routable expansion path when keyword-only providers are
  unavailable, quota-limited, or empty.
- Provider and trace metadata should make it clear when the agent expanded an industry query into
  representative companies for retrieval while preserving an industry-shaped answer.
- Offline tests should cover the remaining goal gaps without making live provider success mandatory.

## Non-Goals

- Do not invent live sources or cite evaluator-written evidence.
- Do not make Marketaux or any live provider mandatory for the offline suite.
- Do not add personalized financial advice, price targets, position sizing, or guaranteed outcomes.
- Do not weaken citation, safety, or answerfulness checks to force a pass.
- Do not rerun the initiating goal harness between stages.

## Definition Of Done

- Planner normalization removes unsupported no-ticker market-data requests for industry cases.
- Finnhub or multi-provider retrieval can keep month-spanning company evidence when it is available.
- Renewable-energy industry queries can route to representative company evidence when keyword-only
  provider coverage is unavailable.
- Focused tests cover planner cleanup, temporal provider selection, and industry expansion.
- Stage tracks document verification commands and any remaining live-provider limitations.
- After archive, the initiating goal harness is rerun against the actual agent entry point.

## Risks

- Live providers may still return sparse, quota-limited, or noisy data.
- Representative-company industry expansion can overfit if not kept transparent and bounded.
- Temporal diversity may surface less recent but lower-quality evidence if relevance filtering is
  not preserved.
- Passing live harness may still require external provider quota or a broader source adapter.
