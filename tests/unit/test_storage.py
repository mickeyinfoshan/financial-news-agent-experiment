import sqlite3
from datetime import UTC, datetime

from financial_news_agent.models import AgentStatus
from financial_news_agent.storage import RunBundleMetadata, SQLiteRunRepository


def test_schema_creates_only_three_mvp_tables(tmp_path) -> None:
    repository = SQLiteRunRepository(tmp_path / "runs.db")

    repository.initialize_schema()

    assert repository.has_expected_table_set()
    assert repository.table_names() == ("answer_outputs", "evidence_items", "runs")


def test_load_missing_run_raises_key_error(tmp_path) -> None:
    repository = SQLiteRunRepository(tmp_path / "runs.db")
    repository.initialize_schema()

    try:
        repository.load_run_bundle("missing")
    except KeyError as error:
        assert "run not found" in str(error)
    else:
        raise AssertionError("Expected KeyError for missing run")


def test_save_requires_existing_run_for_evidence_via_foreign_key(tmp_path) -> None:
    repository = SQLiteRunRepository(tmp_path / "runs.db")
    repository.initialize_schema()

    with sqlite3.connect(tmp_path / "runs.db") as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            connection.execute(
                """
                INSERT INTO evidence_items (
                    evidence_id,
                    run_id,
                    source_type,
                    provider,
                    retrieved_at,
                    excerpt,
                    raw_payload_hash,
                    metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "ev_missing",
                    "missing_run",
                    "news",
                    "fixture",
                    datetime(2026, 5, 21, tzinfo=UTC).isoformat(),
                    "excerpt",
                    "x" * 64,
                    "{}",
                ),
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Expected foreign-key failure")


def test_metadata_accepts_empty_debug_artifact(tmp_path) -> None:
    metadata = RunBundleMetadata(
        as_of_datetime=datetime(2026, 5, 21, tzinfo=UTC),
        config={},
        evaluation={},
        artifact=None,
    )

    assert metadata.artifact is None
    assert metadata.config == {}
    assert metadata.evaluation == {}


def test_agent_status_values_match_schema_check_constraint() -> None:
    assert {status.value for status in AgentStatus} == {"completed", "limited", "failed"}
