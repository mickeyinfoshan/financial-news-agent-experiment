# Stage 4: Self-Evaluation To Repair Action Plan

Status: draft

## Goal

Convert self-evaluation into concrete next actions rather than passive scores or warnings.

## Implement

- Add an evaluation result with:
  - action: `pass`, `fix`, `redo`, `search_more`, or `limited`,
  - reason,
  - optional suggested queries,
  - optional repair instructions.
- Run evaluation after answer generation.
- Let the orchestrator execute one repair or search-more cycle when evaluation requests it.
- Keep the repair budget small: one repair attempt by default.
- Preserve deterministic checks as hard gates.

## Suggested files

- `src/financial_news_agent/agent/evaluation.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/evaluation/checks.py`
- `tests/unit/test_agent_evaluation_policy.py`
- `tests/integration/test_agent_repair_actions.py`

## Do not implement

- Do not implement claim-level verification in this stage.
- Do not add unbounded retry.
- Do not let the evaluator decide final status without code enforcing the action.
- Do not rely on overall numeric score as the only decision signal.

## Exit criteria

- Low-quality answers can trigger fix, redo, search-more, or limited.
- The action selected by evaluation is visible in metadata.
- The orchestrator actually executes the selected action within the repair budget.
- Tests cover pass, fix, search-more, and limited evaluation paths.
