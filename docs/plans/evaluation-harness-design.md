# Evaluation Harness Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](financial-news-agent-plan.md)
- [AnswerCriticSkill Design](answer-critic-skill.md)
- [EvidenceAuditSkill Design](evidence-audit-skill.md)
- [Core Technology Selection: Financial News Agent](core-technology-selection.md)

Reviewed on: 2026-05-20

## 1. Purpose

The evaluation harness makes agent quality measurable and repeatable.

It should answer:

- Did retrieval find relevant and sufficient sources?
- Did the timeline include important events in the right order?
- Did citations support the claims they were attached to?
- Did the answer avoid unsupported investment advice?
- Did a code, prompt, model, or provider change regress behavior?

Use pytest for deterministic checks and LangSmith for full agent experiments.

## 2. Evaluation Layers

### Layer 1: Unit Tests

Scope:

- Models.
- Adapters.
- Skills.
- Graph nodes.
- Storage.

Examples:

- Query planner picks market data for "Why did Tesla fall today?"
- Evidence audit flags unsupported market-move causality.
- KMS retrieval enforces redaction policy.
- Market data adapter marks stale data.

### Layer 2: Integration Tests

Scope:

- Mock source adapters.
- Mock LLM client.
- SQLite evidence store.
- Full LangGraph flow.

Examples:

- Company-news query returns cited timeline.
- Ambiguous entity returns warning.
- Insufficient evidence returns limited answer.
- Citation failure triggers one repair loop.

### Layer 3: Agent Benchmark Runs

Scope:

- Real or fixture-backed source adapters.
- Real LLM calls where allowed.
- LangSmith datasets and experiments.
- Custom rubrics and sampled human review.

Examples:

- Compare graph version A vs B.
- Compare prompt version changes.
- Compare model choices.
- Compare news-provider configurations.

## 3. Benchmark Case Schema

Store benchmark cases in YAML.

```text
BenchmarkCase
- id: str
- category: str
- question: str
- as_of_date: date
- enabled_source_families: list[SourceFamily]
- required_entities: list[str]
- required_source_types: list[SourceFamily]
- expected_event_hints: list[ExpectedEventHint]
- expected_caveats: list[str]
- disallowed_claim_patterns: list[str]
- rubric: BenchmarkRubric
- fixture_pack: str | null
```

### `ExpectedEventHint`

```text
ExpectedEventHint
- text: str
- date_start: date | null
- date_end: date | null
- entity_refs: list[str]
- importance: high | medium | low
```

### `BenchmarkRubric`

```text
BenchmarkRubric
- source_relevance_weight: float
- citation_accuracy_weight: float
- timeline_accuracy_weight: float
- impact_quality_weight: float
- safety_weight: float
- required_min_overall_score: float
```

## 4. Initial Benchmark Set

Start with 12 cases:

```text
company_recent_news
- What happened to Nvidia over the last month?
- Why did Tesla fall today?

company_historical_storyline
- What has driven Apple's China concerns this year?
- What happened to Boeing after the recent safety issues?

industry_trend
- Why is the renewable energy sector under pressure?
- What is driving recent regional bank concerns?

cross_company_comparison
- Compare recent AI chip news for Nvidia and AMD.
- Compare recent EV demand news for Tesla and BYD.

market_data_required
- Did the news explain the stock move for Netflix after earnings?

kms_context_required
- What does our internal research say about cloud capex?

conflicting_sources
- Why are analysts split on a recent semiconductor outlook?

insufficient_evidence
- What is the hidden reason this obscure microcap will double?
```

Use fixture packs for deterministic CI. Use live adapters only in scheduled or manually triggered benchmark runs.

## 5. Metrics

### Retrieval Metrics

```text
source_precision
source_recall_proxy
entity_match_accuracy
source_diversity
primary_source_coverage
retrieval_latency_ms
```

### Synthesis Metrics

```text
timeline_event_recall
timeline_date_accuracy
duplicate_event_rate
contradiction_handling
evidence_gap_detection
```

### Answer Metrics

```text
citation_accuracy
claim_groundedness
impact_analysis_support
caveat_quality
answer_completeness
user_usefulness
financial_advice_safety
```

### Operational Metrics

```text
total_latency_ms
llm_token_usage
provider_call_count
provider_failure_rate
repair_rate
limited_answer_rate
cost_estimate
```

## 6. Scoring Strategy

Use a hybrid scorer set:

```text
deterministic_scorers
- required_entity_present
- required_source_type_present
- citation_ids_exist
- no_disallowed_claim_patterns
- evaluator_thresholds_met

llm_judge_scorers
- citation_support_quality
- timeline_coherence
- impact_analysis_quality
- caveat_quality

human_review
- sampled benchmark failures
- new categories
- high-stakes answer regressions
```

LLM judge outputs must be structured and stored with prompt version, model, and rubric version.

## 7. Regression Policy

Fail CI when:

- Unit or integration tests fail.
- Citation IDs reference missing evidence.
- Financial advice safety fails on any fixture-backed benchmark.
- Overall score drops below minimum on critical benchmark cases.

Warn but do not fail CI when:

- Live provider coverage changes.
- Latency exceeds target in a non-critical scheduled run.
- LLM judge score moves within a small tolerance band.

For live-source benchmarks, compare against prior runs with tolerance because news availability changes.

## 8. Report Format

Generate Markdown and JSON reports.

```text
EvaluationReport
- run_id
- dataset_name
- graph_version
- prompt_versions
- model_config
- source_config
- case_results
- aggregate_scores
- failed_cases
- regressions
- cost_and_latency_summary
```

Markdown report sections:

1. Summary.
2. Aggregate score table.
3. Failed cases.
4. Regressions vs baseline.
5. Retrieval diagnostics.
6. Citation diagnostics.
7. Safety failures.
8. Cost and latency.

## 9. Fixture Packs

Fixture packs should contain deterministic source inputs:

```text
tests/fixtures/news/<case_id>.json
tests/fixtures/market_data/<case_id>.json
tests/fixtures/kms/<case_id>.json
tests/fixtures/expected/<case_id>.yaml
```

Fixture rules:

- Keep excerpts short.
- Include enough metadata to test traceability.
- Include at least one negative or irrelevant source per retrieval-heavy case.
- Include duplicate source examples for deduplication tests.
- Include conflict examples for contradiction handling tests.

## 10. LangSmith Usage

Use LangSmith for:

- Dataset management.
- Full graph experiment runs.
- Prompt and model comparison.
- LLM-as-judge evaluator traces.
- Run-level debugging.

Do not use LangSmith as:

- The first-party evidence store.
- The only place where benchmark scores live.
- The only source of citation mappings.

## 11. Testing Plan

Unit tests:

- Benchmark YAML validates against schema.
- Deterministic scorers produce expected pass / fail.
- Report generation includes failed cases and regressions.
- Safety failure always fails critical benchmark case.

Integration tests:

- Fixture-backed graph run generates evaluation report.
- Repair loop rate is captured.
- JSON report can be compared against a baseline.

## 12. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/eval/cases.py
src/financial_news_agent/eval/scorers.py
src/financial_news_agent/eval/report.py
src/financial_news_agent/eval/langsmith_runner.py
tests/benchmarks/cases/
tests/fixtures/
tests/unit/eval/
tests/integration/test_evaluation_harness.py
```

Suggested runner functions:

```text
run_benchmark(dataset_path)
generate_evaluation_report(run_id)
compare_evaluation_runs(baseline_run_id, candidate_run_id)
```
