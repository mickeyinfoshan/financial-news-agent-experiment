# Stage 1: Unsafe LLM Limited Cited Fallback

Status: completed

Completed on: 2026-05-24

Iteration: `evidence-backed-limited-recovery`

## Implemented

- Treated evidence-present LLM limited results with `unsafe_investment_advice` as needing cited
  partial fallback.
- Preserved the safety warning in the final result.
- Kept no-evidence unsafe behavior unchanged because fallback still requires evidence.
- Added integration coverage for investment-advice guardrail with an unsafe LLM limited draft.

## Exit Criteria

- Evidence-present unsafe LLM limited output returns `partial_findings`: met.
- Final answer has citations and no buy/sell/hold recommendation: met.
- No-evidence unsafe output remains citationless limited: preserved by evidence requirement.
- Focused tests pass: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_agentic_orchestrator.py tests/unit/test_llm_citation_safety_checks.py
```

Result: 33 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent/orchestrator.py tests/integration/test_agentic_orchestrator.py tests/unit/test_llm_citation_safety_checks.py
```

Result: all checks passed.

## Deferred Work

- Stage 2 will improve partial-finding synthesis quality for industry-style cases.
