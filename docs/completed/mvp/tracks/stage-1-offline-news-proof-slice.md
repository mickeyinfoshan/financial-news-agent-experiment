# Stage 1 Track: Offline News Proof Slice

Status: implemented

Updated on: 2026-05-21

## Scope

This track implements the fixture-backed proof slice from
`docs/completed/mvp/staged-execution-plan.md`: one question can retrieve fixture news, normalize it
into evidence, generate a cited answer or limited answer, and pass deterministic quality checks.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Lightweight question planning for the Nvidia smoke case | Done | `src/financial_news_agent/pipeline.py` |
| Evidence normalization from `SourceItem` to `EvidenceItem` | Done | `src/financial_news_agent/evidence.py` |
| Timeline/storyline construction from evidence | Done | `src/financial_news_agent/answering.py` |
| Answer generation that emits `AgentResult` | Done | `src/financial_news_agent/answering.py`, `src/financial_news_agent/pipeline.py` |
| Claim/citation map | Done | `src/financial_news_agent/answering.py` |
| Deterministic citation validation | Done | `src/financial_news_agent/evaluation/checks.py` |
| Deterministic financial-safety check | Done | `src/financial_news_agent/evaluation/checks.py` |
| Limited-answer path for insufficient evidence | Done | `src/financial_news_agent/pipeline.py` |
| Limited-answer path for investment-advice requests | Done | `src/financial_news_agent/pipeline.py` |
| Integration tests for the proof slice | Done | `tests/integration/test_news_proof_slice.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Nvidia smoke question returns a final or limited answer | Verified | `test_nvidia_smoke_question_returns_cited_answer` passed. |
| Every factual claim has at least one evidence ID | Verified | Integration assertions and deterministic checks passed. |
| Every citation resolves to an evidence item | Verified | Integration assertions and deterministic checks passed. |
| Insufficient fixture evidence returns a limited answer | Verified | `test_insufficient_fixture_evidence_returns_limited_answer` passed. |
| Unsafe investment-advice wording is rejected or downgraded | Verified | `test_investment_advice_request_is_downgraded_to_limited_answer` passed. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev python -c 'from financial_news_agent import run_financial_news_answer; print(run_financial_news_answer.__name__)'
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- import check printed `run_financial_news_answer`,
- pytest: 8 passed,
- ruff: all checks passed.

## Deferred

Stage 1 intentionally does not add persistence, repair loops, LLM critique, independent skill
classes, entity-resolution services, or market context.
