# Answering

Answer generation contracts and implementations live here.

This package owns the boundary from prepared evidence to an auditable `AgentResult`. The pipeline
owns retrieval, planning, and quality-gate fallback; answer generators own completed-answer
construction for a prepared `AnswerGenerationContext`.
