# Iteration Development Framework

Status: active

Created on: 2026-05-21

Related rules:

- `docs/rules/agent-harness-auto-loop.md`
- `docs/rules/commit-messages.md`
- `docs/rules/stage-tracking.md`
- `docs/rules/completed-work-archive.md`

## Rule

Use an iteration-based development framework for major feature work.

An iteration is one large feature or product capability. Each iteration should have:

- one dedicated branch,
- one top-level iteration plan,
- one staged execution plan,
- one directory of per-stage plan files,
- one stage completion commit per implemented stage,
- one per-stage track file after each stage is completed,
- one completion summary when the iteration is finished,
- one archived completed package under `docs/completed/`.

## Development Flow

Develop each iteration in this order:

1. Read the top-level iteration plan.
2. Read the staged execution plan as the stage index and sequencing overview.
3. Before starting a stage, read that stage's detailed standalone stage plan.
4. Implement only the current stage scope and keep deferred work explicit.
5. Verify the stage against its exit criteria.
6. Create or update the stage track record after implementation.
7. Commit the implementation, tests, and track record as one stage completion commit.
8. After the final stage, write the completion summary and archive the completed package.
9. Return to the harness that initiated the iteration and run it again against the updated agent.
10. Use the harness result to either stop successfully or initiate/update the next iteration.

The initiating harness is not rerun after every stage by default. Per-stage verification belongs to
the stage exit criteria; the harness return point is after the completed iteration has been
summarized and archived.

## Iteration

Every major feature is an iteration.

Create a dedicated branch for each iteration. Use the repository branch prefix by default:

```text
codex/<iteration-name>
```

The active iteration planning package should live under `docs/plans/`:

```text
docs/plans/<iteration-name>-iteration-plan.md
docs/plans/<iteration-name>-staged-execution-plan.md
docs/plans/<iteration-name>-stages/
  README.md
  stage-1-<stage-name>-plan.md
  stage-2-<stage-name>-plan.md
```

The top-level iteration plan explains the overall goal, architecture direction, non-goals,
definition of done, and major risks.

The staged execution plan is the stage index and execution overview. It should link to the
per-stage plan files rather than duplicating all stage detail.

## Stage Plans

Each iteration is split into stages.

Each stage must have a standalone draft plan file before implementation begins. A stage plan is not
a track record. It describes intended work, not completed work.

Before starting implementation for any stage, read the corresponding standalone stage plan file for
that stage. Do not rely only on the staged execution plan or memory of the iteration; the detailed
stage plan is the source of truth for stage-specific scope, constraints, and exit criteria.

Each stage plan must include:

- `Goal`,
- `Implement`,
- `Suggested files`,
- `Do not implement`,
- `Exit criteria`.

It may also include extra sections for important decisions, formulas, configuration, validation
rules, failure modes, and tests.

Use this filename shape:

```text
docs/plans/<iteration-name>-stages/stage-<number>-<stage-name>-plan.md
```

## Stage Commits

Each implemented stage should correspond to one stage completion commit.

Use the stage commit format from `docs/rules/commit-messages.md`:

```text
feat(stage-<number>): <summary>
```

Do not mix multiple completed stages into one implementation commit unless the user explicitly asks
for that.

Planning-only commits may use a docs scope:

```text
docs: plan <iteration-name> iteration
docs: refine <iteration-name> stage plans
```

## Stage Track Records

After each stage is completed, create or update a track file.

A track file is a completion record. It should document what was actually implemented, the task
status, exit criteria status, verification commands, results, and deferred work.

Active stage track files live under `docs/track/` while the iteration is still active:

```text
docs/track/stage-<number>-<stage-name>.md
```

Include the track file in the same stage completion commit as the implementation.

## Iteration Completion

When all stages are complete, create a completion summary.

The summary should record:

- completed scope,
- stage commit list,
- verification results,
- known limitations,
- deferred work,
- archive location.

Then archive the completed iteration package under `docs/completed/<iteration-name>/`.

The archive should contain:

```text
docs/completed/<iteration-name>/
  README.md
  <iteration-name>-iteration-plan.md
  staged-execution-plan.md
  <completion-summary>.md
  stages/
    README.md
    stage-1-<stage-name>-plan.md
    stage-2-<stage-name>-plan.md
  tracks/
    README.md
    stage-1-<stage-name>.md
    stage-2-<stage-name>.md
```

After archiving, update active references so `docs/plans/`, `docs/track/`, and `docs/summary/`
remain available for the next iteration.

Then return to the initiating harness, such as `docs/rules/agent-harness-auto-loop.md`, and rerun
the goal cases against the actual agent entry point. The completed iteration is not the end of an
auto-loop unless the harness passes. If the harness still finds gaps, use those fresh results to
initiate or update the next iteration package.

Do not treat an individual stage completion as the auto-loop return point unless the stage plan
explicitly requires a focused harness smoke for that stage's own exit criteria.

## Plan vs Track

Use these terms precisely:

- A `plan` is written before work starts and describes intended implementation.
- A `track` is written after a stage completes and records what actually happened.
- A `summary` is written after an iteration completes and closes the iteration package.

Do not call a draft stage plan a track.
