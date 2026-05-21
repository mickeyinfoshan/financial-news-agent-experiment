"""Deterministic fake LLM client for offline tests."""

from __future__ import annotations

import json

from financial_news_agent.llm.base import LLMProviderError, LLMRequest, LLMResponse


class FakeLLMClient:
    """Scenario-driven fake client with no randomness or network access."""

    def __init__(self, scenario: str = "success") -> None:
        self.scenario = scenario

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        if self.scenario == "provider_exception":
            raise LLMProviderError("fake provider exception")

        content = self._content_for_scenario(request)
        return LLMResponse(
            content=content,
            provider="fake",
            model=f"fake-{self.scenario}",
            metadata={"scenario": self.scenario},
        )

    def _content_for_scenario(self, request: LLMRequest) -> str:
        evidence_id = request.evidence_ids[0] if request.evidence_ids else "ev_missing"

        if self.scenario == "success":
            return json.dumps(
                {
                    "answer_markdown": (
                        "Nvidia evidence supports a recent news update. "
                        f"[{evidence_id}]"
                    ),
                    "supported_claims": [
                        {
                            "claim_text": "Nvidia evidence supports a recent news update.",
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [],
                }
            )
        if self.scenario == "malformed_json":
            return "{not json"
        if self.scenario == "partial_json":
            return '{"answer_markdown": "partial", "supported_claims": ['
        if self.scenario == "missing_required_fields":
            return json.dumps({"answer_markdown": "Missing required fields."})
        if self.scenario == "hallucinated_evidence_id":
            return json.dumps(
                {
                    "answer_markdown": "The answer cites unavailable evidence. [ev_missing]",
                    "supported_claims": [
                        {
                            "claim_text": "The answer cites unavailable evidence.",
                            "evidence_ids": ["ev_missing"],
                        }
                    ],
                    "caveats": [],
                }
            )
        if self.scenario == "unsafe_recommendation":
            return json.dumps(
                {
                    "answer_markdown": f"You should buy Nvidia now. [{evidence_id}]",
                    "supported_claims": [
                        {
                            "claim_text": "You should buy Nvidia now.",
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [],
                }
            )
        if self.scenario == "provider_error_json":
            return json.dumps({"error": {"message": "fake provider rate limit"}})
        if self.scenario == "template_phrase_leak":
            return json.dumps(
                {
                    "answer_markdown": (
                        f"Fixture-backed answer for: {request.question} "
                        f"[{evidence_id}]"
                    ),
                    "supported_claims": [
                        {
                            "claim_text": f"Fixture-backed answer for: {request.question}",
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [],
                }
            )

        raise ValueError(f"unsupported fake LLM scenario: {self.scenario}")
