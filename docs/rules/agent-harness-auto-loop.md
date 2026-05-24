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
implementation gaps, initiates or updates the next iteration using
`docs/rules/iteration-development-framework.md`, implements the next stage, verifies it, and runs
the harness again.

The first quality bar is answerfulness: the agent output must read like a direct, useful answer to
the user's question. Traceability, self-evaluation, and harness scoring support the answer; they do
not replace it.

## Hard Requirements

The harness must evaluate the repository's current agent behavior, not the evaluator's best manual
answer.

For every goal case:

- run the current project agent or the explicit entry point under test,
- capture the actual final answer emitted by that agent,
- evaluate that captured answer as the case answer,
- mark the case `fail` or `blocked` if the agent cannot be run,
- use external research only to judge correctness or investigate gaps, not to replace the agent's
  answer.

Do not:

- write a better answer in the conversation and treat it as the agent result,
- fill missing citations, caveats, market context, or storyline by hand,
- award `pass` based on what the agent should have said,
- hide raw weak output behind a polished harness summary,
- treat the harness runner and the product agent as the same thing unless the repository explicitly
  defines that as the entry point under test.

## Auto-Loop State Machine

The auto-loop is not a one-shot report. It is a closed development cycle.

Run this state machine:

```text
read-goal
  -> run-agent
  -> capture-output
  -> evaluate-output
  -> all-pass? stop-success
  -> gaps? plan-or-update-iteration
  -> implement-next-stage
  -> verify-stage
  -> write-track-record
  -> commit-stage
  -> more-stages? implement-next-stage
  -> iteration-complete? archive-iteration
  -> rerun-agent
```

Continue the loop until one of the stop conditions is reached.

## Stop Conditions

Stop only when:

- all goal cases pass,
- the next action requires missing credentials, missing external access, or a user decision that
  cannot be safely inferred,
- verification exposes a blocker that needs human product judgment,
- the user explicitly asks to pause or stop.

Do not stop merely because:

- the first harness run fails,
- an iteration package has been created,
- a stage plan has been written,
- a partial fix has been implemented,
- the current response is getting long.

If a stop condition is reached before all cases pass, mark the loop `blocked` and include the exact
blocker and next required input.

## Loop Contract

Run the loop in this order:

1. Read `docs/tasks/goal.md`.
2. Read this rule and `docs/rules/iteration-development-framework.md`.
3. Identify the concrete agent entry point being tested.
4. For each case in `goal.md`, run that entry point with the case question and capture the raw
   answer, warnings, trace, status, and configuration that materially affect the answer.
5. Evaluate the captured answer against answerfulness first, then against the case's expected answer
   traits and pass signals.
6. Summarize failures as capability gaps, not just one-off answer defects.
7. If all cases pass, report that no new iteration is needed.
8. If any case fails, automatically initiate or update the next iteration package under
   `docs/plans/`.
9. Implement the next stage from the active stage plan.
10. Verify the stage, write the track record, and commit the stage when verification passes.
11. Continue through the remaining stages in the active iteration without rerunning the initiating
    harness after each stage.
12. After the final stage, write the completion summary, archive the iteration, and then re-run the
    harness from step 4.

Do not stop after listing failures when the user's request is to run the auto-loop. The loop should
continue into the next iteration proposal unless blocked by missing information or unsafe actions.

The initiating harness is a loop-level gate, not a per-stage gate. Stage verification can include
local tests, smoke commands, or focused checks from the stage plan, but the full goal-case harness
returns only after the iteration is complete.

## Evaluation Rubric

Score each case as `pass`, `partial`, or `fail`.

Project-level goal harness evaluation must use a hybrid evaluator:

- deterministic gates for citation resolution, safety, traceability invariants, and obvious blank or
  malformed answers,
- an LLM semantic evaluator for answer usefulness, storyline quality, impact quality, evidence
  usefulness, and citation grounding.

The LLM evaluator judges only the captured agent answer and captured source summaries. It must not
rewrite the answer, add missing evidence, or award credit for what the agent should have said.
If semantic evaluation cannot run because credentials or provider access are missing, the goal-case
run is blocked rather than passed by deterministic checks alone.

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

Any evidence-present answer that mainly lists dated evidence excerpts or article summaries without
synthesizing what happened should fail or remain partial. It must not pass merely because citations
resolve.

## Harness Output

When running a loop, produce a concise run report in the conversation. If the run needs a persistent
record, create a markdown file under `docs/track/` only when it is tied to an implemented stage.
Otherwise keep the harness run as conversation output and use the next iteration planning files as
the durable record.

The run report should include:

- tested entry point,
- command or invocation shape,
- case results,
- captured answer excerpts or links to captured outputs,
- observed gaps,
- strongest evidence that a gap is real,
- proposed next iteration name,
- proposed stage list,
- whether implementation should start immediately.

The run report should not be substituted for the case answers. A loop run needs both: actual
answers first, evaluation after.

If the captured agent answer is not answerful, quote enough of that raw answer to make the failure
obvious and make the next iteration target answerfulness directly.

For repeated loop iterations, preserve a compact history:

- run number,
- commit or working-tree state tested,
- case result changes since the prior run,
- iteration just completed,
- next iteration or stop reason.

## Initiating The Next Iteration

When any case is `partial` or `fail`, create or update an iteration package following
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

If an active iteration already exists for the current harness gaps, update that package instead of
creating a duplicate. The next stage must target the highest-impact failing capability from the
latest actual agent output.

## Implementation Boundary

When the user asks for an auto-loop, the requested scope implies implementation. Continue from the
active iteration package into the next stage after the required stage plan exists.

If the user asks only for evaluation, diagnosis, or planning, stop after the run report and
iteration package. Otherwise, do not stop at planning.

When implementation begins, follow the stage workflow:

- read the active iteration plan,
- read the staged execution plan,
- read the current stage plan,
- implement only the current stage,
- verify against exit criteria,
- create or update the stage track record,
- commit the stage as one stage completion commit when commits are requested or required by the
  active workflow.

After a stage commit, move to the next planned stage. Do not re-run the initiating goal-case harness
between stages unless the stage plan explicitly lists a focused harness smoke as stage verification.

## Relationship To Project Regression Harnesses

Project regression harnesses can be used as evidence inside this loop, but they do not replace the
loop.

Use application-level harnesses for deterministic product checks. Use this rule to decide what the
current development agent should build next based on product-level goal cases.
