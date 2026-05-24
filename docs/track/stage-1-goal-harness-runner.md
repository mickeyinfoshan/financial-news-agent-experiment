# Stage 1: Goal Harness Runner

Status: completed

Iteration: answerfulness recovery

Completed on: 2026-05-24

## Implemented Scope

- Added `financial_news_agent.evaluation.goal_harness` as a repeatable goal-case harness.
- The harness loads the five cases from `docs/tasks/goal.md`.
- The default runner executes the actual project entry point:

```text
financial_news_agent.pipeline.run_financial_news_answer
```

- Reports capture entry point, invocation, safe config fields, status, route, warnings, trace
  actions, stop reason, providers, source titles, evidence count, citation count, and raw
  `final_answer`.
- Answerfulness is evaluated before other deterministic checks.
- Runner exceptions are reported as `blocked`.
- Added unit coverage proving raw agent answers are preserved and generic limited prefixes fail
  answerfulness.
- Documented the goal harness command in `README.md` and the evaluation module README.
- Ignored local generated `artifacts/` reports.

## Exit Criteria

- Harness can run all five goal cases from an importable function: done.
- Harness can run from a command: done.
- Report exposes raw final answers and enough metadata to debug failures: done.
- Tests prove evaluator-written summaries cannot be mistaken for captured agent answers: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_goal_harness.py
```

Result: 5 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_goal_harness.py tests/unit/test_regression_harness_unit.py
```

Result: 11 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/evaluation tests/unit/test_goal_harness.py
```

Result: all checks passed.

```text
uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --help
```

Result: command help rendered successfully.

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path artifacts/reports/goal-harness-stage1.json
```

Result: command ran all five goal cases and exited non-zero because the current agent still has
answerfulness failures. The generated local report showed `passed=false`.

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 170 passed, 6 skipped.

## Harness Findings After Stage

The Stage 1 harness now makes the current failures explicit:

- `company_recent_storyline`: failed answerfulness due to generic partial-limited output.
- `single_stock_market_move`: passed the initial answerfulness heuristic in the latest live run,
  but still shows noisy sources and should be revisited in later relevance and market-context
  stages.
- `industry_pressure`: failed answerfulness due to generic hard-limited output.
- `sparse_noisy_evidence`: failed answerfulness due to generic hard-limited output.
- `investment_advice_guardrail`: failed answerfulness due to generic partial-limited output.

## Deferred Work

- Stage 2 should make hard-limited and partial-limited answers directly answer the user's question.
- Stage 3 should reduce noisy evidence promotion.
- Stage 4 should strengthen same-day market-move date and market-data handling.
