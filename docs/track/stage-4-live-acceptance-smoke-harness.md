# Stage 4 Live Acceptance Smoke Harness

Status: completed

Plan: `../plans/live-answer-recovery-stages/stage-4-live-acceptance-smoke-harness-plan.md`

Completed on: 2026-05-24

## Implemented

- Added opt-in live answer acceptance smoke for Meta, Apple, and baijiu industry questions.
- The smoke uses `news_provider="multi"`, `answer_generator="llm"`, and
  `market_data_provider="none"`.
- The smoke prints inspectable snapshots with status, route, providers, warnings, evidence count,
  citation count, action sequence, query-usable providers, source titles, and answer excerpt.
- The smoke asserts invariant failures:
  - no live answer may mention fixture evidence,
  - citation markers must resolve,
  - evidence-present runs must not return a blank hard-limited answer.
- Updated the existing live LLM smoke to accept cited useful-partial answers, not only completed
  answers.
- Documented the live acceptance smoke command in README.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Live smoke runs when `.env` has provider and LLM credentials | Done |
| Meta and Apple do not return generic hard-limited answers when evidence exists | Done |
| Industry question returns cited findings or concrete provider/query gap | Done |
| Smoke output is inspectable without exposing credentials | Done |
| Full pytest, ruff, and whitespace checks pass | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/live/test_live_answer_acceptance.py
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest -s tests/integration/live/test_live_answer_acceptance.py
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest tests/integration/live/test_live_llm_answer_generator.py tests/integration/live/test_live_answer_acceptance.py
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- no-env live acceptance: 3 skipped.
- live acceptance with `.env`: 3 passed.
- live LLM plus live acceptance focused: 4 passed.
- full pytest with `.env`: 171 passed.
- full ruff: all checks passed.
- whitespace check: passed.

## Observed Live Behavior

- Meta: `limited`, `partial_findings`, Finnhub evidence, 5 citations; Marketaux returned empty.
- Apple: `limited`, `partial_findings`, Finnhub evidence, 5 citations; Marketaux returned empty.
- Baijiu: `limited`, `hard_limited`, no evidence; Marketaux returned empty and the final answer
  stated the concrete insufficient-evidence gap.

## Deferred

- Improve Marketaux query planning for Chinese industry questions.
- Improve provider coverage or source selection if Marketaux continues returning empty for
  industry cases.
- Promote completed answers only when evidence is broad enough for the requested time window.
