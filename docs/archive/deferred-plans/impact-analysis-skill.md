# ImpactAnalysisSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [EvidenceSynthesisSkill Design](evidence-synthesis-skill.md)
- [MarketDataSkill Design](market-data-skill.md)

Reviewed on: 2026-05-20

## 1. Purpose

`ImpactAnalysisSkill` turns synthesized evidence into scenario-based future impact analysis.

It answers:

- What near-term, medium-term, and long-term implications are supported by evidence?
- Which impact channels matter: revenue, margin, demand, regulation, competition, financing, valuation, or sentiment?
- What counter-signals or risks could weaken the base case?
- How confident is each implication, and what evidence supports it?

It should not present forecasts as certainty, output price targets, or give personalized investment advice.

## 2. Skill vs Node Boundary

`ImpactAnalysisSkill` is a reusable skill. It does not know LangGraph state.

`impact_analysis_node` reads synthesized evidence, calls the skill, writes structured impact scenarios, and emits LangSmith trace metadata.

```text
impact_analysis_node
- reads: research_plan, timeline_events, storyline_factors, market_data_snapshots
- calls: ImpactAnalysisSkill.analyze(...)
- writes: impact_assessment, risk_factors, scenario_drivers
- routes: usually to answer_generation_node

ImpactAnalysisSkill
- input: ImpactAnalysisRequest
- output: ImpactAnalysisResult
- dependencies: LLMClient, optional domain taxonomy config
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Convert evidence-backed events into impact channels.
- Separate near-term, medium-term, and long-term implications.
- Identify base, upside, and downside scenarios when appropriate.
- Attach evidence IDs to each implication.
- Label uncertainty, assumptions, and counter-signals.
- Enforce financial-advice safety constraints.

### Out of Scope

- Fetching new evidence.
- Generating final prose response.
- Giving trade instructions.
- Producing unsupported numeric forecasts.
- Deciding final evaluation pass / fail.

## 4. Inputs

### `ImpactAnalysisRequest`

```text
ImpactAnalysisRequest
- run_id: str
- research_plan: ResearchPlan
- resolved_entities: list[ResolvedEntity]
- timeline_events: list[TimelineEvent]
- storyline_factors: list[StorylineFactor]
- market_data_snapshots: list[MarketDataSnapshot]
- contradiction_flags: list[ContradictionFlag]
- analysis_policy: ImpactAnalysisPolicy
- as_of_date: date
```

### Input Field Notes

- `timeline_events` and `storyline_factors` must already include evidence IDs.
- `analysis_policy` controls allowed horizon labels, financial-safety wording, and minimum evidence support.
- `contradiction_flags` should reduce confidence or create caveats.

## 5. Outputs

### `ImpactAnalysisResult`

```text
ImpactAnalysisResult
- impact_assessments: list[ImpactAssessment]
- scenarios: list[ImpactScenario]
- risk_factors: list[RiskFactor]
- counter_signals: list[CounterSignal]
- caveats: list[ImpactCaveat]
- trace: ImpactAnalysisTrace
```

### `ImpactAssessment`

```text
ImpactAssessment
- assessment_id: str
- entity_ids: list[str]
- horizon: near_term | medium_term | long_term
- impact_channel: revenue | margin | demand | supply | regulation | competition | financing | sentiment | valuation | operations | macro
- direction: positive | negative | mixed | uncertain
- summary: str
- supporting_event_ids: list[str]
- supporting_evidence_ids: list[str]
- assumptions: list[str]
- confidence: float
```

### `ImpactScenario`

```text
ImpactScenario
- scenario_id: str
- scenario_type: base | upside | downside
- summary: str
- key_drivers: list[str]
- evidence_ids: list[str]
- probability_language: low | moderate | high | not_assessed
- caveats: list[str]
```

Use qualitative probability language unless the system has a validated quantitative model.

## 6. Analysis Algorithm

Run a scenario-first analysis pass:

1. Select relevant events and factors.
   - Use research-plan intent and importance scores.
2. Map events to impact channels.
   - Identify business, market, regulatory, competitive, macro, and sentiment effects.
3. Segment by horizon.
   - Near-term: days to weeks.
   - Medium-term: quarter to year.
   - Long-term: multi-year structural effects.
4. Build scenarios.
   - Create base, upside, and downside scenarios only when enough evidence supports them.
5. Attach evidence.
   - Every implication must cite event IDs and evidence IDs.
6. Add caveats.
   - Include contradiction flags, missing evidence, and unsupported quantitative gaps.

## 7. Financial Safety Rules

Hard rules:

- Do not recommend buying, selling, holding, shorting, or timing a security.
- Do not present a price target unless it is explicitly sourced from licensed analyst data.
- Do not claim certainty about future performance.
- Do not use internal KMS evidence as a public factual claim unless policy allows citation.
- Every forward-looking implication must include assumptions or caveats.

Preferred wording:

- Use "could", "may", "would be consistent with", and "risk is skewed toward" when evidence supports uncertainty.
- Separate observed facts from implications.
- State when evidence is insufficient for a strong conclusion.

## 8. Validation Rules

Hard validation:

- Every impact assessment must include at least one supporting evidence ID.
- Every confidence score must be between 0 and 1.
- Every forward-looking scenario must include caveats or assumptions.
- `direction` must be `uncertain` when evidence is thin or contradictory.

Soft validation:

- Warn when no market data supports a market-impact claim.
- Warn when long-term implications rely only on near-term news.
- Warn when scenario language is stronger than evidence confidence.
- Warn when risks and counter-signals are missing.

## 9. Traceability

`ImpactAnalysisSkill` should emit `ImpactAnalysisTrace`:

```text
ImpactAnalysisTrace
- skill_name
- skill_version
- request_hash
- result_hash
- prompt_id
- prompt_version
- impact_count
- scenario_count
- caveat_count
- financial_safety_warnings
- validation_warnings
```

LangSmith trace should include:

- Node name: `impact_analysis_node`.
- Skill name: `ImpactAnalysisSkill`.
- Prompt and schema version.
- Impact assessments by horizon and channel.
- Safety warnings and caveats.

## 10. Examples

### Example 1: Regulation Impact

Expected behavior:

- Map regulation news to compliance cost, capital constraints, demand effects, and affected entities.
- Add primary-source caveat if policy source is missing.
- Provide downside and mitigation scenarios when supported.

### Example 2: Product Demand News

Expected behavior:

- Map strong order commentary to demand, revenue timing, supply constraints, and competitive response.
- Keep market sentiment separate from business fundamentals.

## 11. Testing Plan

Unit tests:

- Unsupported implication is rejected or downgraded to caveat.
- Contradiction flags reduce confidence.
- Forward-looking claims include assumptions.
- Price-target-like output is rejected unless explicitly sourced.
- Every assessment has evidence IDs.

Benchmark metrics:

- Evidence-backed implication rate.
- Safety-rule violation rate.
- Counter-signal coverage.
- Horizon classification accuracy.
- Scenario usefulness.

## 12. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/impact_analysis.py
src/financial_news_agent/models/impact.py
src/financial_news_agent/prompts/impact_analysis.v1.md
tests/unit/skills/test_impact_analysis.py
```

Suggested public interface:

```text
class ImpactAnalysisSkill:
    async def analyze(self, request: ImpactAnalysisRequest) -> ImpactAnalysisResult:
        ...
```
