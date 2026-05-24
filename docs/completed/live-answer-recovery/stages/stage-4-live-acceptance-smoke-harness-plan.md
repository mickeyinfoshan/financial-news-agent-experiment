# Stage 4 Live Acceptance Smoke Harness Plan

Status: draft

## Goal

Verify the default live path with real providers and the configured LLM, and make the output easy to
inspect.

This stage prevents another iteration from ending with green fixture tests while the actual answer
still reads like a broken fallback.

## Implement

- Add or extend an opt-in live smoke harness for the acceptance questions:
  - `What happened to Meta over the last month?`
  - `What happened to Apple over the last month?`
  - `最近一个月白酒板块发生了什么？`
- Run the smoke with:
  - `news_provider="multi"`,
  - `answer_generator="llm"`,
  - `market_data_provider="none"`.
- Record status, final route, providers, warnings, evidence count, citation count, action sequence,
  query-usable providers, source titles, and answer excerpt.
- Add deterministic assertions for invariant failures:
  - no live answer may mention "fixture evidence",
  - citation markers must resolve,
  - evidence-present runs must not return blank hard-limited answers.
- Update README with the live smoke command and what failure means.

## Suggested Files

- `tests/integration/live/test_live_answer_acceptance.py`
- `src/financial_news_agent/evaluation/harness.py`
- `README.md`
- `docs/track/stage-4-live-acceptance-smoke-harness.md`

## Do Not Implement

- Do not make live tests mandatory when credentials are absent.
- Do not print API keys or credential-bearing URLs.
- Do not assert that Marketaux must return evidence for every question.
- Do not disguise weak answers by checking only metadata.

## Exit Criteria

- The live smoke runs when `.env` has provider and LLM credentials.
- Meta and Apple do not return generic hard-limited answers when evidence exists.
- The industry question either returns cited findings or a concrete provider/query gap.
- Smoke output makes answer quality inspectable without exposing credentials.
- Full pytest, ruff, and whitespace checks pass.
