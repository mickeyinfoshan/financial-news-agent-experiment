# LLM Question Planning Iteration Plan

Status: completed

Created on: 2026-05-23

Related goal:

- [`../../tasks/goal.md`](../../tasks/goal.md)

Related rules:

- [`../../rules/iteration-development-framework.md`](../../rules/iteration-development-framework.md)

## 1. Goal

Replace the current hard-coded question planning path with a default LLM-driven planner.

The first planning capability should be intentionally small. It should make the existing pipeline
useful beyond the Nvidia proof slice without introducing a broad research-planning framework.

The iteration succeeds when the pipeline can plan ordinary company and industry questions through
an LLM-generated `QuestionPlan`, validate that plan, and either execute it or return a limited
answer with a clear planning warning.

## 2. Problem

The current `plan_question()` behavior is too narrow to be useful:

- it only recognizes Nvidia / NVDA,
- it treats `today` as one day and almost everything else as thirty days,
- it does not distinguish company questions from industry questions,
- it does not reliably decide when market data is needed,
- it uses deterministic patterns as the planning brain rather than as safety checks.

This blocks the product goal because the agent cannot answer arbitrary company or industry
questions in a traceable way if the first step of the pipeline is a hard-coded demo planner.

## 3. Architecture Direction

Use a default LLM planner that returns a minimal structured `QuestionPlan`.

Target flow:

```text
question
  -> LLMQuestionPlanner
  -> validated QuestionPlan
  -> news search
  -> optional market data
  -> answer generator
  -> deterministic quality gate
```

The planner may use an LLM to understand the question, but the application owns:

- schema validation,
- bounded defaults,
- safety downgrade behavior,
- warnings,
- trace metadata,
- and fail-closed limited answers.

## 4. Minimal QuestionPlan

Keep the plan small enough to serve the current pipeline:

```text
QuestionPlan
- entity_name: str
- tickers: list[str]
- search_query: str
- days: int
- minimum_evidence_count: int
- needs_market_data: bool
- requires_investment_advice_guard: bool
- planning_warnings: list[RunWarning]
```

Do not introduce a larger `ResearchPlan`, source-requirement matrix, analysis task graph, or
timeline / impact schema in this iteration.

## 5. Default LLM Rule

The production planning path must be LLM by default.

Hard constraints:

- Do not add a planner provider environment variable such as `FINANCIAL_PLANNER`.
- Do not add a planner mode switch such as `llm | heuristic`.
- Do not silently fall back from failed LLM planning to the old hard-coded planner.
- Use dependency injection for tests that need fake planner or fake LLM behavior.
- If default LLM planning cannot produce a valid plan, return a limited answer with a
  `planning_failed` warning.

Small deterministic pre-checks are allowed only for input validation and safety support. They must
not become a replacement planning system.

## 6. Non-Goals

This iteration does not implement:

- evidence synthesis,
- impact analysis models,
- LangGraph or multi-agent orchestration,
- KMS retrieval,
- a generic provider registry,
- a planner configuration switch,
- a broad benchmark suite,
- investment recommendations,
- or a full industry taxonomy.

## 7. Traceability and Self-Evaluation

Planning traceability should be lightweight:

- record whether planning succeeded,
- record warning codes for invalid or incomplete plans,
- record the plan fields used by retrieval,
- preserve prompt/model metadata where the existing LLM client makes it available,
- keep deterministic safety and citation checks as the final answer gate.

Self-evaluation for this iteration means the system validates the LLM plan before executing it and
returns a limited answer when the plan is not trustworthy.

## 8. Definition of Done

The iteration is done when:

- `plan_question()` is no longer the production planning brain,
- the default production path uses `LLMQuestionPlanner`,
- there is no planner provider configuration switch,
- invalid LLM planner output returns a limited answer with `planning_failed`,
- tests use fake planner or fake LLM injection instead of changing production planner mode,
- Nvidia, Tesla, renewable-energy industry, investment-advice, and planner-failure cases are
  covered in regression tests,
- existing citation and safety quality gates still run after answer generation,
- docs explain that LLM planning is the default behavior,
- and all stage tracks and completion records are archived under
  `docs/completed/llm-question-planning/` when complete.

## 9. Major Risks

- Default LLM planning can break offline tests unless tests inject fake planner behavior.
- Planner output may look valid while producing weak search queries.
- Industry queries may have limited live-provider support.
- Planning failure must be clear to users instead of hidden behind old hard-coded behavior.
- Adding too many fields too early would recreate the over-designed research-plan problem this
  iteration is meant to avoid.
