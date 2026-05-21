# Architecture Decision: Skills vs Multi-Agent

## Context

The financial news agent needs to answer questions about companies, stocks, and industries using recent / historical news, structured API data, and optional KMS knowledge. The most important requirements are:

- Source traceability.
- Explainable reasoning from evidence to conclusion.
- Self-evaluation before returning the answer.
- Repeatable evaluation through a harness.

The key architecture question is whether the system should be primarily skill-based or designed as a multi-agent system.

## Option 1: Skill-Based Design

In this design, one main orchestrator controls the workflow and calls well-defined skills / tools such as news search, market data retrieval, KMS retrieval, evidence synthesis, citation audit, and answer evaluation.

For this project, the main orchestrator should be implemented with LangGraph. Graph nodes and skills are separate concepts:

- Graph nodes are LangGraph execution steps that read and update graph state.
- Skills are reusable typed capability modules called by nodes.

LangGraph owns state flow, conditional edges, repair loops, and checkpoint-friendly execution. Skills own domain logic and provider-neutral capability boundaries.

### Pros

- Clear module boundaries.
- Easier traceability because every graph node and every skill call can log inputs, outputs, sources, and trace IDs.
- Easier to test with a repeatable evaluation harness.
- More predictable latency and cost.
- Easier to debug and operate in an MVP.
- Better fit for strict citation and evidence requirements.

### Cons

- The workflow may become too linear for broad research questions.
- The quality of decomposition depends heavily on the main orchestrator.
- Less natural support for parallel research or independent critical review.
- Complex industry questions may need additional orchestration logic to cover enough perspectives.

## Option 2: Multi-Agent Design

In this design, multiple specialized agents collaborate, for example:

- News Research Agent.
- Market Data Agent.
- Industry Context Agent.
- KMS Research Agent.
- Evidence Auditor Agent.
- Critic / Risk Review Agent.

### Pros

- Better fit for complex financial research tasks.
- Enables parallel retrieval and analysis.
- Supports multiple perspectives and adversarial review.
- Can separate research, synthesis, and critique responsibilities.
- Useful when the question spans multiple companies, industries, regions, or data types.

### Cons

- Higher coordination complexity.
- Harder traceability because multiple agents may produce intermediate interpretations.
- More opportunities for duplicated retrieval, inconsistent assumptions, or conflicting conclusions.
- Higher latency and token / API cost.
- Harder to debug and evaluate.
- Risk of over-engineering during the MVP phase.

## Decision

Use a hybrid architecture:

```text
LangGraph Orchestrator
├── QueryPlanningNode -> QueryPlanningSkill
├── EntityResolutionNode -> EntityResolutionSkill
├── NewsRetrievalNode -> NewsSearchSkill
├── MarketDataRetrievalNode -> MarketDataSkill
├── KMSRetrievalNode -> KMSRetrievalSkill
├── EvidenceSynthesisNode -> EvidenceSynthesisSkill
├── ImpactAnalysisNode -> ImpactAnalysisSkill
├── AnswerGenerationNode -> structured answer prompt / LLM client
├── EvidenceAuditNode -> EvidenceAuditSkill
└── AnswerEvaluationNode -> AnswerCriticSkill

Optional Multi-Agent Layer
├── News Research Agent
├── Market / Financial Data Agent
├── Industry Context Agent
└── Critic / Risk Review Agent
```

The base architecture should be LangGraph-orchestrated and skill-based. Multi-agent collaboration should be introduced only as an enhancement layer for complex research scenarios, such as parallel evidence gathering, cross-checking, contradiction detection, and risk critique.

## Rationale

The task's hardest requirements are traceability, self-evaluation, and repeatable quality measurement. These are easier to guarantee when each capability is implemented as a structured skill with explicit inputs and outputs, and when the workflow itself is represented as a LangGraph state machine with distinct graph nodes.

A pure multi-agent system may look more powerful, but it can make provenance, cost, latency, and evaluation harder to control. For the MVP, this extra complexity is not justified.

LangSmith should be used with LangGraph for observability and evaluation. It should capture graph traces, model calls, datasets, experiments, and evaluator results. It should not replace the first-party evidence store, citation mappings, source hashes, or retention-sensitive financial data.

## Final Conclusion

Start with:

```text
LangGraph orchestrator + thin graph nodes + typed skills + LangSmith observability + strict self-evaluation
```

Then evolve into:

```text
orchestrated multi-agent research + structured evidence records
```

This keeps the MVP simple and measurable, while preserving a path toward deeper multi-agent research when the system needs broader coverage or independent critique.
