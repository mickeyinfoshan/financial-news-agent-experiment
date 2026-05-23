import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.answering import LLMAnswerGenerator
from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import run_deterministic_checks
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import TransitionalQuestionPlanner
from financial_news_agent.storage import RunBundleMetadata, SQLiteRunRepository

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def fixture_planner() -> TransitionalQuestionPlanner:
    return TransitionalQuestionPlanner()


def test_completed_smoke_run_can_be_saved_and_reloaded(tmp_path) -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=fixture_planner(),
        as_of=AS_OF,
    )
    assert result.status == AgentStatus.COMPLETED

    repository = SQLiteRunRepository(tmp_path / "runs.db", artifact_dir=tmp_path / "artifacts")
    artifact_path = repository.save_run_bundle(
        result,
        RunBundleMetadata(
            as_of_datetime=AS_OF,
            config={"news_provider": "fixture", "fixture": str(FIXTURE_PATH)},
            evaluation={
                check.name: {"passed": check.passed, "message": check.message}
                for check in run_deterministic_checks(result)
            },
            artifact={
                "source_query": result.question,
                "evidence_count": len(result.evidence),
                "claim_count": len(result.claims),
            },
        ),
    )

    reloaded = repository.load_run_bundle(result.run_id)

    assert reloaded == result
    assert artifact_path is not None
    assert artifact_path.exists()
    artifact_payload = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert artifact_payload["artifact"]["evidence_count"] == len(result.evidence)
    assert repository.table_names() == ("answer_outputs", "evidence_items", "runs")


def test_reloaded_citations_resolve_to_reloaded_evidence(tmp_path) -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=fixture_planner(),
        as_of=AS_OF,
    )
    repository = SQLiteRunRepository(tmp_path / "runs.db")
    repository.save_run_bundle(
        result,
        RunBundleMetadata(
            as_of_datetime=AS_OF,
            config={"news_provider": "fixture"},
            evaluation={},
        ),
    )

    reloaded = repository.load_run_bundle(result.run_id)
    evidence_ids = {item.evidence_id for item in reloaded.evidence}

    assert reloaded.citations
    assert all(citation.evidence_id in evidence_ids for citation in reloaded.citations)
    assert all(
        set(claim.evidence_ids).issubset(evidence_ids)
        for claim in reloaded.claims
    )


def test_llm_run_metadata_is_saved_to_artifact_and_reloaded(tmp_path) -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(news_fixture_path=FIXTURE_PATH),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("success")),
        planner=fixture_planner(),
        as_of=AS_OF,
    )
    assert result.status == AgentStatus.COMPLETED
    assert result.metadata["answer_generator"] == "llm"

    repository = SQLiteRunRepository(tmp_path / "runs.db", artifact_dir=tmp_path / "artifacts")
    artifact_path = repository.save_run_bundle(
        result,
        RunBundleMetadata(
            as_of_datetime=AS_OF,
            config={"news_provider": "fixture"},
            evaluation={},
            artifact=None,
        ),
    )

    reloaded = repository.load_run_bundle(result.run_id)

    assert artifact_path is not None
    artifact_payload = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert artifact_payload["run_metadata"] == result.metadata
    assert reloaded.metadata == result.metadata
    assert reloaded.metadata["prompt_version"] == "llm_answer_v1"
    assert reloaded.metadata["prompted_evidence_ids"]
    assert reloaded.metadata["token_usage"] == {
        "prompt_tokens": None,
        "completion_tokens": None,
        "total_tokens": None,
    }


def test_schema_can_be_recreated_from_scratch(tmp_path) -> None:
    db_path = tmp_path / "nested" / "runs.db"
    repository = SQLiteRunRepository(db_path)

    repository.initialize_schema()

    with sqlite3.connect(db_path) as connection:
        table_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            """
        ).fetchone()[0]

    assert table_count == 3
