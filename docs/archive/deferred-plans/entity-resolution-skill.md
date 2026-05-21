# EntityResolutionSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [QueryPlanningSkill Design](query-planning-skill.md)
- [Core Technology Selection: Financial News Agent](../../plans/core-technology-selection.md)

Reviewed on: 2026-05-20

## 1. Purpose

`EntityResolutionSkill` turns candidate company names, tickers, industries, regulators, and geographies into traceable canonical entities.

It answers:

- Which public company, ticker, exchange, sector, or industry does the user likely mean?
- Which aliases and identifiers should retrieval use?
- Is the entity ambiguous enough to require a warning or clarification?
- Which peers or industry labels should downstream retrieval include when requested?

It should not retrieve news, retrieve market prices, generate the final answer, or make investment recommendations.

## 2. Skill vs Node Boundary

`EntityResolutionSkill` is a reusable skill. It does not know LangGraph state.

`entity_resolution_node` reads graph state, calls the skill, writes resolved entities and ambiguity warnings, and emits LangSmith trace metadata.

```text
entity_resolution_node
- reads: research_plan, conversation_context, user_preferences
- calls: EntityResolutionSkill.resolve(...)
- writes: resolved_entities, entity_resolution_warnings
- routes: usually to retrieval nodes

EntityResolutionSkill
- input: EntityResolutionRequest
- output: EntityResolutionResult
- dependencies: EntityRegistryAdapter, optional market symbol adapter, optional taxonomy adapter
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Resolve ticker symbols to company, exchange, country, and instrument type.
- Resolve company names and aliases to canonical entities.
- Resolve sector and industry phrases to normalized taxonomy labels.
- Preserve multiple candidates when ambiguity remains.
- Attach confidence, evidence, and resolution method.
- Generate retrieval aliases for news and API queries.
- Optionally expand peers when the research plan asks for industry or comparison context.

### Out of Scope

- Fetching financial news.
- Fetching time-series prices or fundamentals.
- Deciding whether an answer passes evaluation.
- Performing KMS access control.
- Treating an LLM guess as final authority without registry evidence.

## 4. Inputs

### `EntityResolutionRequest`

```text
EntityResolutionRequest
- plan_id: str
- entity_candidates: list[EntityCandidate]
- industry_candidates: list[IndustryCandidate]
- geography: list[str]
- as_of_date: date
- preferred_markets: list[str]
- include_peers: bool
- max_candidates_per_mention: int
- resolver_policy: ResolverPolicy
```

### Input Field Notes

- `entity_candidates`: comes from `QueryPlanningSkill`; candidates are hints, not final IDs.
- `as_of_date`: supports ticker history and company rename handling.
- `preferred_markets`: helps disambiguate dual listings and common names.
- `resolver_policy`: controls whether ambiguous entities can proceed with warnings.

## 5. Outputs

### `EntityResolutionResult`

```text
EntityResolutionResult
- resolved_entities: list[ResolvedEntity]
- unresolved_mentions: list[UnresolvedEntityMention]
- resolved_industries: list[ResolvedIndustry]
- peer_entities: list[ResolvedEntity]
- ambiguity_flags: list[EntityAmbiguityFlag]
- trace: EntityResolutionTrace
```

### `ResolvedEntity`

```text
ResolvedEntity
- entity_id: str
- raw_text: str
- canonical_name: str
- entity_type: company | ticker | etf | index | regulator | geography | person | product
- primary_ticker: str | null
- exchange: str | null
- country: str | null
- currency: str | null
- isin: str | null
- cik: str | null
- figi: str | null
- sector: str | null
- industry: str | null
- aliases: list[str]
- retrieval_terms: list[str]
- confidence: float
- resolution_method: exact_ticker | exact_name | alias_match | registry_search | llm_assisted | unresolved
- supporting_records: list[EntityResolutionEvidence]
```

## 6. Resolution Algorithm

Run a deterministic-first resolution pass:

1. Normalize mentions.
   - Preserve original casing and ticker hints.
   - Normalize punctuation, suffixes, and common company legal forms.
2. Exact ticker lookup.
   - Match ticker, exchange, and preferred market when available.
3. Exact and alias company lookup.
   - Match company name, historical names, and common aliases.
4. Industry and sector taxonomy lookup.
   - Map phrases to taxonomy labels used by retrieval and market data providers.
5. Ambiguity scoring.
   - Keep multiple candidates for common names, dual listings, or stale tickers.
6. Peer expansion when requested.
   - Add peers with lower priority and label them as context, not user targets.
7. Return resolved entities and warnings.

Use LLM assistance only to interpret messy user language or infer likely aliases. Do not allow the LLM to invent identifiers that are not verified by a registry or adapter.

## 7. Ambiguity Handling

Proceed with warnings when:

- A likely ticker match exists but exchange is not explicit.
- A common company name has one dominant public-company match.
- The entity can be safely searched as a company name before final market data retrieval.

Require clarification or mark `can_proceed = false` when:

- Multiple public companies have similar confidence and different business contexts.
- A pronoun or follow-up lacks conversation context.
- The user asks for market data but the instrument cannot be resolved.

```text
EntityAmbiguityFlag
- raw_text: str
- candidates: list[str]
- reason: str
- can_proceed: bool
- suggested_assumption: str | null
```

## 8. Validation Rules

Hard validation:

- `confidence` must be between 0 and 1.
- Every resolved public company with market-data requirements must include ticker and exchange when available.
- Every `entity_id` must be stable within the run.
- Peer entities must be marked separately from direct user targets.

Soft validation:

- Warn when a ticker is delisted or changed after `as_of_date`.
- Warn when only an LLM-assisted interpretation supports the match.
- Warn when preferred market conflicts with the strongest candidate.
- Warn when sector taxonomy differs across providers.

## 9. Traceability

`EntityResolutionSkill` should emit `EntityResolutionTrace`:

```text
EntityResolutionTrace
- skill_name
- skill_version
- request_hash
- result_hash
- registry_sources
- candidate_count
- resolved_count
- unresolved_count
- ambiguity_count
- validation_warnings
```

LangSmith trace should include:

- Node name: `entity_resolution_node`.
- Skill name: `EntityResolutionSkill`.
- Raw mentions and candidate counts.
- Resolution method distribution.
- Ambiguity flags.

## 10. Examples

### Example 1: Company Name

Input:

```text
raw_text: Nvidia
entity_type: company
ticker_hint: NVDA
```

Expected behavior:

- Resolve to Nvidia Corporation with `NVDA` and primary exchange metadata.
- Include aliases such as `Nvidia`, `Nvidia Corp`, and `NVDA`.
- Keep `needs_resolution` false in the returned entity.

### Example 2: Ambiguous Name

Input:

```text
raw_text: Apple
entity_type: company
```

Expected behavior:

- Prefer Apple Inc. when the question context is public equities.
- Include an ambiguity warning if geography or industry suggests another meaning.

## 11. Testing Plan

Unit tests:

- Exact ticker resolves deterministically.
- Company alias resolves to the same canonical entity.
- Ambiguous common name returns multiple candidates and a warning.
- Peer expansion labels peers separately from target entities.
- Unresolved follow-up without context returns `can_proceed = false`.

Benchmark metrics:

- Entity resolution accuracy.
- Ticker / exchange correctness.
- Ambiguity recall.
- False resolution rate.
- Peer expansion usefulness.

## 12. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/entity_resolution.py
src/financial_news_agent/adapters/entities/base.py
src/financial_news_agent/adapters/entities/mock.py
src/financial_news_agent/models/entities.py
tests/unit/skills/test_entity_resolution.py
```

Suggested public interface:

```text
class EntityResolutionSkill:
    async def resolve(self, request: EntityResolutionRequest) -> EntityResolutionResult:
        ...
```
