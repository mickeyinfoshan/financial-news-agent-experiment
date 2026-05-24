# Stage 2: Bounded Search-More Queue Plan

Status: draft

Iteration: `agentic-retrieval-repair`

## Goal

Make `SEARCH_MORE` behave like bounded retrieval repair instead of a single mechanical retry.

When evidence is missing, thin, narrow, or mismatched, the agent should try a short queue of distinct
queries before answering or returning limited.

## Implement

- Replace the single `suggested_queries[0]` behavior with a bounded queue of follow-up searches.
- Track attempted queries in `ResearchState` or trace metadata so repeats are skipped.
- Merge and dedupe evidence after each attempt.
- Re-evaluate evidence after each attempt.
- Stop the search queue when:
  - evidence becomes sufficient,
  - the decision policy says partial answer is the best available outcome,
  - the search budget is exhausted,
  - provider failures make more searches non-useful.
- Record every follow-up query and result count in the trace.
- Preserve deterministic fixture tests by allowing static query lists.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/agent/models.py`
- `src/financial_news_agent/agent/sufficiency.py`
- `tests/unit/test_evidence_sufficiency.py`
- `tests/integration/test_agentic_evidence_sufficiency.py`
- `tests/integration/test_agent_action_trace.py`

## Do not implement

- Do not add provider-specific sleeps, retries, or backoff.
- Do not create an unbounded ReAct loop.
- Do not let query expansion bypass relevance filtering.
- Do not change the answer generator contract.

## Exit criteria

- Low-evidence and narrow-window tests show more than one available follow-up query when the policy
  provides it.
- The orchestrator executes bounded, deduped search-more attempts and records them in trace.
- If the queue is exhausted with some evidence, final status is partial or limited rather than
  completed.
- If the queue is exhausted with no evidence, final status is limited with an honest no-evidence
  answer.
- Focused tests pass:
  - `uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_agent_action_trace.py`
- `uv --cache-dir .uv-cache run --extra dev ruff check .` passes.
