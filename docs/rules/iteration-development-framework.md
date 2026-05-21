# Iteration Development Framework

Status: active

Created on: 2026-05-21

Related rules:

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

## Plan vs Track

Use these terms precisely:

- A `plan` is written before work starts and describes intended implementation.
- A `track` is written after a stage completes and records what actually happened.
- A `summary` is written after an iteration completes and closes the iteration package.

Do not call a draft stage plan a track.
