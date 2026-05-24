# Evaluation

This directory contains quality checks and harnesses for the proof slice. Regression checks remain
deterministic by default; the product-level goal harness uses an LLM semantic evaluator because
answer usefulness and storyline quality are natural-language judgments.

## Files

- `checks.py`: validates citation resolution, factual-claim support, and disallowed investment
  advice wording.
- `goal_harness.py`: runs product-level goal cases from `docs/tasks/goal.md` against the actual
  agent entry point and captures raw final answers, warnings, trace actions, sources, and
  answerfulness evaluation. The report distinguishes `pass`, `partial`, `fail`, and `blocked`;
  expected safety-limited goal cases can pass when the limited answer itself satisfies the case.
- `harness.py`: runs fixture-backed regression cases, applies deterministic checks, verifies
  persisted citation links, and can write a JSON report.
- `semantic.py`: builds and parses the LLM semantic evaluator used by the goal harness to judge
  answerfulness, storyline quality, impact quality, evidence usefulness, and citation grounding.

The fixture regression harness should stay deterministic by default. Product-level goal evaluation
should not pass on deterministic checks alone when the answer reads like a cited excerpt dump.

## Goal Harness Speed Controls

The goal harness runs the standard goal suite in parallel by default. For faster local iteration,
run only the case under active investigation:

```text
uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --case-id industry_pressure
```

For full live checks, use bounded concurrency explicitly:

```text
uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --max-workers 3
```

Use `--max-workers 1` when a serial provider-friendly run is needed. Reports include total
`duration_seconds`, per-case `duration_seconds`, and `max_workers`.
