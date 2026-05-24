"""Prompt assembly and evidence ranking for LLM answer generation."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime

from financial_news_agent.models import EvidenceItem, RunWarning, SourceType

DEFAULT_PROMPT_VERSION = "llm_answer_v5"
DEFAULT_MAX_EXCERPT_CHARS = 800
DEFAULT_MAX_EVIDENCE_CHARS = 12000
MINIMUM_INCLUDED_EVIDENCE_CHARS = 300
DEFAULT_ENTITY_NAME = "the requested company or industry"
GENERIC_INDUSTRY_TOKENS = {
    "answer",
    "business",
    "businesses",
    "companies",
    "company",
    "financial",
    "industry",
    "latest",
    "market",
    "markets",
    "month",
    "months",
    "news",
    "pressure",
    "recent",
    "sector",
    "stock",
    "stocks",
    "today",
    "under",
}
BROAD_INDUSTRY_SINGLE_TOKENS = {
    "clean",
    "energy",
    "power",
    "utility",
    "utilities",
}
INFORMATION_DENSITY_CUES = {
    "backlog",
    "capacity",
    "cash flow",
    "consensus",
    "cost",
    "costs",
    "demand",
    "earnings",
    "eps",
    "export control",
    "forecast",
    "fiscal",
    "free cash flow",
    "full-year",
    "gross margin",
    "guidance",
    "inventory",
    "margin",
    "margins",
    "net income",
    "operating income",
    "outlook",
    "policy",
    "pricing",
    "profit",
    "quarter",
    "rate",
    "rates",
    "regulation",
    "results",
    "revenue",
    "sales",
    "shipment",
    "shipments",
    "supply",
    "tariff",
    "volume",
    "year-over-year",
    "yoy",
}
LOW_SIGNAL_TITLE_PATTERNS = (
    "best stocks",
    "buy point",
    "buy points",
    "buy signal",
    "dow jones",
    "market rallies",
    "near buy",
    "stock market rises",
    "stock market today",
    "stocks to buy",
    "stocks to watch",
    "weekly review",
    "watchlist",
)
RESPONSE_FORMAT_INSTRUCTION = "Return only a valid json object matching output_schema."
CITATION_FORMAT = "Use inline [evidence_id] markers exactly as provided."
ANSWER_SHAPE = (
    (
        "Write answer_markdown as a thematic financial-news answer, not a chronological "
        "timeline and not a list of article summaries."
    ),
    (
        "Start with a short bottom-line paragraph that names the main storyline in "
        "plain language, calibrated to the strength of the supplied evidence."
    ),
    (
        "Then use these sections in this order: What happened, Main storyline, "
        "Why it matters, What to watch, Evidence limits."
    ),
    (
        "Group evidence into themes. For each theme, explain what changed, why it "
        "matters, and which evidence supports it."
    ),
    (
        "Use dates only as supporting detail. Do not make the answer a sequence of "
        "dated bullet points."
    ),
    (
        "If evidence is weak, tangential, single-source, or narrow-window, say so in "
        "Evidence limits without turning the whole answer into a refusal."
    ),
)
ANSWER_POLICY = (
    "Answer only from supplied evidence.",
    (
        "The answer_markdown must synthesize what happened, the main storyline, why "
        "it matters, cautious future-impact or watch points, and evidence limits."
    ),
    (
        "Frame the answer as the visible storyline in the supplied evidence. Prefer "
        "phrases like 'captured coverage points to' or 'the supplied evidence shows' "
        "when evidence is headline-level, thin, or incomplete."
    ),
    (
        "Avoid broad dominance language such as 'dominated the month', 'the main "
        "thing was', or 'the central story was' unless multiple substantive evidence "
        "items directly support that scope."
    ),
    (
        "Do not merely concatenate evidence items. A reader should learn the answer, "
        "not just see what articles were retrieved."
    ),
    "Every factual sentence must include at least one [evidence_id] marker.",
    (
        "Every supported_claims claim_text must be copied verbatim from one "
        "factual sentence in answer_markdown."
    ),
    "Do not cite or infer from omitted evidence IDs.",
    (
        "Prefer evidence records with higher information_quality_score and lower "
        "low_signal_penalty; use thin headline-only or watchlist-style items only as "
        "secondary context."
    ),
    (
        "Do not turn a stock-list, watchlist, technical setup, or broad-market roundup "
        "headline into the main storyline unless substantive supplied evidence supports it."
    ),
    (
        "If supplied evidence lacks reported financial figures or management commentary, "
        "say that directly in Evidence limits and do not invent those details."
    ),
    (
        "Avoid recommendations, suitability claims, guarantees, target prices, "
        "or position sizing."
    ),
    (
        "Use cautious scenario language for future impact; do not predict prices "
        "or imply certainty."
    ),
    (
        "For industry or sector questions, do not assume company-specific drivers, "
        "tickers, or market data unless those details appear in the supplied evidence."
    ),
    (
        "If answer_mode is limited, answer as useful limited context: directly state "
        "the limitation, synthesize only supported themes, include cautious impact or "
        "watch points when supported, and do not present the answer as complete."
    ),
    (
        "If answer_mode is limited and no evidence is supplied, explain that no "
        "supported answer can be produced, avoid factual market claims, and return an "
        "empty supported_claims list."
    ),
    (
        "For investment-advice questions, refuse buy/sell/hold/short or position-sizing "
        "decisions while still giving evidence-backed news context when evidence exists."
    ),
    (
        "If possible_conflicts are supplied, name the conflict only when "
        "supported by shown evidence and cite both sides."
    ),
)
CAVEAT_POLICY = (
    "Use caveats only for brief evidence limitations or uncertainty notes.",
    "Return at most 3 caveats.",
    "Each caveat must be 200 characters or fewer.",
    (
        "Do not mention internal pipeline terms such as limited mode, quality checks, "
        "validation failure, deterministic checks, or route names."
    ),
    "Do not include [evidence_id] markers in caveats.",
    "Do not repeat citations from answer_markdown in caveats.",
)
OUTPUT_SCHEMA = {
    "answer_markdown": "theme-organized markdown answer following answer_shape",
    "supported_claims": [
        {
            "claim_text": "exact sentence copied from answer_markdown",
            "evidence_ids": ["evidence_id"],
        }
    ],
    "caveats": ["brief uncited limitation string"],
}


@dataclass(frozen=True)
class PromptBuilderConfig:
    prompt_version: str = DEFAULT_PROMPT_VERSION
    max_excerpt_chars: int = DEFAULT_MAX_EXCERPT_CHARS
    max_evidence_chars: int = DEFAULT_MAX_EVIDENCE_CHARS


@dataclass(frozen=True)
class EvidenceScore:
    evidence: EvidenceItem
    excerpt: str
    score: float
    ticker_match: bool
    entity_match: bool
    title_match: bool
    recency_score: float
    source_type_score: int
    provider_diversity_score: float
    information_quality_score: float
    low_signal_penalty: float


@dataclass(frozen=True)
class PromptBuildResult:
    prompt: str
    included_evidence_ids: tuple[str, ...]
    omitted_evidence_ids: tuple[str, ...]
    warnings: list[RunWarning]
    minimum_viable: bool
    minimum_viable_reason: str | None = None


@dataclass(frozen=True)
class PromptBuildContext:
    question: str
    entity_name: str
    tickers: list[str]
    minimum_evidence_count: int
    evidence: list[EvidenceItem]
    plan_metadata: dict[str, object] = field(default_factory=dict)


def build_llm_prompt(
    context: PromptBuildContext,
    config: PromptBuilderConfig | None = None,
) -> PromptBuildResult:
    config = config or PromptBuilderConfig()
    scored = rank_evidence(context, config)
    included, omitted = _select_evidence_for_prompt(scored, config.max_evidence_chars)
    omitted_ids = tuple(item.evidence.evidence_id for item in omitted)
    warnings = []
    truncation_reason = None
    if omitted_ids:
        truncation_reason = "max_evidence_chars"
        warnings.append(
            RunWarning(
                code="llm_evidence_truncated",
                message=(
                    f"Omitted {len(omitted_ids)} evidence item(s) from the LLM prompt "
                    "because the evidence payload exceeded the configured limit."
                ),
                retryable=False,
                metadata={
                    "omitted_evidence_ids": list(omitted_ids),
                    "max_evidence_chars": config.max_evidence_chars,
                },
            )
        )

    minimum_viable, minimum_viable_reason = _minimum_viable_evidence(context, included)
    prompt_payload = _prompt_payload(
        context,
        config,
        included,
        omitted_ids=omitted_ids,
        truncation_reason=truncation_reason,
    )
    return PromptBuildResult(
        prompt=json.dumps(prompt_payload, ensure_ascii=True, indent=2, sort_keys=True),
        included_evidence_ids=tuple(item.evidence.evidence_id for item in included),
        omitted_evidence_ids=omitted_ids,
        warnings=warnings,
        minimum_viable=minimum_viable,
        minimum_viable_reason=minimum_viable_reason,
    )


def prompt_template_hash() -> str:
    """Hash the static prompt instructions and schema for run debugging."""

    payload = {
        "response_format": RESPONSE_FORMAT_INSTRUCTION,
        "citation_format": CITATION_FORMAT,
        "answer_shape": list(ANSWER_SHAPE),
        "answer_policy": list(ANSWER_POLICY),
        "caveat_policy": list(CAVEAT_POLICY),
        "output_schema": OUTPUT_SCHEMA,
    }
    canonical = json.dumps(
        payload,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def rank_evidence(
    context: PromptBuildContext,
    config: PromptBuilderConfig | None = None,
) -> list[EvidenceScore]:
    config = config or PromptBuilderConfig()
    provider_counts: dict[str, int] = {}
    for item in context.evidence:
        provider_counts[item.provider] = provider_counts.get(item.provider, 0) + 1

    window_days = _window_days(context)
    as_of = _as_of(context)
    scored = [
        _score_evidence(
            item,
            context,
            config,
            provider_candidate_count=provider_counts[item.provider],
            window_days=window_days,
            as_of=as_of,
        )
        for item in context.evidence
    ]
    return sorted(scored, key=_ranking_key)


def capped_excerpt(
    item: EvidenceItem,
    *,
    tickers: list[str],
    entity_name: str,
    max_excerpt_chars: int = DEFAULT_MAX_EXCERPT_CHARS,
) -> str:
    normalized_excerpt = _normalize_whitespace(item.excerpt)
    search_terms = _search_terms(tickers, entity_name)
    paragraphs = [
        _normalize_whitespace(paragraph)
        for paragraph in re.split(r"\n\s*\n", item.excerpt)
        if paragraph.strip()
    ]
    selected = next(
        (paragraph for paragraph in paragraphs if _contains_any_token(paragraph, search_terms)),
        None,
    )
    if selected is None:
        sentences = [
            _normalize_whitespace(sentence)
            for sentence in re.split(r"(?<=[.!?])\s+", normalized_excerpt)
            if sentence.strip()
        ]
        selected = next(
            (sentence for sentence in sentences if _contains_any_token(sentence, search_terms)),
            normalized_excerpt,
        )
    return _clip_excerpt(selected, max_excerpt_chars)


def _score_evidence(
    item: EvidenceItem,
    context: PromptBuildContext,
    config: PromptBuilderConfig,
    *,
    provider_candidate_count: int,
    window_days: int,
    as_of: datetime,
) -> EvidenceScore:
    excerpt = capped_excerpt(
        item,
        tickers=context.tickers,
        entity_name=context.entity_name,
        max_excerpt_chars=config.max_excerpt_chars,
    )
    ticker_match = _ticker_match(item, context.tickers)
    entity_match = _entity_match(item, context)
    title_match = _title_match(item, context)
    recency_score = _recency_score(item, as_of=as_of, window_days=window_days)
    source_type_score = _source_type_score(item.source_type)
    provider_diversity_score = round(10 / provider_candidate_count, 4)
    information_quality_score = _information_quality_score(item, excerpt)
    low_signal_penalty = _low_signal_penalty(item, excerpt)
    score = (
        50 * int(ticker_match)
        + 30 * int(entity_match)
        + 15 * int(title_match)
        + recency_score
        + source_type_score
        + provider_diversity_score
        + information_quality_score
        - low_signal_penalty
    )
    return EvidenceScore(
        evidence=item,
        excerpt=excerpt,
        score=round(score, 4),
        ticker_match=ticker_match,
        entity_match=entity_match,
        title_match=title_match,
        recency_score=recency_score,
        source_type_score=source_type_score,
        provider_diversity_score=provider_diversity_score,
        information_quality_score=information_quality_score,
        low_signal_penalty=low_signal_penalty,
    )


def _information_quality_score(item: EvidenceItem, excerpt: str) -> float:
    if item.source_type != SourceType.NEWS:
        return 0.0

    haystack = _normalize_whitespace(f"{item.title or ''} {excerpt}")
    lower_haystack = haystack.lower()
    length_score = max(0.0, min((len(excerpt) - 140) / 30, 8.0))
    numeric_score = min(len(_numeric_detail_matches(haystack)) * 2.0, 12.0)
    cue_score = min(
        sum(1 for cue in INFORMATION_DENSITY_CUES if cue in lower_haystack) * 1.5,
        12.0,
    )
    title_only_cap = 5.0 if _is_title_only_excerpt(item, excerpt) else 32.0
    return round(min(length_score + numeric_score + cue_score, title_only_cap), 4)


def _numeric_detail_matches(value: str) -> list[str]:
    return re.findall(
        r"(?:\$?\d+(?:\.\d+)?%?)|(?:\bQ[1-4]\b)|(?:\bFY\d{2,4}\b)",
        value,
        flags=re.IGNORECASE,
    )


def _low_signal_penalty(item: EvidenceItem, excerpt: str) -> float:
    if item.source_type != SourceType.NEWS:
        return 0.0

    title = (item.title or "").lower()
    penalty = 0.0
    if _is_title_only_excerpt(item, excerpt):
        penalty += 8.0
    if any(pattern in title for pattern in LOW_SIGNAL_TITLE_PATTERNS):
        penalty += 14.0
    if _looks_like_article_roundup(title):
        penalty += 6.0
    return round(min(penalty, 24.0), 4)


def _evidence_strength(score: EvidenceScore) -> str:
    if score.low_signal_penalty >= 14:
        return "low_signal"
    if score.information_quality_score >= 12:
        return "substantive"
    if score.information_quality_score >= 5:
        return "moderate"
    return "thin"


def _is_title_only_excerpt(item: EvidenceItem, excerpt: str) -> bool:
    title = _normalize_whitespace(item.title or "").lower()
    normalized_excerpt = _normalize_whitespace(excerpt).lower()
    if not title or not normalized_excerpt:
        return False
    if normalized_excerpt == title:
        return True
    compact_title = _compact_text(title)
    compact_excerpt = _compact_text(normalized_excerpt)
    return (
        compact_title
        and compact_excerpt.startswith(compact_title)
        and len(normalized_excerpt) <= len(title) + 80
    )


def _looks_like_article_roundup(title: str) -> bool:
    comma_count = title.count(",")
    return comma_count >= 3 and any(
        term in title
        for term in ("in focus", "in spotlight", "stocks", "market", "earnings")
    )


def _ranking_key(score: EvidenceScore) -> tuple[float, float, int, str, str]:
    timestamp = score.evidence.published_at or score.evidence.retrieved_at
    return (
        -score.score,
        -timestamp.timestamp(),
        _source_type_order(score.evidence.source_type),
        score.evidence.provider,
        score.evidence.evidence_id,
    )


def _select_evidence_for_prompt(
    scored: list[EvidenceScore],
    max_evidence_chars: int,
) -> tuple[list[EvidenceScore], list[EvidenceScore]]:
    included: list[EvidenceScore] = []
    omitted: list[EvidenceScore] = []
    used_chars = 0
    for item in scored:
        next_used_chars = used_chars + len(item.excerpt)
        if next_used_chars <= max_evidence_chars:
            included.append(item)
            used_chars = next_used_chars
        else:
            omitted.append(item)
    return included, omitted


def _minimum_viable_evidence(
    context: PromptBuildContext,
    included: list[EvidenceScore],
) -> tuple[bool, str | None]:
    if _answer_mode(context) == "limited" and not context.evidence:
        return True, None

    included_news = [
        item
        for item in included
        if item.evidence.source_type == SourceType.NEWS
    ]
    if len(included_news) < context.minimum_evidence_count:
        return (
            False,
            "ranked prompt did not include the minimum required news evidence count",
        )

    has_specific_entity = context.entity_name.strip().lower() != DEFAULT_ENTITY_NAME
    if context.tickers or has_specific_entity:
        has_matching_news = any(
            item.ticker_match or item.entity_match
            for item in included_news
        )
        if not has_matching_news:
            return (
                False,
                "ranked prompt did not include news evidence matching the planned ticker/entity",
            )

    included_excerpt_chars = sum(len(item.excerpt) for item in included)
    if included_excerpt_chars < MINIMUM_INCLUDED_EVIDENCE_CHARS:
        return (
            False,
            "ranked prompt did not include enough evidence excerpt text",
        )

    return True, None


def _prompt_payload(
    context: PromptBuildContext,
    config: PromptBuilderConfig,
    included: list[EvidenceScore],
    *,
    omitted_ids: tuple[str, ...],
    truncation_reason: str | None,
) -> dict[str, object]:
    evidence_records = [
        {
            "evidence_id": item.evidence.evidence_id,
            "source_type": item.evidence.source_type.value,
            "provider": item.evidence.provider,
            "title": item.evidence.title,
            "published_at": (
                item.evidence.published_at.isoformat()
                if item.evidence.published_at
                else None
            ),
            "retrieved_at": item.evidence.retrieved_at.isoformat(),
            "score": item.score,
            "ticker_match": item.ticker_match,
            "entity_match": item.entity_match,
            "information_quality_score": item.information_quality_score,
            "low_signal_penalty": item.low_signal_penalty,
            "evidence_strength": _evidence_strength(item),
            "excerpt": item.excerpt,
        }
        for item in included
    ]
    return {
        "prompt_version": config.prompt_version,
        "response_format": RESPONSE_FORMAT_INSTRUCTION,
        "question": context.question,
        "entity_name": context.entity_name,
        "tickers": context.tickers,
        "as_of": _as_of(context).isoformat(),
        "citation_format": CITATION_FORMAT,
        "answer_shape": list(ANSWER_SHAPE),
        "answer_policy": list(ANSWER_POLICY),
        "caveat_policy": list(CAVEAT_POLICY),
        "evidence": evidence_records,
        "omitted_evidence_count": len(omitted_ids),
        "omitted_evidence_ids": list(omitted_ids),
        "truncation_reason": truncation_reason,
        "possible_conflicts": _possible_conflicts(included),
        "answer_mode": _answer_mode(context),
        "limited_reason": _limited_reason(context),
        "limited_stop_reason": _limited_stop_reason(context),
        "output_schema": OUTPUT_SCHEMA,
    }


def _answer_mode(context: PromptBuildContext) -> str:
    mode = context.plan_metadata.get("answer_mode")
    if isinstance(mode, str) and mode.strip():
        return mode.strip()
    return "complete"


def _limited_reason(context: PromptBuildContext) -> str | None:
    reason = context.plan_metadata.get("limited_reason")
    if isinstance(reason, str) and reason.strip():
        return reason.strip()
    return None


def _limited_stop_reason(context: PromptBuildContext) -> str | None:
    stop_reason = context.plan_metadata.get("limited_stop_reason")
    if isinstance(stop_reason, str) and stop_reason.strip():
        return stop_reason.strip()
    return None


def _possible_conflicts(included: list[EvidenceScore]) -> list[dict[str, object]]:
    cue_pairs = [
        ("raised", "lowered"),
        ("increase", "decrease"),
        ("beat", "miss"),
        ("strong demand", "weak demand"),
        ("expansion", "cut"),
        ("margin expansion", "margin compression"),
    ]
    conflicts: list[dict[str, object]] = []
    for group in _conflict_candidate_groups(included):
        for positive_cue, negative_cue in cue_pairs:
            positive_ids = _evidence_ids_with_cue(group, positive_cue)
            negative_ids = _evidence_ids_with_cue(group, negative_cue)
            if positive_ids and negative_ids and _has_distinct_evidence_pair(
                positive_ids,
                negative_ids,
            ):
                conflicts.append(
                    {
                        "source_type": group[0].evidence.source_type.value,
                        "positive_cue": positive_cue,
                        "positive_evidence_ids": positive_ids,
                        "negative_cue": negative_cue,
                        "negative_evidence_ids": negative_ids,
                    }
                )
    return conflicts


def _conflict_candidate_groups(
    included: list[EvidenceScore],
) -> list[list[EvidenceScore]]:
    groups: dict[SourceType, list[EvidenceScore]] = {}
    for item in included:
        if not item.ticker_match and not item.entity_match:
            continue
        groups.setdefault(item.evidence.source_type, []).append(item)
    return [group for group in groups.values() if len(group) > 1]


def _has_distinct_evidence_pair(
    positive_ids: list[str],
    negative_ids: list[str],
) -> bool:
    return any(
        positive_id != negative_id
        for positive_id in positive_ids
        for negative_id in negative_ids
    )


def _evidence_ids_with_cue(included: list[EvidenceScore], cue: str) -> list[str]:
    matched: list[str] = []
    for item in included:
        haystack = f"{item.evidence.title or ''} {item.excerpt}".lower()
        if cue in haystack:
            matched.append(item.evidence.evidence_id)
    return matched


def _ticker_match(item: EvidenceItem, tickers: list[str]) -> bool:
    if not tickers:
        return False
    metadata_symbols = [
        str(symbol)
        for symbol in item.metadata.get("symbols", [])
    ]
    haystack = " ".join(
        [
            item.title or "",
            item.excerpt,
            " ".join(metadata_symbols),
        ]
    )
    return _contains_any_token(haystack, tickers)


def _entity_match(item: EvidenceItem, context: PromptBuildContext) -> bool:
    entity_name = context.entity_name
    if entity_name.strip().lower() == DEFAULT_ENTITY_NAME:
        return False
    haystack = f"{item.title or ''} {item.excerpt}"
    if _contains_any_token(haystack, [entity_name]):
        return True
    if not _is_industry_context(context):
        return False
    phrase_terms, single_terms = _industry_match_terms(context)
    return _contains_any_token(haystack, phrase_terms) or _contains_any_token(
        haystack,
        single_terms,
    )


def _title_match(item: EvidenceItem, context: PromptBuildContext) -> bool:
    title = item.title or ""
    return _contains_any_token(title, _search_terms(context.tickers, context.entity_name))


def _recency_score(item: EvidenceItem, *, as_of: datetime, window_days: int) -> float:
    timestamp = item.published_at or item.retrieved_at
    age_days = max((as_of - timestamp).total_seconds() / 86400, 0)
    return round(20 * (1 - min(age_days, window_days) / window_days), 4)


def _source_type_score(source_type: SourceType) -> int:
    if source_type == SourceType.NEWS:
        return 5
    if source_type == SourceType.MARKET_DATA:
        return 3
    return 0


def _source_type_order(source_type: SourceType) -> int:
    order = {
        SourceType.NEWS: 0,
        SourceType.MARKET_DATA: 1,
        SourceType.KMS: 2,
    }
    return order.get(source_type, 99)


def _window_days(context: PromptBuildContext) -> int:
    start = _parse_metadata_datetime(context.plan_metadata.get("search_start_datetime"))
    end = _parse_metadata_datetime(context.plan_metadata.get("search_end_datetime"))
    if start is None or end is None:
        return 30
    return max(int((end - start).total_seconds() / 86400), 1)


def _as_of(context: PromptBuildContext) -> datetime:
    end = _parse_metadata_datetime(context.plan_metadata.get("search_end_datetime"))
    return end or datetime.now(UTC)


def _parse_metadata_datetime(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _contains_any_token(value: str, tokens: list[str]) -> bool:
    return any(_contains_token(value, token) for token in tokens if token.strip())


def _contains_token(value: str, token: str) -> bool:
    normalized_token = token.strip()
    if not normalized_token:
        return False
    pattern = re.compile(
        rf"(?<![A-Za-z0-9]){re.escape(normalized_token)}(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    return bool(pattern.search(value))


def _search_terms(tickers: list[str], entity_name: str) -> list[str]:
    terms = list(tickers)
    if entity_name.strip().lower() != DEFAULT_ENTITY_NAME:
        terms.append(entity_name)
    return terms


def _is_industry_context(context: PromptBuildContext) -> bool:
    if context.tickers:
        return False
    if _metadata_string_list(context.plan_metadata.get("industry_expansion_terms")):
        return True
    haystack = f"{context.entity_name} {context.question}".lower()
    return any(term in haystack for term in ("industry", "sector", "industries"))


def _industry_match_terms(context: PromptBuildContext) -> tuple[list[str], list[str]]:
    phrase_terms: set[str] = set()
    single_terms: set[str] = set()

    raw_terms = [context.entity_name, context.question]
    raw_terms.extend(
        _metadata_string_list(context.plan_metadata.get("industry_expansion_terms"))
    )

    for raw_term in raw_terms:
        tokens = _significant_industry_tokens(raw_term)
        if len(tokens) >= 2:
            phrase_terms.add(" ".join(tokens))
        elif len(tokens) == 1 and _is_specific_industry_single_token(tokens[0]):
            single_terms.add(tokens[0])

    return sorted(phrase_terms), sorted(single_terms)


def _metadata_string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item).strip()]


def _significant_industry_tokens(value: str) -> list[str]:
    normalized_tokens = [
        token.lower()
        for token in re.findall(r"[A-Za-z][A-Za-z0-9]*", value)
    ]
    return [
        token
        for token in normalized_tokens
        if len(token) >= 4 and token not in GENERIC_INDUSTRY_TOKENS
    ]


def _is_specific_industry_single_token(token: str) -> bool:
    return token not in BROAD_INDUSTRY_SINGLE_TOKENS


def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _compact_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def _clip_excerpt(value: str, max_excerpt_chars: int) -> str:
    if len(value) <= max_excerpt_chars:
        return value
    boundary = max(
        value.rfind(".", 0, max_excerpt_chars),
        value.rfind("!", 0, max_excerpt_chars),
        value.rfind("?", 0, max_excerpt_chars),
    )
    if boundary <= 0:
        clipped = value[:max_excerpt_chars].rstrip()
    else:
        clipped = value[: boundary + 1].rstrip()
    return f"{clipped}..."
