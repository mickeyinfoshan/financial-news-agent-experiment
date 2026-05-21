# Core Technology Selection: Lean MVP

Status: draft

Reviewed on: 2026-05-21

## 1. Selection Principle

Prefer the smallest technology set that proves:

- source retrieval works,
- evidence can be audited,
- final claims cite evidence,
- the answer can fail safely.

Do not add orchestration, observability, storage, or adapter abstractions before the implementation has a concrete need for them.

## 2. MVP Stack

| Area | MVP Choice | Defer Until |
|---|---|---|
| Runtime | Python 3.12 | Keep |
| Contracts | Pydantic | Keep |
| Orchestration | Plain async/sync pipeline | Add LangGraph when branching and repair loops become hard to reason about |
| Storage | SQLite via narrow repository, JSON fields allowed | Add richer schema only after real query needs |
| Source access | One `NewsAdapter` | Add adapter registry after a second real provider |
| Market data | Optional lightweight client | Add after news-only answer path works |
| KMS | `NullKMSAdapter` only | Add real KMS after API and permissions are defined |
| Observability | Local logs/run artifact JSON | Add LangSmith after useful runs exist to compare |
| Evaluation | Deterministic checks + small fixtures | Add LLM judges and LangSmith datasets later |

## 3. Initial Dependencies

Core:

```text
pydantic
pydantic-settings
httpx
tenacity
pytest
ruff
```

Optional later:

```text
langgraph
langsmith
sqlalchemy
pytest-asyncio
respx
```

Use `sqlite3` or a very narrow repository first. SQLAlchemy is useful once the schema stops moving.

## 4. Orchestration Decision

Do not make LangGraph an MVP requirement.

Start with:

```text
run_financial_news_answer(question, config) -> AgentResult
```

Introduce LangGraph only when at least one of these becomes true:

- multiple repair paths are active,
- source retrieval branches need explicit state routing,
- debugging linear control flow is harder than graph inspection,
- repeated benchmark runs show orchestration regressions.

## 5. Adapter Decision

Keep the boundary, reduce the count.

Required:

```text
class NewsAdapter:
    async def search(request: NewsSearchRequest) -> list[SourceItem]
```

Optional:

```text
class MarketDataClient:
    async def snapshot(request: MarketDataRequest) -> MarketDataSnapshot
```

Deferred:

- filing adapters,
- transcript adapters,
- macro adapters,
- analyst research adapters,
- KMS permissions,
- provider registry and plugin loading.

## 6. Observability Decision

A run artifact JSON is enough for MVP debugging:

```text
artifacts/runs/<run_id>.json
```

It may include planning notes, provider responses, timeline drafts, evaluation details, and prompt metadata. These are debug artifacts, not normalized product tables.

LangSmith is useful later for graph/model comparison, but it should not be a prerequisite for the first working answer.
