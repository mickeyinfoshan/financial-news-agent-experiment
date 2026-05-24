# Stage 4: Completion Routing And Live Acceptance Plan

Status: draft

Iteration: `agentic-retrieval-repair`

## Goal

Make final status honest. The agent must not emit `completed` when evidence or answer quality only
supports a partial or limited response.

This stage closes the loop: after search repair and answer generation, the decision result must
control whether the run stops completed, repairs, searches more, or downgrades.

## Implement

- Route `STOP_COMPLETED` through the research decision contract instead of treating deterministic
  checks and citation presence as enough.
- If the decision says evidence is weak, narrow, or partial:
  - search more if budget remains,
  - otherwise return partial or limited with explicit evidence limits.
- If the answer draft is readable but coverage is weak, preserve useful synthesis while marking the
  result partial or limited.
- Add or update goal-harness expectations so semantic verdict `partial` or failure mode
  `weak_evidence_promoted` cannot be recorded as a successful completed product behavior.
- Run live smoke cases with real providers and LLM:
  - `What happened to Apple over the last month?`
  - `What happened to Meta over the last month?`
  - a baijiu sector recent-news question.
- Record action sequence, source counts, final status, semantic verdict, and answer excerpt in the
  stage track.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/agent/evaluation.py`
- `src/financial_news_agent/evaluation/goal_harness.py`
- `tests/unit/test_goal_harness.py`
- `tests/integration/test_agentic_orchestrator.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`
- `docs/track/stage-4-completion-routing-and-live-acceptance.md`

## Do not implement

- Do not claim a pass from a manually written answer.
- Do not hide weak output behind a polished report.
- Do not require perfect claim-level entailment.
- Do not add a new provider to make this stage pass.

## Exit criteria

- Meta-like weak evidence cannot finish as `completed` unless the retrieval repair stage improves
  coverage enough for the decision policy to allow completion.
- Baijiu-like no-evidence cases show meaningful expansion attempts before limited.
- Apple-like company answers keep a readable storyline and impact section.
- Goal harness status reflects semantic partial/fail verdicts as non-pass.
- Full verification passes:
  - `uv --cache-dir .uv-cache run --extra dev pytest`
  - `uv --cache-dir .uv-cache run --extra dev ruff check .`
- Live smoke results are recorded in the stage track.
