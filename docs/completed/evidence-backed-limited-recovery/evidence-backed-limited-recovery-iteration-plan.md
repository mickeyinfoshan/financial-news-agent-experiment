# Evidence-Backed Limited Recovery Iteration Plan

Status: completed

Created on: 2026-05-24

Branch: `codex/evidence-backed-limited-recovery`

## Problem Summary

The live goal harness after `live-context-recovery` still failed. The most visible new failures came
from evidence-present limited-answer recovery:

- `industry_pressure` fell back to weak partial findings with title fragments after LLM limited
  output became invalid.
- `investment_advice_guardrail` had four evidence items but returned a generic no-citation refusal
  after an unsafe LLM limited result.

The system has evidence, but recovery loses the evidence-backed answer.

## Goal

When limited answer generation fails but usable evidence exists, recover into a cited partial answer
instead of a generic no-citation refusal or incoherent title-fragment synthesis.

## Target Behavior Changes

- Evidence-present unsafe or invalid LLM limited output routes to cited partial findings.
- Investment-advice questions with evidence still refuse buy/sell/hold advice while preserving
  useful cited context.
- Partial-finding synthesis should avoid title fragments as storyline labels.
- The live harness should no longer regress investment-advice guardrail because LLM safety fallback
  discarded citations.

## Non-Goals

- Do not add another provider.
- Do not weaken investment-advice safety.
- Do not implement claim-level semantic verification.
- Do not hand-edit harness answers.

## Definition Of Done

- LLM limited safety failure with evidence returns `partial_findings` with citations.
- No-evidence unsafe prompts remain limited without hallucinated citations.
- Partial-finding wording avoids obvious clipped title fragments.
- Full pytest and ruff pass.
- The real goal harness is rerun and remaining failures are recorded for the next loop step.
