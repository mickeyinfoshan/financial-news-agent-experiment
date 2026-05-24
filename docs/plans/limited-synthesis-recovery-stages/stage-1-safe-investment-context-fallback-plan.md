# Stage 1: Safe Investment Context Fallback Plan

Status: planned

Iteration: `limited-synthesis-recovery`

## Goal

When an investment-advice request has useful evidence but the LLM limited answer fails the safety
checker, return safe cited investment context instead of thin `partial_findings`.

## Implement

- Add a safe investment-context fallback builder for advice-guard limited answers.
- Use it only when:
  - stop reason is `investment_advice_guard`,
  - useful evidence exists,
  - LLM limited output is unavailable or unsafe.
- The fallback answer should include:
  - a direct refusal of buy/sell/hold/short or sizing advice,
  - an evidence-backed news setup,
  - cited supportive and cautionary context where available,
  - what to watch,
  - evidence limits.
- Keep citations and claims structured.
- Add deterministic tests using fake unsafe LLM output.

## Suggested Files

- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `tests/integration/test_agentic_orchestrator.py`
- `tests/unit/test_template_answer_generator.py`

## Do Not Implement

- Do not loosen safety regexes.
- Do not pass through unsafe LLM text.
- Do not add sources or change retrieval.
- Do not change the goal semantic evaluator.

## Exit Criteria

- Unsafe LLM limited output for an advice request returns safe cited context instead of generic
  `partial_findings`.
- The answer contains no direct advice.
- Focused tests pass.
- Ruff passes for touched files.
