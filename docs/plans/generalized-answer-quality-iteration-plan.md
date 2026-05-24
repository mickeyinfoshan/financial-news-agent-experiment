# Generalized Answer Quality Iteration Plan

Status: active

Branch: `codex/generalized-answer-quality`

Created on: 2026-05-25

## Goal

Improve live answer usefulness across company, sector, and non-English industry questions without
hardcoding the acceptance cases.

The iteration focuses on failures observed in live and live-adjacent runs:

- non-English industry questions can lose retrieval recall when the planner translates the query,
- search-more can repeat the same ineffective query,
- answer evaluation can continue searching after enough evidence exists and eventually hit
  `max_steps_exceeded`,
- completed answers need calibrated language when evidence is headline-level or narrow.

## Architecture Direction

Keep the current lightweight agent loop. Improve the contracts around planning, retrieval routing,
follow-up query selection, and answer-evaluation stopping behavior.

This iteration should make the agent less brittle by preserving user-language retrieval intent and
by preventing repair loops from masking already useful evidence.

## Non-Goals

- Do not add LLM fallback for planner or answer provider failures. If the configured LLM fails, the
  run may fail closed or return limited.
- Do not add a new news provider.
- Do not introduce LangGraph, multi-agent orchestration, or a new agent framework.
- Do not add claim-level semantic verification.
- Do not add company-specific or industry-specific hardcoded rules for Meta, Apple, baijiu, or any
  other acceptance case.
- Do not change the CLI or system prompt behavior.

## Definition Of Done

- The active iteration has a top-level plan, staged execution plan, standalone stage plans, stage
  track records, stage commits, and a completion summary.
- Local focused tests and full dev tests pass.
- Ruff passes.
- Live or live-adjacent smoke covers more than the original three acceptance cases, including:
  English company, English industry, Chinese industry, and non-US/non-English sector examples.
- The final iteration package is archived under `docs/completed/generalized-answer-quality/`.

## Risks

- Google News RSS behavior is external and can vary by time, locale, and query wording.
- Marketaux and Finnhub quota/auth failures can make multi-source smoke noisy.
- LLM answer quality can regress independently of retrieval improvements.
- Over-tightening sufficiency gates can turn useful evidence into limited/template-like answers.
- Over-broad query expansion can reduce precision; over-narrow local-language focus can reduce recall.

## Current WIP Note

This plan was written after exploratory work had already produced uncommitted code changes. Treat the
current branch diff as in-progress work for this iteration, not as completed stage output. Before any
commit, align the diff to the active stage scope, verify the stage exit criteria, and write the
stage track record.
