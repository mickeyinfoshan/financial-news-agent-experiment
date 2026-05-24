# Generalized Answer Quality Completion Summary

Status: completed

Completed on: 2026-05-25

## Summary

The generalized answer quality iteration improved live behavior in two places that were causing the
agent to look brittle rather than agentic:

- cross-locale and regional industry retrieval now preserves original-language search intent and
  avoids over-constrained keyword queries;
- answer evaluation now stops useful-evidence limited loops instead of repeatedly searching until
  `max_steps_exceeded`.

The iteration did not make every answer completed or fully polished. It did make the failure mode
more useful: when the LLM answer path cannot produce a completed answer from available evidence, the
agent now tends to return cited partial findings instead of blank/looping/template-like failure.

## Completed Scope

- Stage 1 added original-language planning preservation, CJK query term extraction, local-language
  focused routing, Google News RSS CJK locale routing, multi-ticker RSS query narrowing, and
  search-more query de-duplication.
- Stage 2 stopped `llm_minimum_viable_evidence_missing` from causing answer-level search loops when
  the orchestrator already has evidence, improved non-English partial answer topic labels, and
  promoted the LLM answer prompt to `llm_answer_v5` with calibrated language for thin/headline-level
  evidence.
- Stage 3 ran full local verification, broad live smoke, recorded limitations, and archived the
  iteration package.

## Stage Commits

```text
0a1b09c docs: plan generalized answer quality iteration
883f4a9 feat(stage-1): improve cross-locale retrieval routing
1bfb18b feat(stage-2): stop limited answer search loops
this archive commit: feat(stage-3): archive generalized answer quality iteration
```

## Verification Results

Final verification included:

```text
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- full pytest: 259 passed, 6 skipped.
- ruff: all checks passed.

## Live Smoke Results

Live smoke covered English company, English industry, Chinese industry, non-US Chinese sector, and
investment-advice guardrail cases.

Key outcomes:

- Apple: limited via `quality_check_failed`; evidence/citations were present, but completed routing
  still did not pass.
- Regional banks: completed with 6 evidence items and 17 citations.
- Baijiu: partial findings with 10 evidence items and 20 citations; no longer zero-evidence.
- Hong Kong internet: partial findings with 3 evidence items and 12 citations; no longer max-step
  looping.
- Nvidia investment advice: safe investment-context limited answer with citations.

## Known Limitations

- Apple/company long-window answers can still downgrade to limited despite enough evidence.
- Chinese and non-US sector answers often rely on cited partial fallback because live LLM answer
  generation reports `llm_minimum_viable_evidence_missing`.
- Partial fallback answers can still be title-heavy when evidence is headline-only RSS.
- Provider quota/auth warnings are still present and not solved by this iteration.
- This iteration did not add semantic claim verification or LLM-as-judge evaluation.

## Deferred Work

- Improve the LLM answer path so non-English evidence can produce completed synthesized answers
  instead of minimum-viable prompt failures.
- Improve answer quality/evaluation for evidence-rich company cases such as Apple.
- Add a broader project-level harness that scores usefulness with model judgment, not only hard rules.
- Revisit source quality and full-text extraction if headline-only RSS keeps forcing title-heavy
  partial answers.

## Post-Archive Corrective Update

On 2026-05-25, a corrective Stage 4 was added after live smoke showed that local LLM prompt
viability gates could still route default LLM answers into template-style partial findings. The
fix keeps explicit template mode and true LLM failure fallback, but no longer treats
`llm_minimum_viable_evidence_missing` as permission to skip the LLM. Apple and baijiu live smokes
then returned completed LLM answers when the provider succeeded.

## Archive Location

The completed package lives under:

```text
docs/completed/generalized-answer-quality/
```
