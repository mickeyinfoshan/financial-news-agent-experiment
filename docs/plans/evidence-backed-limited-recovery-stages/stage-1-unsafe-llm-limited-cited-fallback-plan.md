# Stage 1: Unsafe LLM Limited Cited Fallback Plan

Status: draft

Iteration: `evidence-backed-limited-recovery`

## Goal

When LLM limited generation fails safety checks but evidence exists, return cited partial findings
instead of a generic hard-limited refusal.

## Implement

- Treat citationless LLM limited results with `unsafe_investment_advice` as needing partial fallback
  when usable evidence exists.
- Preserve safety warnings in metadata/trace.
- Keep no-evidence unsafe prompts as hard limited.
- Add integration coverage for evidence-present investment-advice fallback.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `tests/integration/test_agentic_orchestrator.py`
- `docs/track/stage-1-unsafe-llm-limited-cited-fallback.md`

## Do not implement

- Do not remove or weaken safety checks.
- Do not add retry.
- Do not alter no-evidence unsafe behavior.

## Exit criteria

- Evidence-present unsafe LLM limited output returns `partial_findings`.
- Final answer has citations and no buy/sell/hold recommendation.
- No-evidence unsafe output remains citationless limited.
- Focused tests pass.
- Ruff passes.
