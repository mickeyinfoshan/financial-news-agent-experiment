# Stage 2 Plan: LLM-First Limited Answers

## Goal

Ensure the goal-harness target produces evidence-present limited and guardrail answers through the
LLM path when the LLM is available. Template builders should only appear when the LLM provider is
unavailable, degraded, or otherwise cannot produce a validated answer.

## Implement

- Route evidence-present `RETURN_LIMITED` cases through the configured answer generator when
  `answer_generator="llm"`.
- Add limited-answer prompt metadata so the LLM knows to produce a useful limited answer rather than
  a complete answer.
- Mark successful LLM limited answers as `AgentStatus.LIMITED` with `limited_route="llm_limited"`.
- Preserve template fallback only for true provider degradation or unusable LLM output.
- Add tests proving investment guardrail limited answers can come from a fake LLM and do not use
  template-shaped output.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/answering/llm.py`
- `src/financial_news_agent/answering/prompts.py`
- `src/financial_news_agent/llm/fake.py`
- `tests/integration/test_agentic_orchestrator.py`
- `tests/unit/test_llm_answer_generator_fake.py`

## Do not implement

- Do not remove template fallback entirely; keep it for actual LLM provider unavailability.
- Do not weaken deterministic validation of LLM citations or safety.
- Do not mark limited answers completed just because an LLM produced them.

## Exit criteria

- Focused tests prove the LLM-first limited route.
- Full local tests pass.
- Goal harness is rerun after archive.
