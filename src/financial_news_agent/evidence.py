"""Evidence normalization helpers."""

from __future__ import annotations

from financial_news_agent.models import EvidenceItem, SourceItem


def normalize_sources_to_evidence(
    sources: list[SourceItem],
    *,
    run_id: str,
) -> list[EvidenceItem]:
    """Convert source-shaped adapter records into auditable evidence items."""

    return [
        EvidenceItem.from_source(
            source,
            run_id=run_id,
            evidence_id=f"ev_{index:03d}_{source.source_id}",
        )
        for index, source in enumerate(sources, start=1)
    ]
