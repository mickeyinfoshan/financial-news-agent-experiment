# Stage 1 Track: Safe Investment Context Fallback

## Status

Completed.

## Changed

- Added a dedicated `safe_investment_context` limited route for investment-advice guardrails when
  useful evidence exists but the LLM limited answer is unavailable, invalid, or unsafe.
- Kept safe LLM limited answers as the preferred path.
- Replaced the old generic `partial_findings` fallback for investment-advice guardrails with a
  cited refusal plus news context, storyline, possible impact, next checks, and evidence limits.
- Classified `safe_investment_context` as a useful limited route in the regression harness.

## Verification

- `uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/integration/test_agentic_orchestrator.py`
- `uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/answering/template.py src/financial_news_agent/agent/orchestrator.py src/financial_news_agent/evaluation/harness.py tests/unit/test_template_answer_generator.py tests/integration/test_agentic_orchestrator.py`
- Focused live harness:
  - `/private/tmp/limited-synthesis-recovery-investment-v1.json`: route reached
    `safe_investment_context`, semantic verdict remained partial because synthesis was still too
    generic.
  - `/private/tmp/limited-synthesis-recovery-investment-v2.json`: route `llm_limited`, semantic
    verdict pass; answerfulness 4, citation grounding 5, evidence usefulness 4, storyline 4,
    impact 4.

## Notes

The deterministic fallback is intentionally conservative. It is not meant to beat the LLM path; it
prevents the agent from falling back to thin headline-style partial findings when the safe limited
LLM path fails.
