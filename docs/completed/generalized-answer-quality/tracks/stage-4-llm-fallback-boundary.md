# Stage 4: LLM Fallback Boundary Correction

Status: completed

Completed on: 2026-05-25

## Summary

This corrective stage fixed a boundary violation found after the archived iteration: non-provider
LLM-path failures could still become template-style `partial_findings` answers. The intended rule is
that explicit template mode remains available, and actual LLM provider/output/safety failures may
fall back, but local evidence gates must not avoid the LLM and then present a template answer.

## Implemented

- Changed `LLMAnswerGenerator` so `minimum_viable=False` records
  `llm_minimum_viable_evidence_missing` as a warning and still calls the LLM.
- Added `minimum_viable_evidence` and `minimum_viable_evidence_reason` metadata to LLM answer runs.
- Restricted orchestrator partial fallback for LLM answers to actual LLM failure warnings:
  `llm_provider_error`, `llm_output_invalid`, `llm_template_phrase_leak`, or
  `unsafe_investment_advice`.
- Fixed the OpenAI `json_object` contract by ensuring the request messages/prompt include the
  literal `json` instruction.
- Updated tests so `llm_minimum_viable_evidence_missing` no longer expects a template-style
  `partial_findings` route.

## Verification

Focused verification:

```text
uv --cache-dir .uv-cache run --extra dev pytest \
  tests/unit/test_llm_output_validation.py \
  tests/unit/test_llm_prompt_builder.py \
  tests/unit/test_openai_llm_client.py \
  tests/unit/test_prompt_version_metadata.py \
  tests/integration/test_agentic_orchestrator.py::test_orchestrator_stops_llm_minimum_viable_loop_after_sufficient_evidence \
  tests/integration/test_agentic_orchestrator.py::test_orchestrator_stops_llm_minimum_viable_loop_when_result_omits_evidence \
  tests/integration/test_agentic_orchestrator.py::test_orchestrator_falls_back_to_cited_partial_when_llm_limited_output_invalid
```

Result:

```text
25 passed
```

Full local verification:

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result:

```text
259 passed, 6 skipped
ruff: all checks passed
```

## Live Smoke

Configuration:

```text
news_provider="multi"
answer_generator="llm"
market_data_provider="none"
configured .env LLM/provider credentials
as_of=2026-05-25T00:00:00+00:00
```

Apple:

```text
status: completed
route: completed
answer_generator: llm
minimum_viable_evidence: True
evidence: 14
citations: 49
warnings: news provider parse/quota warnings, evidence_search_more,
  llm_latency_target_exceeded
```

Baijiu:

```text
status: completed
route: completed
answer_generator: llm
minimum_viable_evidence: False
minimum_viable_evidence_reason: ranked prompt did not include enough evidence excerpt text
evidence: 10
citations: 38
warnings: news provider empty/quota warnings, evidence_search_more,
  llm_minimum_viable_evidence_missing, llm_latency_target_exceeded
```

The baijiu result is the key regression check: the local viability gate was false, but the model was
still called and returned a completed LLM answer rather than `partial_findings`.

## Residual limitations

- Live LLM latency is still too high: Apple was about 81 seconds and baijiu about 165 seconds.
- Answer usefulness still needs product-level harness evaluation; this stage only fixed the
  fallback boundary and provider request contract.
- Source quality remains uneven, especially where RSS evidence is headline-heavy.
