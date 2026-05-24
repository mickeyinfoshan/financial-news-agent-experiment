# Stage 4: Completion Routing And Live Acceptance

Status: completed

Completed on: 2026-05-24

Iteration: `agentic-retrieval-repair`

## Implemented

- Routed answer-stage transitions through the `ResearchDecision` contract while preserving the
  investment-advice guardrail priority.
- Added a completion-scope quality check for completed answers that explicitly admit the evidence
  does not support the question premise.
- Added runtime coverage routing for LLM completed answers on long-window questions:
  - fewer than five news evidence items triggers `search_more` while budget remains,
  - after the bounded search-more budget is exhausted, the answer is returned as limited instead of
    completed.
- Added `weak_evidence_completion_blocked` warnings when a completed LLM answer is blocked by weak
  coverage.
- Allowed provider-blocked no-evidence cases with plan-supplied expansion terms to execute bounded
  search-more attempts before returning limited.
- Added tests proving:
  - unsupported-premise completed drafts cannot stop completed,
  - long-window LLM answers with four news items cannot stop completed,
  - semantic `weak_evidence_promoted` partial verdicts are non-pass in the goal harness.

## Exit Criteria

- Meta-like weak evidence cannot finish as `completed` unless coverage improves: met.
- Baijiu-like no-evidence cases show meaningful expansion attempts before limited: met.
- Apple-like company answers keep a readable storyline and impact section: met in live smoke.
- Goal harness status reflects semantic partial/fail verdicts as non-pass: met.
- Full verification passes: met.
- Live smoke results are recorded: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 221 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Live Smoke

Command shape:

```text
set -a && source .env && uv --cache-dir .uv-cache run python <live smoke script>
```

Result file:

```text
/private/tmp/agentic-retrieval-repair-stage4-smoke.json
```

### Apple

- Question: `What happened to Apple over the last month?`
- Status: `completed`
- Route: `completed`
- Stop reason: `completed`
- Actions: `create_plan -> search_news -> fetch_market_data -> evaluate_evidence -> generate_answer -> evaluate_answer -> repair_answer -> evaluate_answer -> stop_completed`
- Providers: `finnhub`
- Evidence count: 8
- Citation count: 32
- Semantic verdict: `pass`
- Semantic rationale: coherent recent storyline around earnings momentum, guidance, software
  changes, AI/wearables competition, and cybersecurity exposure; evidence is excerpt-level but
  limitations are acknowledged.

### Meta

- Question: `What happened to Meta over the last month?`
- Status: `limited`
- Route: `llm_limited`
- Stop reason: `evaluation_limited`
- Actions: `create_plan -> search_news -> evaluate_evidence -> generate_answer -> evaluate_answer -> repair_answer -> generate_answer -> evaluate_answer -> return_limited`
- Providers: `finnhub`
- Evidence count: 4
- Citation count: 10
- Semantic verdict: `partial`
- Previous failure fixed: this case no longer returns `completed` from a weak four-item evidence
  set.

### Baijiu

- Question: `最近一个月白酒板块发生了什么？`
- Status: `limited`
- Route: `llm_limited`
- Stop reason: `insufficient_evidence`
- Actions: `create_plan -> search_news -> evaluate_evidence -> search_more -> evaluate_evidence -> search_more -> evaluate_evidence -> return_limited`
- Providers: none
- Evidence count: 0
- Citation count: 0
- Semantic verdict: `partial`
- Previous failure fixed: the case now shows two bounded search-more attempts before returning
  limited instead of stopping after the first failed retrieval.

## Deferred Work

- Meta is now honest about weak evidence, but still lacks enough source breadth to pass as a
  complete answer.
- Baijiu still has no retrieved live evidence because provider auth/quota failures prevent usable
  source coverage.
- Future work should improve source availability or add provider fallback, but this stage did not
  add a new provider.
