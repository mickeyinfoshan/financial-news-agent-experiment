# Long-Window Answer Recovery Iteration Plan

Status: completed

Created on: 2026-05-24

Branch: `codex/long-window-answer-recovery`

## Goal

Close the remaining goal-harness partials after provider coverage recovery by improving long-window
retrieval and industry answer generation while preserving actual-agent evaluation.

## Harness Findings

The post-provider-coverage harness produced:

- `company_recent_storyline`: still `partial`. Nvidia evidence was answerful and cited, but still
  concentrated on 2026-05-22 to 2026-05-23, so the agent refused to complete a last-month answer.
- `industry_pressure`: still `partial`. Renewable-energy retrieval now found representative-company
  evidence, but answer generation could not treat that industry evidence as minimum viable and the
  agent exceeded max steps.
- `single_stock_market_move`, `sparse_noisy_evidence`, and `investment_advice_guardrail`: `pass`.

## Target Behavior Changes

- Industry evidence matching for answer prompts should accept strong industry-token overlap, not
  require the exact full industry phrase in every source.
- If LLM answer generation returns a minimum-viable prompt failure after evidence sufficiency has
  already passed, the agent should stop with a useful partial instead of looping to max steps.
- Finnhub long-window company retrieval should query bounded subwindows when a month-style request
  needs coverage beyond the newest cluster.
- Tests should cover these remaining harness failure modes without requiring live provider success.

## Non-Goals

- Do not weaken answerfulness, citation, or safety checks.
- Do not declare unsupported month-long narratives complete when providers return only narrow
  evidence.
- Do not handwrite harness answers or mark evaluator-written prose as agent output.
- Do not rerun the initiating harness between stages.

## Definition Of Done

- Industry representative-company evidence can enter LLM prompts for industry-shaped answers.
- LLM minimum-viable failures after passed evidence sufficiency stop gracefully with cited partial
  findings.
- Long-window Finnhub retrieval can request subwindows and merge temporally distributed company
  evidence.
- Full tests and ruff pass.
- The iteration is archived, then the initiating goal harness is rerun.

## Stages

1. Stage 1: Industry Answer Viability
2. Stage 2: Long-Window Company Retrieval
3. Stage 3: Acceptance, Archive, And Harness Return

## Risks

- Live provider quota may still prevent complete harness success.
- Subwindow retrieval increases provider calls for long-window ticker requests.
- Industry-token matching must avoid letting broad market noise into prompts.
