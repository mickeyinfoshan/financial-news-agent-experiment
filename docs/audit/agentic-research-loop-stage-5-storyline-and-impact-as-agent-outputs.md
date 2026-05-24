# Agentic Research Loop Stage 5 Audit: Storyline And Impact As Agent Outputs

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/agentic-research-loop/stages/stage-5-storyline-and-impact-as-agent-outputs-plan.md`](../completed/agentic-research-loop/stages/stage-5-storyline-and-impact-as-agent-outputs-plan.md)
- Track: [`../completed/agentic-research-loop/tracks/stage-5-storyline-and-impact-as-agent-outputs.md`](../completed/agentic-research-loop/tracks/stage-5-storyline-and-impact-as-agent-outputs.md)
- Stage commit: `e632330 feat(stage-5): add storyline and impact answer gates`

## Result

Agentic Research Loop Stage 5 passed. Completed answers are now evaluated for what-happened,
storyline, cautious future-impact analysis, and caveat language; template and fake LLM outputs were
updated accordingly, and thin headline summaries can no longer pass as completed answers.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Update answer instructions for what happened, storyline, cautious future impact, and caveats | Passed | `ANSWER_POLICY` in `answering/prompts.py` requires those answer dimensions and bumps `DEFAULT_PROMPT_VERSION` to `llm_answer_v2`. |
| Update evaluation criteria so completed answers include those dimensions | Passed | `completed_answer_has_storyline_and_impact` checks completed answers for storyline, future-impact, and caution terms; `run_deterministic_checks` includes it. |
| Ensure industry questions do not inherit company assumptions | Passed | `ANSWER_POLICY` forbids sector answers from assuming company drivers/tickers/market data unless present; template output derives topics from evidence metadata. |
| Keep user answer readable and avoid exposing internal action records | Passed | `TemplateAnswerGenerator` emits answer sections and citations, not agent action records. |
| Use sufficiency and self-evaluation to prevent thin summaries from passing | Passed | Thin fake LLM summaries fail the Stage 5 quality check, go through repair/regeneration, and stop limited when still thin. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Force answers into claim-list format | Not found; claims remain internal traceability data while final answers are prose sections. |
| Buy/sell/hold advice, price targets, or portfolio recommendations | Not found; prompts forbid recommendations and template impact says evidence does not support price targets or portfolio actions. |
| Require all questions to use the same section titles | Not found as a global requirement; the deterministic check is term-based and the LLM prompt does not mandate section titles. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Completed company and industry answers include storyline and future-impact analysis | Passed | Template output includes `What happened`, storyline, `Potential impact`, and caveat sections; `test_template_storyline_uses_industry_evidence_topics` proves industry-topic output does not inherit AI-infrastructure wording. |
| Thin headline summaries fail evaluation or return limited | Passed | `FakeLLMClient("thin_headline_summary")` and `test_pipeline_downgrades_thin_fake_llm_summary` prove thin summaries stop limited. |
| Smoke outputs are materially more useful than prior single-pass output | Passed | Company, market-context, industry, fake LLM, and regression tests assert storyline, potential-impact, and caveat content rather than a single headline summary. |

## Deviation Notes

No deviation found.
