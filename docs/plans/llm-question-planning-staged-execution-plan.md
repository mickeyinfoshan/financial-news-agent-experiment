# Staged Execution Plan: LLM Question Planning

Status: draft

Created on: 2026-05-23

Related plan: [`llm-question-planning-iteration-plan.md`](llm-question-planning-iteration-plan.md)

Detailed stage plans: [`llm-question-planning-stages/`](llm-question-planning-stages/README.md)

## 1. Principle

Make the first step of the agent real without expanding the whole architecture.

Each stage should either:

- move planning behind a narrow boundary,
- make LLM planning deterministic enough to test,
- make the production default LLM-driven,
- or prove that planner output changes retrieval behavior.

Do not add a broad `ResearchPlan`, graph orchestration, or planner configuration switch.

## 2. Stage Overview

| Stage | Plan | Outcome |
|---|---|---|
| 1 | [Planner Boundary and Minimal Contract](llm-question-planning-stages/stage-1-planner-boundary-and-minimal-contract-plan.md) | The pipeline can receive a minimal `QuestionPlan` from a planner boundary |
| 2 | [LLM Planner Contract and Fake Client](llm-question-planning-stages/stage-2-llm-planner-contract-and-fake-client-plan.md) | LLM JSON planning can be validated and tested offline |
| 3 | [Default LLM Wiring and Fail-Closed Behavior](llm-question-planning-stages/stage-3-default-llm-wiring-and-fail-closed-behavior-plan.md) | The default production planner is LLM-driven with no planner mode switch |
| 4 | [Planner-Driven Retrieval Behavior](llm-question-planning-stages/stage-4-planner-driven-retrieval-behavior-plan.md) | Search query, ticker, time window, market-data, and safety behavior come from the plan |
| 5 | [Regression, Documentation, and Archive](llm-question-planning-stages/stage-5-regression-documentation-and-archive-plan.md) | Planning behavior is covered by regression cases and documented as the default path |

## 3. Standard Checks

Run after each implementation stage:

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Live checks remain opt-in and must not be required for local verification:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/live
```

## 4. Stage Commit Format

Each implemented stage should use the stage commit format:

```text
feat(stage-<number>): <summary>
```

Planning-only refinements may use:

```text
docs(plans): refine llm question planning iteration
```

## 5. Revisit Triggers

Consider a larger research-planning model only after this thin planner has real pressure:

- multiple downstream tools need fields not in `QuestionPlan`,
- industry retrieval needs explicit source-family routing,
- repair retrieval loops are added,
- or evaluation shows search queries are the main answer-quality bottleneck.

Until then, keep the planner contract small.
