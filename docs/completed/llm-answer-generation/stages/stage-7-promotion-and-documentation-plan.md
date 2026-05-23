# Stage 7 Plan: Promotion and Documentation

Status: draft

Created on: 2026-05-21

Parent plan: [`../staged-execution-plan.md`](../staged-execution-plan.md)

## Goal

Make LLM answer generation the documented completed-answer path while keeping offline development
stable.

## Promotion Criteria

Promote LLM mode only when:

- fake-client regression cases pass without credentials,
- live smoke test is documented and skipped by default,
- completed live output is non-template,
- citation markers and claim evidence IDs validate exactly,
- safety blocklist tests pass,
- provider failure degradation is tested,
- persisted run metadata reloads with prompt/provider telemetry.

## Documentation Tasks

- Update README examples for template, fake LLM, and live LLM modes.
- Document structured config and environment override examples.
- Document citation marker format.
- Document latency target versus timeout.
- Document retry and degradation behavior.
- Document prompt version and template hash semantics.
- Document offline and live evaluation commands.
- Document how to compare template and LLM outputs using the regression harness.

## Completion Package

When the iteration is implemented, create a completed package under `docs/completed/`. That package
can contain implementation records or completion summaries. Keep these draft plan files as plans.

## Suggested Files

```text
README.md
docs/completed/llm-answer-generation/llm-answer-generation-iteration-plan.md
docs/completed/llm-answer-generation/staged-execution-plan.md
docs/plans/evaluation-harness-design.md
docs/completed/llm-answer-generation/
```

## Non-Goals

- Deleting template support.
- Making live credentials mandatory for local tests.
- Turning the agent into an investment-advice product.

## Exit Criteria

- Documented live configuration uses LLM generation for completed answers.
- Offline tests remain deterministic.
- Docs clearly state that template generation is fallback/test behavior.
- Regression report can compare template and LLM status, citation counts, warnings, latency, and
  failure reasons.
- Final verification records `pytest` and `ruff check .` results.
