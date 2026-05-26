# Financial News Agent

Fixture-first financial news answer agent with LLM-driven question planning, auditable evidence,
deterministic safety checks, and an LLM default answer path.

Question planning is LLM-driven by default and uses the existing OpenAI-compatible LLM
configuration. There is no planner mode switch. Tests inject fake LLM planner behavior directly
when they need deterministic offline planning.

The default completed-answer path is LLM generation. Template answer generation remains available
as an explicit offline fallback, regression-test path, and provider-degradation route.

## Question Planning

The pipeline starts with a minimal LLM-generated `QuestionPlan`:

```text
entity_name
tickers
search_query
days
minimum_evidence_count
needs_market_data
requires_investment_advice_guard
```

The application validates this plan before retrieval. Invalid planner JSON, provider failures, or
missing LLM credentials return a limited answer with planning-specific warnings such as
`planning_failed`, `planning_output_invalid`, `planning_provider_error`, or
`planning_missing_credentials`.

There is intentionally no `FINANCIAL_PLANNER` environment variable. Offline tests and regression
cases use injected fake planner clients instead of changing production planner mode.

## Answer Modes

LLM mode is the default and uses the official OpenAI SDK provider while keeping the same citation
and audit contract:

```text
FINANCIAL_ANSWER_GENERATOR=llm
FINANCIAL_LLM_PROVIDER=openai
FINANCIAL_LLM_MODEL=<model-name>
FINANCIAL_LLM_API_KEY=<secret>
FINANCIAL_LLM_BASE_URL=https://api.openai.com/v1
```

Template mode is explicit fallback/test behavior:

```text
FINANCIAL_ANSWER_GENERATOR=template
```

`FINANCIAL_LLM_BASE_URL` is passed to the OpenAI SDK as `base_url`, so compatible endpoints can be
configured without a separate provider adapter.

Tests can also inject `FakeLLMClient` directly. Fake mode is deterministic and does not need
credentials or network access.

## News Providers

News retrieval supports four modes:

```text
FINANCIAL_NEWS_PROVIDER=fixture
FINANCIAL_NEWS_PROVIDER=finnhub
FINANCIAL_NEWS_PROVIDER=marketaux
FINANCIAL_NEWS_PROVIDER=multi
```

- `fixture`: deterministic offline test path.
- `finnhub`: ticker/company-news path. It requires `FINNHUB_API_KEY`, supports one or more planned
  tickers, and applies temporal selection for month-style windows when the provider payload
  includes older usable stories.
- `marketaux`: keyword, ticker, and industry-shaped financial-news path. It requires
  `MARKETAUX_API_KEY`; Marketaux has a free plan, but the key is still required.
- `multi`: queries every configured provider that can satisfy the request shape. A no-ticker or
  industry request uses Marketaux capability when available; supported industry questions can also
  expand into a small representative-company ticker set when a ticker-only provider is the usable
  route. If one provider returns a quota/auth/missing-key warning, evidence from the other provider
  is still kept.

Search actions record `news_providers` and `query_usable_providers` in the agent trace. This makes
it visible when a follow-up query can actually affect provider results.
When industry expansion is used, search action metadata also records `industry_expansion`,
`industry_expansion_tickers`, and `industry_expansion_terms`; the final answer still uses the
planned industry label and cites the retrieved representative-company evidence.

## Answer Outcomes

The agent can now return three user-visible routes:

- `completed`: enough evidence exists, and the answer includes cited storyline and cautious
  future-impact analysis.
- `useful-partial`: some relevant evidence exists, but the evidence is too narrow for a completed
  answer; the response includes cited partial findings, the evidence window, and explicit gaps.
- `hard-limited`: no relevant evidence is available, or a safety/provider/planning constraint
  prevents a useful partial answer.

`search_more` records the evidence gap and follow-up query in `metadata["agent_trace"]`. Follow-up
queries are gap-aware rather than a generic repeat of the first query.

## Citation Contract

Generated markdown uses inline evidence markers:

```text
Nvidia described strong AI infrastructure demand. [ev_001_news]
Export-control uncertainty remained a cited risk. [ev_002_news][ev_003_news]
```

Rules:

- every factual sentence needs at least one `[evidence_id]` marker,
- every marker must match an `EvidenceItem.evidence_id` from the current run,
- `supported_claims[].evidence_ids` must exactly match the markers in `answer_markdown`,
- numeric footnotes, raw URLs, and provider source IDs are not accepted as citation markers.

## LLM Guardrails

The application, not the model, owns the final contract:

- JSON output is parsed into `LLMAnswerDraft`,
- missing fields, partial JSON, provider error JSON, hallucinated evidence IDs, and unsupported
  bracket markers return limited answers,
- unsafe investment-advice language returns a limited answer with `unsafe_investment_advice`,
- repeated provider failures route to the template fallback during a cooldown window,
- prompt/provider metadata is stored in run metadata and artifact JSON when persisted.

Latency has two controls. `FINANCIAL_LLM_TIMEOUT_SECONDS` is the hard SDK provider-call timeout.
`FINANCIAL_LLM_LATENCY_TARGET_SECONDS` is a soft monitoring target that adds a
`llm_latency_target_exceeded` warning when exceeded. Provider-call retries are delegated to the
OpenAI SDK via `FINANCIAL_LLM_MAX_RETRIES`; the app records provider failures and handles
degradation with `FINANCIAL_LLM_FAILURE_THRESHOLD` and `FINANCIAL_LLM_COOLDOWN_SECONDS`.

Prompt metadata uses:

- `prompt_version`: semantic prompt family, currently `llm_answer_v1`,
- `prompt_template_hash`: SHA-256 of static prompt instructions and output schema,
- `prompted_evidence_ids`: ordered evidence IDs shown to the model,
- `omitted_evidence_ids`: ordered retrieved evidence IDs omitted from the prompt.

Token usage is diagnostic metadata. Unknown provider usage is stored as null integer fields, not as
a string sentinel.

## Running The Web App

The API runs live providers only. Configure the live keys you want in `.env`; missing credentials
are returned through the agent's normal limited-answer warnings instead of falling back to fixtures.

Backend:

```text
set -a && source .env && uv --cache-dir .uv-cache run uvicorn financial_news_agent.api:app --reload --port 8000
```

Frontend:

```text
cd web
pnpm install
pnpm run dev
```

Vite proxies `/api` to `http://127.0.0.1:8000` during development. Set `VITE_API_BASE_URL` when
the UI should call a different API origin. Set `FINANCIAL_API_CORS_ORIGINS` as a comma-separated
list to allow additional browser origins.

## Running Checks

Offline suite:

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Live LLM smoke test is opt-in and skips when `FINANCIAL_LLM_API_KEY` is absent:

```text
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest tests/integration/live/test_live_llm_answer_generator.py
```

Safe live behavior smoke, with source titles only and no credential-bearing URLs:

```text
set -a && source .env && uv --cache-dir .uv-cache run python -c 'from financial_news_agent import AgentConfig, run_financial_news_answer; cfg=AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none"); res=run_financial_news_answer("What happened to Meta over the last month?", cfg); trace=res.metadata.get("agent_trace", {}); print("status:", res.status); print("route:", res.metadata.get("limited_route", "completed")); print("warnings:", [w.code for w in res.warnings]); print("actions:", [a.get("action_type") for a in trace.get("actions", [])]); print("providers:", sorted({item.provider for item in res.evidence})); print("query providers:", [a.get("metadata", {}).get("query_usable_providers") for a in trace.get("actions", []) if a.get("action_type") in {"search_news", "search_more"}]); print("answer:"); print(res.final_answer); print("sources:"); [print(f"- {item.provider}: {item.title}") for item in res.evidence[:8]]'
```

Live Marketaux adapter smoke is opt-in and skips when `MARKETAUX_API_KEY` is absent:

```text
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest tests/integration/live/test_live_marketaux_adapter.py
```

Live answer acceptance smoke is opt-in and skips without `FINANCIAL_LLM_API_KEY` and
`MARKETAUX_API_KEY`. Use `-s` to inspect route, providers, warnings, source titles, and answer
excerpts for Meta, Apple, and the baijiu industry question:

```text
set -a && source .env && uv --cache-dir .uv-cache run --extra dev pytest -s tests/integration/live/test_live_answer_acceptance.py
```

This smoke does not require every provider to return evidence. It fails only on invariant breaks:
live answers mentioning fixture evidence, unresolved citation markers, or evidence-present runs
falling back to a blank hard-limited answer.

## Regression Reports

The regression harness can compare planner, template, and fake LLM behavior without network
access. Reports include status, planner, answer generator, citation count, warning codes/count,
news provider, evidence providers, planning warning codes, latency, validation failure reason,
final route, gap reason, coverage caveat, follow-up query, partial finding count, cited evidence
count, usefulness action, and stop reason.

Default planner-aware offline cases use the explicit template fallback:

```text
uv --cache-dir .uv-cache run python -c 'from pathlib import Path; from financial_news_agent.evaluation.harness import run_regression_harness; root=Path("tests/fixtures"); run_regression_harness(fixture_root=root, report_path="artifacts/reports/template-regression.json", storage_dir="artifacts/regression-storage")'
```

Fake LLM cases:

```text
uv --cache-dir .uv-cache run python -c 'from pathlib import Path; from financial_news_agent.evaluation.harness import fake_llm_regression_cases, run_regression_harness; root=Path("tests/fixtures"); run_regression_harness(fixture_root=root, report_path="artifacts/reports/fake-llm-regression.json", storage_dir="artifacts/fake-llm-regression-storage", cases=fake_llm_regression_cases(root))'
```

## Goal Harness

The goal harness runs the product-level cases in `docs/tasks/goal.md` against the actual agent entry
point and records the raw final answer before evaluation. It is intended for the agent harness
auto-loop, not as a replacement for fixture regression tests.

Goal-case evaluation is hybrid: deterministic gates enforce citation, safety, and traceability
invariants, while an LLM semantic evaluator judges whether the captured answer is actually useful,
storyline-shaped, impact-aware, and grounded in the captured evidence. A cited excerpt dump should
not pass simply because its markers resolve.

```text
set -a && source .env && uv --cache-dir .uv-cache run python -m financial_news_agent.evaluation.goal_harness --report-path artifacts/reports/goal-harness.json
```

Use `--as-of 2026-05-24T00:00:00+00:00` when reproducing a date-sensitive loop run.

The JSON report includes case id, question, entry point, invocation, `evaluation_status`
(`pass`, `partial`, `fail`, or `blocked`), agent status, route, warnings, trace actions, providers,
source titles, citation count, evidence count, semantic evaluation scores/failure modes, final
answer, failed dimensions, and blocked reason. Expected safety-limited goal cases can pass when the
captured answer is answerful, traceable enough for the route, semantically acceptable for the case,
and avoids unsupported advice or guaranteed outcomes.

## Planning Records

- Completed LLM question-planning package:
  [`docs/completed/llm-question-planning/README.md`](docs/completed/llm-question-planning/README.md)
- Completed LLM package: [`docs/completed/llm-answer-generation/README.md`](docs/completed/llm-answer-generation/README.md)
