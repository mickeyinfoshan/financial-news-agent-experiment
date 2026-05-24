"""Evidence normalization and relevance helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass

from financial_news_agent.models import EvidenceItem, SourceItem

GENERIC_QUERY_TERMS = {
    "about",
    "after",
    "answer",
    "company",
    "did",
    "explains",
    "fall",
    "fell",
    "financial",
    "happen",
    "happened",
    "industry",
    "last",
    "market",
    "month",
    "move",
    "news",
    "over",
    "pressure",
    "recent",
    "sector",
    "stock",
    "stocks",
    "the",
    "this",
    "today",
    "under",
    "what",
    "why",
}
MIN_RELEVANCE_TERM_LENGTH = 3


@dataclass(frozen=True)
class EvidenceRelevanceReport:
    kept: list[EvidenceItem]
    dropped: list[EvidenceItem]
    reasons_by_evidence_id: dict[str, str]

    @property
    def dropped_count(self) -> int:
        return len(self.dropped)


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


def filter_relevant_evidence(
    evidence: list[EvidenceItem],
    *,
    entity_name: str,
    tickers: list[str],
    search_query: str,
) -> EvidenceRelevanceReport:
    terms = _relevance_terms(
        entity_name=entity_name,
        tickers=tickers,
        search_query=search_query,
    )
    if not terms:
        return EvidenceRelevanceReport(
            kept=list(evidence),
            dropped=[],
            reasons_by_evidence_id={},
        )

    kept = []
    dropped = []
    reasons = {}
    for item in evidence:
        if _item_matches_terms(item, terms):
            kept.append(item)
            continue
        dropped.append(item)
        reasons[item.evidence_id] = "no entity, ticker, or industry term in title or excerpt"

    return EvidenceRelevanceReport(
        kept=kept,
        dropped=dropped,
        reasons_by_evidence_id=reasons,
    )


def _relevance_terms(
    *,
    entity_name: str,
    tickers: list[str],
    search_query: str,
) -> set[str]:
    terms = {
        ticker.lower()
        for ticker in tickers
        if len(ticker.strip()) >= 2
    }
    terms.update(_specific_terms(entity_name))

    if not terms:
        terms.update(_specific_terms(search_query))

    return terms


def _specific_terms(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[A-Za-z0-9]+", text.lower())
        if len(token) >= MIN_RELEVANCE_TERM_LENGTH
        and token not in GENERIC_QUERY_TERMS
    }


def _item_matches_terms(item: EvidenceItem, terms: set[str]) -> bool:
    text = " ".join(
        part
        for part in [
            item.title or "",
            item.excerpt,
            item.url_or_uri or "",
        ]
        if part
    ).lower()
    return any(term in text for term in terms)
