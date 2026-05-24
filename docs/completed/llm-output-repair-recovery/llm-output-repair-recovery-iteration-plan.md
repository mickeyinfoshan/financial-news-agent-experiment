# LLM Output Repair Recovery Iteration Plan

Status: completed

Created on: 2026-05-24

Branch: `codex/llm-output-repair-recovery`

## Problem Summary

The post-iteration goal harness after `agentic-retrieval-repair` still failed. The failures changed
shape:

- Nvidia became an honest limited/partial answer because source coverage stayed narrow.
- Sparse microcap and investment-advice guardrail passed.
- Tesla and renewable energy failed because the LLM answer generator produced invalid citation
  output, and the runtime surfaced the internal validation error as the user-facing answer.

The worst current failure is not that the agent refuses; it is that a recoverable answer-generation
failure leaks implementation details instead of producing a useful cited partial from available
evidence.

## Goal

When LLM output validation fails and evidence exists, recover into a readable cited partial answer
instead of exposing internal validation errors.

## Target Behavior Changes

- User-facing answers must not start from or center on `LLM output could not be validated`.
- If evidence exists and LLM limited generation also fails validation, fall back to cited partial
  findings from current evidence.
- Keep invalid-output warnings in metadata/trace for debugging.
- Preserve hard safety failures and no-evidence honest limited answers.
- Make Tesla and renewable-style cases useful partials instead of internal error reports.

## Non-Goals

- Do not add a provider.
- Do not implement claim-level semantic verification.
- Do not hide validation warnings from metadata or trace.
- Do not loosen citation validation in this iteration unless a later stage explicitly designs a
  repair path.

## Definition Of Done

- LLM output invalid with usable evidence routes to cited partial fallback.
- LLM output invalid without evidence remains limited and honest.
- Goal harness no longer fails cases solely because an internal validation error is exposed as the
  final answer.
- Full pytest and ruff pass.
- Live goal harness is rerun after completion.
