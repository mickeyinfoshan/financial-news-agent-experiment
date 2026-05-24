# Stage 1 Live Limited Answer Cleanup Plan

Status: draft

## Goal

Stop returning obviously wrong limited-answer text when live evidence exists.

The current live path can end with a generic limited answer that mentions "fixture evidence", drops
retrieved live evidence, and fails citation-marker validation. This stage fixes that visible
failure before changing retrieval strategy.

## Implement

- Make limited-answer wording provider-neutral by default and fixture-specific only when the run
  actually uses fixture evidence.
- Ensure any limited route with non-empty evidence produces cited partial findings instead of a
  blank refusal.
- Fix partial/fallback citation rendering so citation markers use complete evidence IDs and always
  pass deterministic citation-marker checks.
- Route quality-gate failure with evidence to cited partial findings rather than a generic hard
  limited answer.
- Preserve the existing hard-limited behavior when no evidence exists.

## Suggested Files

- `src/financial_news_agent/answering/template.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/agent/evaluation.py`
- `src/financial_news_agent/evaluation/checks.py`
- `tests/unit/test_template_answer_generator.py`
- `tests/unit/test_answer_quality_checks.py`
- `tests/integration/test_agent_repair_actions.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do Not Implement

- Do not change provider selection.
- Do not add new providers.
- Do not change LLM prompts yet.
- Do not relax evidence sufficiency thresholds beyond what is needed to route existing evidence to
  useful partial findings.

## Exit Criteria

- A live-provider limited answer with evidence does not contain "fixture evidence".
- Partial findings include citations that resolve to real evidence IDs.
- Quality-gate failure with evidence returns `limited_route="partial_findings"` or equivalent
  useful-partial metadata, not a blank hard-limited answer.
- No-evidence runs still return a short hard-limited answer.
- Focused tests pass.
