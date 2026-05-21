"""SQLite schema for the minimal evidence store."""

SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS runs (
        run_id TEXT PRIMARY KEY,
        question TEXT NOT NULL,
        as_of_datetime TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('completed', 'limited', 'failed')),
        created_at TEXT NOT NULL,
        completed_at TEXT,
        config_json TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evidence_items (
        evidence_id TEXT NOT NULL,
        run_id TEXT NOT NULL,
        source_type TEXT NOT NULL,
        provider TEXT NOT NULL,
        title TEXT,
        url_or_uri TEXT,
        published_at TEXT,
        retrieved_at TEXT NOT NULL,
        excerpt TEXT NOT NULL,
        raw_payload_hash TEXT NOT NULL,
        metadata_json TEXT NOT NULL,
        PRIMARY KEY (run_id, evidence_id),
        FOREIGN KEY (run_id) REFERENCES runs(run_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS answer_outputs (
        run_id TEXT PRIMARY KEY,
        final_answer TEXT NOT NULL,
        claims_json TEXT NOT NULL,
        citations_json TEXT NOT NULL,
        evaluation_json TEXT NOT NULL,
        warnings_json TEXT NOT NULL,
        artifact_path TEXT,
        FOREIGN KEY (run_id) REFERENCES runs(run_id) ON DELETE CASCADE
    )
    """,
)

EXPECTED_TABLES = ("answer_outputs", "evidence_items", "runs")
