# financial_news_agent Package

This package implements the lean financial news agent MVP: plan the question, retrieve
source-shaped data, normalize it into evidence, build a cited or limited answer, run deterministic
checks, and optionally persist the auditable run bundle.

## Main Flow

- `pipeline.py`: orchestrates planning, news retrieval, optional market context, answer generation,
  and quality gates.
- `models.py`: defines traceability models such as `SourceItem`, `EvidenceItem`, `AnswerClaim`,
  `Citation`, `RunWarning`, and `AgentResult`.
- `evidence.py`: converts source items into evidence items.
- `answering.py`: builds cited and limited answer outputs from evidence.
- `config.py`: loads runtime configuration.

## Subdirectories

- [`adapters/`](adapters/README.md): external and fixture data access boundaries.
- [`evaluation/`](evaluation/README.md): deterministic checks and the fixture regression harness.
- [`planning/`](planning/README.md): minimal LLM question-planning boundary.
- [`storage/`](storage/README.md): minimal SQLite persistence for the final answer chain.
