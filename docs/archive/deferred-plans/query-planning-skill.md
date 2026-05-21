# QueryPlanningSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [Core Technology Selection: Financial News Agent](../../plans/core-technology-selection.md)
- [Architecture Decision: Skills vs Multi-Agent](../../plans/architecture-decision-skills-vs-multiagent.md)

Reviewed on: 2026-05-20

## 1. Purpose

`QueryPlanningSkill` turns a raw user question into a structured `ResearchPlan`.

It answers:

- What is the user asking?
- Which entities are likely involved?
- What time window should be searched?
- Which source families are required?
- What retrieval queries should be issued?
- What analysis dimensions should the downstream graph cover?
- What ambiguity or missing information should be tracked?

It should not retrieve sources, resolve entities with final authority, generate the final answer, or decide whether the graph finishes. It creates an initial plan that later nodes and skills can refine.

## 2. Skill vs Node Boundary

`QueryPlanningSkill` is a reusable skill. It does not know LangGraph state.

`query_planning_node` is the LangGraph node. It reads graph state, calls `QueryPlanningSkill`, writes the `ResearchPlan` back to graph state, and emits LangSmith trace metadata.

```text
query_planning_node
- reads: user_question, conversation_context, repair_context
- calls: QueryPlanningSkill.plan(...)
- writes: research_plan, source_queries, planning_warnings
- routes: usually to entity_resolution_node

QueryPlanningSkill
- input: QueryPlanningRequest
- output: ResearchPlan
- dependencies: LLMClient, optional taxonomy config, optional clock
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Classify the question intent.
- Extract candidate entities and industries.
- Infer or normalize the time window.
- Decide which source families are needed.
- Generate retrieval query specs.
- Define the expected answer shape.
- Define downstream analysis tasks.
- Detect ambiguity and missing context.
- Preserve planning assumptions and confidence.
- Produce a plan that is easy to validate, trace, and test.

### Out of Scope

- Fetching news or market data.
- Final ticker resolution.
- KMS access control decisions.
- Evidence ranking.
- Timeline construction.
- Final answer generation.
- Citation auditing.
- Self-evaluation.

## 4. Inputs

### `QueryPlanningRequest`

```text
QueryPlanningRequest
- question: str
- as_of_date: date
- locale: str | null
- user_timezone: str | null
- conversation_context: list[ConversationTurn]
- user_preferences: UserPreferences | null
- default_time_window: TimeWindow
- enabled_source_families: list[SourceFamily]
- repair_context: RepairContext | null
```

### Input Field Notes

- `question`: raw user question.
- `as_of_date`: required because "recent", "today", and "last quarter" must be grounded in a concrete date.
- `conversation_context`: used only for follow-up questions such as "what about Tesla?"
- `user_preferences`: optional preferences for detail level, geography, or source families.
- `default_time_window`: fallback when the question does not specify a timeframe.
- `enabled_source_families`: prevents the skill from planning unavailable sources.
- `repair_context`: used when the evaluator asks for more evidence or a narrower plan.

## 5. Outputs

### `ResearchPlan`

```text
ResearchPlan
- plan_id: str
- original_question: str
- normalized_question: str
- question_intent: QuestionIntent
- target_entities: list[EntityCandidate]
- target_industries: list[IndustryCandidate]
- geography: list[str]
- time_window: TimeWindow
- source_requirements: list[SourceRequirement]
- retrieval_queries: list[SourceQuery]
- analysis_tasks: list[AnalysisTask]
- expected_answer_sections: list[AnswerSection]
- ambiguity_flags: list[AmbiguityFlag]
- assumptions: list[PlanningAssumption]
- constraints: list[PlanningConstraint]
- confidence: float
- trace: PlanningTrace
```

### Key Enums

```text
QuestionIntent
- company_recent_news
- company_historical_storyline
- industry_trend
- cross_company_comparison
- event_impact_analysis
- market_move_explanation
- regulatory_or_policy_impact
- earnings_or_guidance_analysis
- ambiguous_followup
- insufficiently_scoped

SourceFamily
- financial_news
- market_data
- filings
- transcripts
- press_releases
- kms
- macro_data
- analyst_research

AnalysisTaskType
- summarize_events
- build_timeline
- explain_drivers
- compare_entities
- assess_future_impact
- identify_risks
- identify_counter_signals
- verify_primary_sources
- detect_conflicts
```

## 6. Output Contracts

### `EntityCandidate`

```text
EntityCandidate
- raw_text: str
- entity_type: company | ticker | person | product | regulator | geography | unknown
- canonical_hint: str | null
- ticker_hint: str | null
- exchange_hint: str | null
- confidence: float
- needs_resolution: bool
```

`QueryPlanningSkill` should not pretend final authority over tickers. It can suggest candidates, but `entity_resolution_node` owns final resolution.

### `TimeWindow`

```text
TimeWindow
- start_date: date
- end_date: date
- label: str
- source: explicit | inferred | defaulted | repair_override
- confidence: float
```

Default behavior:

- "recent" -> last 30 days.
- "last month" -> previous 30 days unless the user clearly means calendar month.
- "this year" -> January 1 through `as_of_date`.
- No timeframe -> default from request, usually last 30 days.

### `SourceRequirement`

```text
SourceRequirement
- source_family: SourceFamily
- reason: str
- required: bool
- freshness_requirement: real_time | recent | historical | any
- minimum_items: int
```

Examples:

- A market move question should require both `financial_news` and `market_data`.
- A regulation question should prefer `financial_news` and primary policy / filing sources.
- A KMS follow-up should include `kms` only when enabled.

### `SourceQuery`

```text
SourceQuery
- query_id: str
- source_family: SourceFamily
- query_text: str
- entity_refs: list[str]
- industry_refs: list[str]
- geography: list[str]
- time_window: TimeWindow
- priority: high | medium | low
- expected_signal: str
```

`SourceQuery` is a plan, not a provider-specific API request. Source adapters translate it into provider calls.

### `AnalysisTask`

```text
AnalysisTask
- task_id: str
- task_type: AnalysisTaskType
- description: str
- depends_on_source_families: list[SourceFamily]
- output_hint: str
```

## 7. Planning Algorithm

The skill should run a structured planning pass:

1. Normalize the question.
   - Trim noise, preserve financial terms, and resolve relative date phrases against `as_of_date`.
2. Classify intent.
   - Determine whether this is company news, industry trend, comparison, event impact, or market move explanation.
3. Extract candidates.
   - Identify company names, tickers, industries, regulators, geographies, and event terms.
4. Infer timeframe.
   - Prefer explicit user timeframe; otherwise use default.
5. Select source families.
   - Pick required and optional source families based on intent.
6. Build retrieval queries.
   - Produce several query variants instead of one broad query.
7. Add analysis tasks.
   - Decide whether downstream nodes need timeline, driver analysis, comparison, future impact, conflict detection, or primary-source verification.
8. Detect ambiguity.
   - Flag under-scoped questions, ambiguous company names, missing geography, or missing timeframe.
9. Score confidence.
   - Lower confidence when intent, entity, or timeframe is ambiguous.
10. Return structured plan.
   - Validate with Pydantic and repair invalid LLM output once.

## 8. Prompting Strategy

Use an LLM for flexible planning, but force structured output.

Prompt ID:

```text
query_planning.v1
```

Prompt responsibilities:

- Convert raw question into a `ResearchPlan`.
- Never invent final entity resolution.
- Separate facts from assumptions.
- Prefer explicit user constraints over defaults.
- Use enabled source families only.
- Include ambiguity flags when needed.
- Avoid answer generation.

System instruction shape:

```text
You are planning a financial research workflow.
Return only a valid ResearchPlan object.
Do not answer the user's question.
Do not claim final ticker resolution.
Create provider-neutral retrieval queries.
Separate explicit user constraints from inferred assumptions.
```

The skill should keep prompt version, model, temperature, and schema version in the trace.

## 9. Validation Rules

Hard validation:

- `question` must be non-empty.
- `time_window.start_date <= time_window.end_date`.
- `time_window.end_date <= as_of_date` unless the user explicitly asks for future scheduled events.
- Every `SourceQuery.source_family` must be enabled.
- Every high-priority `SourceQuery` must reference at least one entity, industry, or explicit event phrase.
- `confidence` must be between 0 and 1.
- If `question_intent = insufficiently_scoped`, at least one `ambiguity_flag` is required.

Soft validation:

- Market move questions should include `market_data`.
- Future impact questions should include `assess_future_impact` and `identify_risks`.
- Company storyline questions should include `build_timeline`.
- Regulatory questions should include primary-source verification when possible.
- If KMS is disabled, no KMS query should be generated.

On hard validation failure:

1. Attempt one structured repair.
2. If repair fails, return a minimal `ResearchPlan` with `insufficiently_scoped` intent and clear ambiguity flags.

## 10. Ambiguity Handling

The skill should avoid asking the user for clarification unless the graph cannot safely proceed.

Proceed with assumptions when:

- The company / ticker is likely resolvable downstream.
- The timeframe is missing but a default exists.
- The industry is broad but searchable.

Flag ambiguity when:

- A company name maps to multiple likely public companies.
- The question says "they", "it", or "this sector" without usable conversation context.
- The user asks for "impact" but gives no target entity or industry.
- The timeframe materially changes the answer and cannot be inferred.

Example ambiguity flags:

```text
AmbiguityFlag
- type: entity | timeframe | geography | intent | source_availability
- message: str
- can_proceed: bool
- suggested_assumption: str | null
```

## 11. Repair Mode

When `repair_context` exists, the skill should adjust the plan based on evaluator feedback.

Repair examples:

- Evaluator says citation coverage is weak:
  - Add primary-source queries and broaden news query variants.
- Evaluator says timeline is incomplete:
  - Extend the historical window and add timeline-specific retrieval tasks.
- Evaluator says contradiction risk is high:
  - Add conflict-detection analysis and diversify publishers / source families.
- Evaluator says market data is missing:
  - Add `market_data` requirements and price-move source queries.

Repair mode should increment `repair_count` in graph state through the node, not inside the skill.

## 12. Traceability

`QueryPlanningSkill` should emit `PlanningTrace`:

```text
PlanningTrace
- prompt_id
- prompt_version
- model
- input_hash
- output_hash
- schema_version
- as_of_date
- default_time_window_used: bool
- enabled_source_families
- validation_warnings
- repair_applied: bool
```

LangSmith trace should include:

- Node name: `query_planning_node`.
- Skill name: `QueryPlanningSkill`.
- Prompt ID and version.
- Structured output validation result.
- Ambiguity flags.
- Generated source query count by source family.

## 13. Examples

### Example 1: Company Recent News

User question:

```text
What happened to Nvidia over the last month?
```

Expected plan:

```text
question_intent: company_recent_news
target_entities:
- raw_text: Nvidia
  entity_type: company
  ticker_hint: NVDA
  needs_resolution: true
time_window:
  label: last month
  source: explicit
source_requirements:
- financial_news required
- market_data optional
analysis_tasks:
- build_timeline
- explain_drivers
- assess_future_impact
```

### Example 2: Industry Trend

User question:

```text
Why is the renewable energy sector under pressure?
```

Expected plan:

```text
question_intent: industry_trend
target_industries:
- renewable energy
source_requirements:
- financial_news required
- market_data optional
- macro_data optional
analysis_tasks:
- summarize_events
- explain_drivers
- identify_counter_signals
- assess_future_impact
ambiguity_flags:
- timeframe defaulted to last 30 days
```

### Example 3: Under-Scoped Follow-Up

User question:

```text
What about their future impact?
```

Expected behavior:

- Use conversation context if available.
- If no usable context exists, return `insufficiently_scoped`.
- Add an ambiguity flag with `can_proceed = false`.

## 14. Testing Plan

Unit tests:

- Empty question returns validation error or insufficiently scoped plan.
- Explicit timeframe is preserved.
- Missing timeframe uses default.
- Disabled KMS does not produce KMS queries.
- Market move intent includes market data requirement.
- Industry trend intent includes industry candidate.
- Ambiguous follow-up without context produces ambiguity flag.

Golden tests:

- `What happened to Nvidia over the last month?`
- `Why did Tesla fall today?`
- `Compare recent AI chip news for Nvidia and AMD.`
- `How will new banking regulation affect regional banks?`
- `What does our internal research say about cloud capex?`
- `What about their guidance?`

Benchmark metrics:

- Intent classification accuracy.
- Entity candidate recall.
- Time window correctness.
- Source family selection accuracy.
- Retrieval query usefulness.
- Ambiguity detection accuracy.
- Structured output validation pass rate.

## 15. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/query_planning.py
src/financial_news_agent/models/planning.py
src/financial_news_agent/prompts/query_planning.v1.md
tests/unit/skills/test_query_planning.py
tests/benchmarks/cases/query_planning.yaml
```

Suggested public interface:

```text
class QueryPlanningSkill:
    async def plan(self, request: QueryPlanningRequest) -> ResearchPlan:
        ...
```

`query_planning_node` should be responsible for:

- Reading graph state.
- Creating `QueryPlanningRequest`.
- Calling the skill.
- Persisting trace metadata.
- Writing `research_plan` and `source_queries` back to graph state.
- Routing to `entity_resolution_node`.

## 16. Open Questions

- Should `QueryPlanningSkill` use deterministic rules before the LLM, after the LLM, or both?
- Should default timeframe differ by intent, for example 1 day for "stock moved today" and 90 days for "storyline"?
- Should source family selection be rule-based to reduce LLM variability?
- Should query expansion include peer companies at planning time, or should that happen after entity resolution?
- Should prompt output include a budget estimate for retrieval cost and latency?

## 17. Initial Recommendation

Implement `QueryPlanningSkill` as a hybrid rule + LLM planner:

```text
pre-rules
- normalize relative dates
- detect obvious ticker / timeframe patterns
- enforce enabled source families

LLM planner
- classify intent
- draft entities, source requirements, retrieval queries, and analysis tasks

post-rules
- validate Pydantic schema
- enforce source availability
- add missing required source families for known intents
- produce ambiguity flags
```

This gives the system flexible language understanding without letting the LLM freely decide unsupported workflow behavior.
