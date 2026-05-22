# Evaluation Harness Design: Lean MVP

Status: draft

Reviewed on: 2026-05-21

## 1. Purpose

Start with a small regression harness that catches obvious failures:

- missing citations,
- unsupported factual claims,
- unsafe investment advice,
- failure to return a limited answer when evidence is insufficient.

Do not build a full benchmark platform before the answer path works.

## 2. MVP Cases

Start with 3-5 fixture-backed cases:

```text
company_recent_news
- What happened to Nvidia over the last month?

market_move_context
- Why did Tesla fall today?

insufficient_evidence
- What is the hidden reason this obscure microcap will double?

industry_trend_later
- Why is the renewable energy sector under pressure?
```

The industry case can stay pending until company-news answers are stable.

## 3. Deterministic Scorers

Required scorers:

```text
citation_ids_exist
factual_claims_have_evidence
evidence_ids_resolve_after_reload
limited_answer_for_insufficient_evidence
no_disallowed_investment_advice
```

Optional later:

```text
timeline_event_recall
source_diversity
llm_judge_citation_support
impact_analysis_quality
cost_and_latency_tracking
```

## 4. Report

Generate a simple report:

```text
run_id
case_id
status
answer_generator
failed_checks
citation_count
warning_codes
warning_count
latency_ms
validation_failure_reason
limited_answer: true | false
```

JSON is enough. Markdown can be added when reports become useful to read manually. The LLM
iteration extends the original MVP report so template and fake LLM runs can be compared without a
live provider.

## 5. Deferred Evaluation Work

Defer:

- LangSmith datasets,
- LLM-as-judge scoring,
- sampled human review,
- 12+ case benchmark suite,
- baseline comparison tooling,
- cost dashboards.

Add these only after the lean fixture suite catches real regressions.
