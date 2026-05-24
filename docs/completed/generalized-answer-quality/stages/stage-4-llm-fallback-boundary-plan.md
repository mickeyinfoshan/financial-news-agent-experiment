# Stage 4: LLM Fallback Boundary Correction Plan

Status: completed corrective stage

Created on: 2026-05-25

## Goal

Restore the intended live-answer boundary: when `answer_generator="llm"`, template-style answers
may be used only after an actual LLM provider/output/safety failure, not because local evidence
gates or answer evaluation declined to call the model.

This stage was created as a corrective follow-up after live smoke showed that earlier behavior could
still route non-provider failures into `partial_findings`.

## Implement

- Keep `llm_minimum_viable_evidence_missing` as a warning and metadata signal, but do not let it
  stop the LLM call before generation.
- Restrict template-style partial fallback in the orchestrator to actual LLM failure warnings.
- Preserve explicit `answer_generator="template"` behavior for offline tests and explicit fallback
  mode.
- Fix the OpenAI `json_object` request contract so live OpenAI calls do not fail because the input
  messages omit the literal `json` instruction required by the provider.
- Add focused regression coverage for weak local evidence gates still calling the model.

## Suggested files

- `src/financial_news_agent/answering/llm.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/answering/prompts.py`
- `src/financial_news_agent/llm/openai.py`
- `tests/unit/test_llm_output_validation.py`
- `tests/unit/test_llm_prompt_builder.py`
- `tests/unit/test_openai_llm_client.py`
- `tests/unit/test_prompt_version_metadata.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do not implement

- Do not remove explicit template mode.
- Do not remove template fallback for actual LLM provider/output/safety failures.
- Do not add provider fallback, model fallback, new news sources, retry policy changes, or
  claim-level semantic verification.
- Do not tune answer wording beyond what is required to make the live LLM call valid.

## Exit criteria

- Weak local evidence viability no longer prevents an LLM request.
- `llm_minimum_viable_evidence_missing` does not by itself route to `partial_findings`.
- Actual LLM failures can still route to template-style fallback where allowed.
- Live Apple and Chinese baijiu smoke cases use `answer_generator=llm` rather than template when the
  provider succeeds.
- Focused tests, full pytest, and ruff pass.
