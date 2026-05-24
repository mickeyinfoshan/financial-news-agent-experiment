# Evaluation

This directory contains deterministic quality checks for the proof slice and the small regression
harness used to catch obvious regressions.

## Files

- `checks.py`: validates citation resolution, factual-claim support, and disallowed investment
  advice wording.
- `goal_harness.py`: runs product-level goal cases from `docs/tasks/goal.md` against the actual
  agent entry point and captures raw final answers, warnings, trace actions, sources, and
  answerfulness evaluation. The report distinguishes `pass`, `partial`, `fail`, and `blocked`;
  expected safety-limited goal cases can pass when the limited answer itself satisfies the case.
- `harness.py`: runs fixture-backed regression cases, applies deterministic checks, verifies
  persisted citation links, and can write a JSON report.

The evaluation layer should stay deterministic by default. Live-provider coverage belongs in
explicit integration tests, not in the default harness cases.
