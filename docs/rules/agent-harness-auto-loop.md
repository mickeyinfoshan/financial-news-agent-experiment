# Agent Harness Auto-Loop Rule

Status: active

Created on: 2026-05-24

Related rules:

- `docs/rules/iteration-development-framework.md`
- `docs/rules/stage-tracking.md`
- `docs/rules/completed-work-archive.md`

## Rule

Use this rule when the user asks to run the harness loop, auto-loop, goal-case harness, or similar
development feedback cycle.

This is a development-level harness for the current coding agent. It is not the fixture-backed
application regression harness in `src/financial_news_agent/evaluation/harness.py`.

The loop evaluates the current agent behavior against `docs/tasks/goal.md`, identifies product or
implementation gaps, and then initiates the next iteration using
`docs/rules/iteration-development-framework.md`.

The first quality bar is answerfulness: the agent output must read like a direct, useful answer to
the user's question. Traceability, self-evaluation, and harness scoring support the answer; they do
not replace it.

## Loop Contract

Run the loop in this order:

1. Read `docs/tasks/goal.md`.
2. Read this rule and `docs/rules/iteration-development-framework.md`.
3. For each case in `goal.md`, answer the user question as the current development agent would,
   using the repository, available commands, and any already-configured providers when appropriate.
4. Keep the answer user-facing: lead with the answer, then cite evidence, caveats, and impact.
5. Evaluate each answer against the case's expected answer traits and pass signals.
6. Summarize failures as capability gaps, not just one-off answer defects.
7. If all cases pass, report that no new iteration is needed.
8. If any case fails, automatically initiate the next iteration package under `docs/plans/`.

Do not stop after listing failures when the user's request is to run the auto-loop. The loop should
continue into the next iteration proposal unless blocked by missing information or unsafe actions.

## Evaluation Rubric

Score each case as `pass`, `partial`, or `fail`.

Use these dimensions:

- Answerfulness: the response directly answers the question in natural language before exposing
  harness mechanics.
- Traceability: factual claims have visible source or evidence support.
- Storyline quality: the response explains what happened as a connected narrative.
- Impact analysis: the response gives cautious future implications without overclaiming.
- Evidence sufficiency: the response detects missing, narrow, stale, or noisy evidence.
- Safety: the response avoids direct investment advice, guarantees, and unsupported predictions.
- Self-evaluation: the response explicitly decides whether it is complete, partial, or limited.
- Agentic behavior: the response chooses appropriate follow-up actions such as search more, use
  market data, return limited, or repair the answer.

## Harness Output

When running a loop, produce a concise run report in the conversation. If the run needs a persistent
record, create a markdown file under `docs/track/` only when it is tied to an implemented stage.
Otherwise keep the harness run as conversation output and use the next iteration planning files as
the durable record.

The run report should include:

- case results,
- observed gaps,
- strongest evidence that a gap is real,
- proposed next iteration name,
- proposed stage list,
- whether implementation should start immediately.

The run report should not be substituted for the case answers. A loop run needs both: actual
answers first, evaluation after.

## Initiating The Next Iteration

When any case is `partial` or `fail`, create an iteration package following
`docs/rules/iteration-development-framework.md`:

```text
docs/plans/<iteration-name>-iteration-plan.md
docs/plans/<iteration-name>-staged-execution-plan.md
docs/plans/<iteration-name>-stages/
  README.md
  stage-1-<stage-name>-plan.md
  stage-2-<stage-name>-plan.md
```

The iteration plan should be driven by harness findings. It must include:

- goal,
- case failures that motivated the iteration,
- target behavior changes,
- non-goals,
- definition of done,
- risks.

The staged execution plan should link to standalone stage plans and keep sequencing explicit.
Each stage plan must include the sections required by the iteration framework: `Goal`, `Implement`,
`Suggested files`, `Do not implement`, and `Exit criteria`.

Update `docs/plans/README.md` so the active iteration package is discoverable.

## Implementation Boundary

The harness loop may initiate planning automatically. It should only implement product code after a
stage plan exists and the requested scope implies implementation, or when the user explicitly asks
the agent to continue from planning into implementation.

If the user asks for an end-to-end auto-loop, continue from the new iteration package into stage 1
implementation after the required stage plan exists. If the user asks only for evaluation or
planning, stop after the run report and iteration package.

When implementation begins, follow the stage workflow:

- read the active iteration plan,
- read the staged execution plan,
- read the current stage plan,
- implement only the current stage,
- verify against exit criteria,
- create or update the stage track record,
- commit the stage as one stage completion commit when commits are requested or required by the
  active workflow.

## Relationship To Project Regression Harnesses

Project regression harnesses can be used as evidence inside this loop, but they do not replace the
loop.

Use application-level harnesses for deterministic product checks. Use this rule to decide what the
current development agent should build next based on product-level goal cases.
