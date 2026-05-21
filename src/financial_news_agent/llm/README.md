# LLM

LLM client contracts, test doubles, and provider adapters live here.

This package owns provider-shaped request and response objects. Answer generators decide how to
turn those responses into auditable `AgentResult` objects.

The live provider path uses the official OpenAI SDK and is opt-in. Offline tests should prefer
`FakeLLMClient` or injected fake SDK clients so CI never needs credentials or network access.
