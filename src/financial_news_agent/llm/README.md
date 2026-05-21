# LLM

LLM client contracts, test doubles, and provider adapters live here.

This package owns provider-shaped request and response objects. Answer generators decide how to
turn those responses into auditable `AgentResult` objects.

The live provider path is OpenAI-compatible and opt-in. Offline tests should prefer
`FakeLLMClient` or `httpx.MockTransport` so CI never needs credentials or network access.
