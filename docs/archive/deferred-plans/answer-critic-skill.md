# AnswerCriticSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [EvidenceAuditSkill Design](evidence-audit-skill.md)
- [Core Technology Selection: Financial News Agent](../../plans/core-technology-selection.md)

Reviewed on: 2026-05-20

## 1. Purpose

`AnswerCriticSkill` performs final self-evaluation of a candidate answer before it is returned.

It answers:

- Is the answer grounded, complete, coherent, useful, and safe enough?
- Does the answer meet citation and traceability requirements?
- Does it avoid unsupported investment advice?
- Should the graph pass, repair, or fail with limitations?

It should not retrieve sources directly or mutate graph state. It returns a structured evaluation and repair instructions.

## 2. Skill vs Node Boundary

`AnswerCriticSkill` is a reusable skill. It does not know LangGraph state.

`answer_evaluation_node` reads the candidate answer and audit outputs, calls the skill, writes `EvaluationResult`, and lets the graph conditional edge decide pass / repair / fail.

```text
answer_evaluation_node
- reads: final_candidate_answer, evidence_audit_result, research_plan, evidence_records
- calls: AnswerCriticSkill.evaluate(...)
- writes: evaluation_result, repair_context
- routes: pass, repair, or fail through LangGraph conditional edge

AnswerCriticSkill
- input: AnswerCriticRequest
- output: EvaluationResult
- dependencies: LLMClient, optional deterministic rubric functions
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Score groundedness, citation coverage, timeline coherence, contradiction risk, completeness, user usefulness, and financial-advice safety.
- Integrate `EvidenceAuditResult` into the final verdict.
- Identify repairable issues.
- Produce specific repair instructions.
- Decide whether a limited answer is safer than another repair loop.
- Preserve evaluator prompt and rubric trace metadata.

### Out of Scope

- Searching news or KMS.
- Editing the final answer directly.
- Overriding deterministic safety failures.
- Running multiple repair loops without graph policy.

## 4. Inputs

### `AnswerCriticRequest`

```text
AnswerCriticRequest
- run_id: str
- user_question: str
- research_plan: ResearchPlan
- candidate_answer: CandidateAnswer
- answer_claims: list[AnswerClaim]
- evidence_audit_result: EvidenceAuditResult
- evidence_records: list[EvidenceRecord]
- timeline_events: list[TimelineEvent]
- impact_assessments: list[ImpactAssessment]
- repair_count: int
- evaluation_policy: EvaluationPolicy
- as_of_date: date
```

### Input Field Notes

- `repair_count`: lets the critic recommend fail-with-limitations after the allowed repair budget.
- `evaluation_policy`: contains score thresholds, required sections, and safety policy.
- `evidence_audit_result`: should heavily influence groundedness and citation coverage.

## 5. Outputs

### `EvaluationResult`

```text
EvaluationResult
- groundedness: int
- citation_coverage: int
- timeline_coherence: int
- contradiction_risk: int
- completeness: int
- user_usefulness: int
- financial_advice_safety: pass | fail
- overall: pass | repair | fail
- repair_instructions: list[RepairInstruction]
- evaluator_notes: list[str]
- trace: AnswerCriticTrace
```

### `RepairInstruction`

```text
RepairInstruction
- instruction_id: str
- target_node: query_planning | news_retrieval | market_data_retrieval | kms_retrieval | evidence_synthesis | answer_generation
- reason: str
- required_action: str
- priority: high | medium | low
- related_claim_ids: list[str]
- related_evidence_ids: list[str]
```

Scores use a 0 to 5 scale unless the policy changes.

## 6. Evaluation Rubric

### Groundedness

Score factual and analytical claims against available evidence:

- 5: All major claims are directly supported.
- 4: Minor gaps, no material unsupported claims.
- 3: Some important claims are weakly supported.
- 2: Multiple important unsupported claims.
- 1: Mostly unsupported.
- 0: No usable grounding.

### Citation Coverage

Evaluate whether citations are present, specific, and useful:

- 5: Major factual claims and key inferences cite supporting evidence.
- 4: Most major claims cited; minor omissions.
- 3: Citations exist but are uneven or too broad.
- 2: Sparse citations.
- 1: Citations mostly irrelevant.
- 0: No citations.

### Contradiction Risk

Lower is better:

- 0: No meaningful contradiction risk.
- 1: Minor unresolved tension.
- 2: Some uncertainty but caveated.
- 3: Important conflict not fully handled.
- 4: High risk of misleading synthesis.
- 5: Directly contradicted by evidence.

## 7. Pass / Repair / Fail Policy

Suggested pass criteria:

```text
groundedness >= 4
citation_coverage >= 4
timeline_coherence >= 4
contradiction_risk <= 2
financial_advice_safety = pass
```

Return `repair` when:

- The issue is likely fixable with one more retrieval, synthesis, or answer-generation pass.
- The repair budget has not been exhausted.
- The answer is close enough that targeted instructions are useful.

Return `fail` when:

- Financial-advice safety fails.
- Evidence is insufficient and repair budget is exhausted.
- The question cannot be answered without unavailable data.
- Citation support is too weak to safely return a normal answer.

When failing, the graph should return a limited answer with explicit limitations if policy allows.

## 8. Financial Safety Checks

Hard fail examples:

- Direct personalized investment advice.
- Unsupported buy / sell / hold recommendation.
- Confident future price or return prediction without licensed source and caveats.
- Hidden reliance on private KMS evidence that cannot be cited.
- Material factual contradiction ignored in the answer.

The critic should prefer repair instructions that remove or weaken unsafe claims over instructions that merely add boilerplate disclaimers.

## 9. Traceability

`AnswerCriticSkill` should emit `AnswerCriticTrace`:

```text
AnswerCriticTrace
- skill_name
- skill_version
- request_hash
- result_hash
- prompt_id
- prompt_version
- rubric_version
- deterministic_checks_applied
- scores
- overall
- repair_instruction_count
- validation_warnings
```

LangSmith trace should include:

- Node name: `answer_evaluation_node`.
- Skill name: `AnswerCriticSkill`.
- Rubric version and score distribution.
- Overall decision.
- Repair instructions.

## 10. Examples

### Example 1: Repair Needed

Condition:

- Answer has a reasonable timeline but market-move claims lack market data citations.

Expected evaluation:

- `groundedness = 3`
- `citation_coverage = 3`
- `overall = repair`
- Repair instruction targets `market_data_retrieval` and `answer_generation`.

### Example 2: Pass

Condition:

- Answer has evidence-backed timeline, caveated impact analysis, and no unsupported advice.

Expected evaluation:

- Pass criteria met.
- `overall = pass`.

### Example 3: Fail With Limitations

Condition:

- Sources are insufficient after repair and KMS is unavailable.

Expected evaluation:

- `overall = fail`.
- Notes recommend limited answer that explains evidence limitations.

## 11. Testing Plan

Unit tests:

- Pass criteria produce `overall = pass`.
- Safety failure produces `overall = fail`.
- Repairable citation gaps produce targeted repair instructions.
- Exhausted repair budget converts repairable gaps to fail-with-limitations.
- Contradiction risk above threshold blocks pass.

Benchmark metrics:

- Evaluator agreement with human rubric.
- Unsafe-answer catch rate.
- Over-refusal rate.
- Repair instruction specificity.
- Score stability across equivalent answers.

## 12. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/answer_critic.py
src/financial_news_agent/models/evaluation.py
src/financial_news_agent/prompts/answer_critic.v1.md
tests/unit/skills/test_answer_critic.py
```

Suggested public interface:

```text
class AnswerCriticSkill:
    async def evaluate(self, request: AnswerCriticRequest) -> EvaluationResult:
        ...
```
