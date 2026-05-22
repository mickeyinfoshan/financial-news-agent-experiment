"""SQLite implementation of the minimal evidence store."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from financial_news_agent.models import AgentResult, AnswerClaim, Citation, EvidenceItem, RunWarning
from financial_news_agent.storage.repository import RunBundleMetadata
from financial_news_agent.storage.schema import EXPECTED_TABLES, SCHEMA_STATEMENTS


class SQLiteRunRepository:
    """Persist only the auditable final answer chain."""

    def __init__(self, db_path: Path | str, *, artifact_dir: Path | str | None = None) -> None:
        self.db_path = Path(db_path)
        self.artifact_dir = Path(artifact_dir) if artifact_dir is not None else None

    def initialize_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            for statement in SCHEMA_STATEMENTS:
                connection.execute(statement)

    def save_run_bundle(self, result: AgentResult, metadata: RunBundleMetadata) -> Path | None:
        self.initialize_schema()
        artifact_path = self._write_artifact(result, metadata)

        with self._connect() as connection:
            connection.execute("BEGIN")
            connection.execute("DELETE FROM runs WHERE run_id = ?", (result.run_id,))
            connection.execute(
                """
                INSERT INTO runs (
                    run_id,
                    question,
                    as_of_datetime,
                    status,
                    created_at,
                    completed_at,
                    config_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.run_id,
                    result.question,
                    _datetime_to_text(metadata.as_of_datetime),
                    result.status.value,
                    _datetime_to_text(result.created_at),
                    _datetime_to_text(result.completed_at),
                    _json_dumps(metadata.config),
                ),
            )
            connection.executemany(
                """
                INSERT INTO evidence_items (
                    evidence_id,
                    run_id,
                    source_type,
                    provider,
                    title,
                    url_or_uri,
                    published_at,
                    retrieved_at,
                    excerpt,
                    raw_payload_hash,
                    metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [_evidence_row(item) for item in result.evidence],
            )
            connection.execute(
                """
                INSERT INTO answer_outputs (
                    run_id,
                    final_answer,
                    claims_json,
                    citations_json,
                    evaluation_json,
                    warnings_json,
                    artifact_path
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.run_id,
                    result.final_answer,
                    _json_dumps([claim.model_dump(mode="json") for claim in result.claims]),
                    _json_dumps(
                        [citation.model_dump(mode="json") for citation in result.citations]
                    ),
                    _json_dumps(metadata.evaluation),
                    _json_dumps([warning.model_dump(mode="json") for warning in result.warnings]),
                    str(artifact_path) if artifact_path else None,
                ),
            )

        return artifact_path

    def load_run_bundle(self, run_id: str) -> AgentResult:
        with self._connect() as connection:
            run_row = connection.execute(
                "SELECT * FROM runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            if run_row is None:
                raise KeyError(f"run not found: {run_id}")

            evidence_rows = connection.execute(
                """
                SELECT *
                FROM evidence_items
                WHERE run_id = ?
                ORDER BY evidence_id ASC
                """,
                (run_id,),
            ).fetchall()
            answer_row = connection.execute(
                "SELECT * FROM answer_outputs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            if answer_row is None:
                raise KeyError(f"answer output not found for run: {run_id}")

        evidence = [_evidence_from_row(row) for row in evidence_rows]
        claims = [
            AnswerClaim.model_validate(raw_claim)
            for raw_claim in json.loads(answer_row["claims_json"])
        ]
        citations = [
            Citation.model_validate(raw_citation)
            for raw_citation in json.loads(answer_row["citations_json"])
        ]
        warnings = [
            RunWarning.model_validate(raw_warning)
            for raw_warning in json.loads(answer_row["warnings_json"])
        ]
        metadata = _metadata_from_artifact_path(answer_row["artifact_path"])

        return AgentResult(
            run_id=run_row["run_id"],
            question=run_row["question"],
            status=run_row["status"],
            final_answer=answer_row["final_answer"],
            evidence=evidence,
            claims=claims,
            citations=citations,
            warnings=warnings,
            metadata=metadata,
            created_at=_datetime_from_text(run_row["created_at"]),
            completed_at=_datetime_from_text(run_row["completed_at"]),
        )

    def table_names(self) -> tuple[str, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            ).fetchall()
        return tuple(row["name"] for row in rows)

    def has_expected_table_set(self) -> bool:
        return self.table_names() == EXPECTED_TABLES

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _write_artifact(
        self,
        result: AgentResult,
        metadata: RunBundleMetadata,
    ) -> Path | None:
        if metadata.artifact is None and not result.metadata:
            return None
        artifact_dir = self.artifact_dir or self.db_path.parent / "artifacts" / "runs"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = artifact_dir / f"{result.run_id}.json"
        payload = {
            "run_id": result.run_id,
            "question": result.question,
            "status": result.status.value,
            "as_of_datetime": _datetime_to_text(metadata.as_of_datetime),
            "config": metadata.config,
            "evaluation": metadata.evaluation,
            "run_metadata": result.metadata,
            "artifact": metadata.artifact,
        }
        artifact_path.write_text(_json_dumps(payload), encoding="utf-8")
        return artifact_path


def _evidence_row(item: EvidenceItem) -> tuple[Any, ...]:
    return (
        item.evidence_id,
        item.run_id,
        item.source_type.value,
        item.provider,
        item.title,
        item.url_or_uri,
        _datetime_to_text(item.published_at),
        _datetime_to_text(item.retrieved_at),
        item.excerpt,
        item.raw_payload_hash,
        _json_dumps(item.metadata),
    )


def _evidence_from_row(row: sqlite3.Row) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=row["evidence_id"],
        run_id=row["run_id"],
        source_type=row["source_type"],
        provider=row["provider"],
        title=row["title"],
        url_or_uri=row["url_or_uri"],
        published_at=_datetime_from_text(row["published_at"]),
        retrieved_at=_datetime_from_text(row["retrieved_at"]),
        excerpt=row["excerpt"],
        raw_payload_hash=row["raw_payload_hash"],
        metadata=json.loads(row["metadata_json"]),
    )


def _datetime_to_text(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


def _datetime_from_text(value: str | None) -> datetime | None:
    if value is None:
        return None
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _metadata_from_artifact_path(value: str | None) -> dict[str, Any]:
    if value is None:
        return {}
    artifact_path = Path(value)
    if not artifact_path.exists():
        return {}
    payload = json.loads(artifact_path.read_text(encoding="utf-8"))
    metadata = payload.get("run_metadata")
    if isinstance(metadata, dict):
        return metadata
    return {}


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
