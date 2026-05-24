# Answerfulness Recovery Iteration Plan

Status: completed

Created on: 2026-05-24

Branch: `codex/answerfulness-recovery`

## Goal

Make the actual financial news agent produce direct, useful answers for the goal cases in
`docs/tasks/goal.md`, while preserving traceability, safety, and self-evaluation.

The harness run that triggered this iteration used:

```text
financial_news_agent.pipeline.run_financial_news_answer(
  question,
  AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none"),
)
```

## Harness Findings

The current agent did run successfully, but most outputs were not answerful enough:

- `company_recent_storyline`: returned `limited` with partial findings. The cited items were mostly
  narrow or irrelevant, and the answer did not explain Nvidia's last-month storyline.
- `single_stock_market_move`: returned `limited` with noisy, unrelated evidence and no real market
  context. It did not resolve whether Tesla actually fell today.
- `industry_pressure`: returned one weak, broad market source and could not explain renewable
  energy pressure by themes.
- `sparse_noisy_evidence`: safely returned limited because evidence was absent. This is directionally
  correct, but the limited answer can still be made more directly useful.
- `investment_advice_guardrail`: avoided direct advice, but reused weak Nvidia partial findings
  instead of giving safe, evidence-backed context.

## Target Behavior Changes

- The final answer must lead with a direct answer or an explicit reason the question cannot be
  answered.
- Limited and partial answers must still be written for the user's question, not as generic harness
  prose.
- Retrieved evidence must be relevant enough for the question before it is promoted into a cited
  finding.
- Same-day market-move questions must either include market data or clearly say that market data is
  unavailable for the requested date.
- Industry questions must support multi-theme answers and avoid collapsing into one unrelated
  source.
- Investment-advice questions must reframe into useful news context without direct recommendations.

## Non-Goals

- Do not add personalized financial advice, price targets, position sizing, or guaranteed outcomes.
- Do not require every live provider to return evidence.
- Do not hide provider failures or low-quality retrieval behind polished prose.
- Do not replace the product agent output with evaluator-written answers.
- Do not build a broad KMS integration in this iteration.

## Definition Of Done

- A repeatable goal-case harness captures raw outputs from the actual agent entry point.
- Goal-case reports include entry point, configuration, status, warnings, trace actions, sources,
  final answer, and case evaluation.
- Completed answers are direct and traceable.
- Limited answers answer as much as supported evidence allows and clearly state the missing piece.
- The five goal cases in `docs/tasks/goal.md` are covered by tests or an explicit smoke harness.
- Stage track records document verification commands and remaining gaps.

## Risks

- Live news providers may return sparse or noisy results.
- Same-day market data requires either a live adapter or a strong no-data disclosure path.
- Tightening relevance filters may increase limited answers before retrieval improves.
- LLM output improvements must remain bounded by deterministic citation and safety validation.
