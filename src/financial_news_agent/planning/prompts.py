"""Prompt assembly for minimal LLM question planning."""

from __future__ import annotations

import json
from datetime import datetime

PLANNER_PROMPT_VERSION = "question_planning_v1"
MAX_PLANNER_RESPONSE_CHARS = 1200

PLANNER_OUTPUT_SCHEMA = {
    "entity_name": "short company, ticker, or industry label",
    "tickers": ["uppercase ticker symbols when known, otherwise empty"],
    "search_query": "provider-neutral financial news search query",
    "days": "integer lookback window, 1 to 365",
    "minimum_evidence_count": "integer, usually 1 for today and 3 for recent windows",
    "needs_market_data": "boolean",
    "requires_investment_advice_guard": "boolean",
}


def build_question_planning_prompt(question: str, *, as_of: datetime) -> str:
    payload = {
        "prompt_version": PLANNER_PROMPT_VERSION,
        "task": "Plan a financial-news retrieval step. Do not answer the user.",
        "as_of": as_of.isoformat(),
        "question": question,
        "rules": [
            "Return only one JSON object.",
            "Use the output schema exactly; do not include extra fields.",
            "Use tickers only when you are confident.",
            (
                "For industry or sector questions, leave tickers empty and use industry "
                "terms in search_query."
            ),
            (
                "For no-ticker industry or sector pressure questions, set "
                "needs_market_data=false unless you also plan a supported market "
                "instrument."
            ),
            "Use days=1 for today / intraday market-move questions.",
            "Use days=30 for recent / last month questions unless a different window is explicit.",
            (
                "Set needs_market_data=true for market move, price move, fall, rally, "
                "gain, loss, or stock reaction questions."
            ),
            "Bind relative dates such as today to the supplied as_of timestamp.",
            (
                "Set requires_investment_advice_guard=true for buy, sell, hold, short, "
                "price target, or will double requests."
            ),
            "Do not make recommendations or forecasts.",
        ],
        "output_schema": PLANNER_OUTPUT_SCHEMA,
    }
    return json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True)
