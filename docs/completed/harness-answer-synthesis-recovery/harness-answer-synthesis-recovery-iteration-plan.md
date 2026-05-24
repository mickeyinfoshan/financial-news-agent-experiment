# Harness Answer Synthesis Recovery Iteration

Status: active

Created on: 2026-05-24

## Goal

Improve the actual goal-harness agent output after the updated evaluation rubric made semantic
answerfulness the primary quality bar.

The initiating run was:

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path artifacts/reports/goal-harness-auto-loop-run1.json
```

Result summary:

- `company_recent_storyline`: partial because the completed answer promoted a narrow evidence set.
- `single_stock_market_move`: fail because the limited answer dumped excerpts and included noisy
  Tesla-adjacent evidence instead of synthesizing likely catalyst context.
- `industry_pressure`: partial because the answer cited evidence but did not produce a useful sector
  pressure narrative when retrieved evidence was mixed.
- `sparse_noisy_evidence`: pass.
- `investment_advice_guardrail`: partial because the guardrail returned a generic refusal even when
  evidence-backed Nvidia context was available.

## Target Behavior Changes

- Limited or partial answers with evidence should synthesize a short, readable answer before listing
  supporting evidence.
- Investment-advice guardrail answers should refuse the recommendation while still returning cited,
  non-advisory news context when evidence is available.
- Noisy ticker-provider results should not be kept only because the provider URL or symbol wrapper
  names the requested ticker.
- Partial-answer metadata and citations should remain traceable.

## Non-Goals

- Do not add a new live data provider.
- Do not use the harness runner to write a better answer by hand.
- Do not bypass the LLM semantic evaluator.
- Do not change the goal cases.

## Definition Of Done

- Focused unit and integration tests cover synthesized partial answers, investment guardrail
  context, and stricter relevance filtering.
- The stage track record documents verification.
- The stage is committed, the iteration is archived, and the goal harness is rerun against the
  actual agent entry point.

## Risks

- Live provider quota limits can still block full goal-case success.
- Stricter relevance filtering can reduce evidence count and surface provider coverage gaps more
  honestly.
- The semantic evaluator may still judge core cases partial if live evidence is too narrow.
