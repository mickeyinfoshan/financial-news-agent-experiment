# Data Contracts and Evidence Store: Lean MVP

Status: draft

Reviewed on: 2026-05-21

## 1. Purpose

Persist only what is needed to audit the final answer.

The evidence store is not a complete trace database. Debug traces can be kept as JSON artifacts until there is a concrete reporting or querying need.

## 2. MVP Contracts

### `RunRecord`

```text
run_id: str
question: str
as_of_datetime: datetime
status: completed | limited | failed
created_at: datetime
completed_at: datetime | null
config_json: dict
```

### `EvidenceItem`

```text
evidence_id: str
run_id: str
source_type: news | market_data | kms
provider: str
title: str | null
url_or_uri: str | null
published_at: datetime | null
retrieved_at: datetime
excerpt: str
raw_payload_hash: str
metadata_json: dict
```

### `AnswerOutput`

```text
run_id: str
final_answer: str
claims_json: list[AnswerClaim]
citations_json: list[Citation]
evaluation_json: dict
warnings_json: list[RunWarning]
artifact_path: str | null
```

### `AnswerClaim`

```text
claim_id: str
claim_text: str
claim_type: fact | inference | forecast | caveat
evidence_ids: list[str]
confidence: float
```

### `Citation`

```text
citation_id: str
claim_id: str
evidence_id: str
support_level: direct | indirect | background | weak
```

## 3. MVP Tables

Use three tables:

```text
runs
evidence_items
answer_outputs
```

Store list-like or evolving structures as JSON inside `answer_outputs`.

Do not create separate tables yet for:

- source queries,
- provider calls,
- normalized claims,
- timeline events,
- impact assessments,
- draft answers,
- evidence audits,
- evaluation results,
- warnings.

Those can be added later when the product needs to query them independently.

## 4. Run Artifact

For debugging, write one optional run artifact:

```text
artifacts/runs/<run_id>.json
```

This may include:

- planning notes,
- source query text,
- raw provider metadata hashes,
- timeline draft,
- answer draft,
- audit details,
- prompt/model metadata.

The artifact is for debugging and reproduction. The database keeps only the auditable final chain.

## 5. Validation Rules

Hard validation:

- every `AnswerClaim.evidence_ids` entry must exist in `evidence_items`,
- every `Citation.evidence_id` must exist,
- every factual claim must have at least one evidence ID,
- every evidence item must include provider, retrieved time, excerpt, and raw payload hash.

Soft validation:

- warn when all evidence comes from one provider,
- warn when evidence lacks publication dates,
- warn when market data is requested but unavailable,
- warn when source metadata is incomplete.

## 6. Expansion Triggers

Split JSON into dedicated tables only when one of these is true:

- benchmark reports need to query the field across many runs,
- UI needs to browse that object independently,
- retention or access policy differs from the parent run,
- performance suffers from JSON scanning,
- the schema has stabilized across several iterations.
