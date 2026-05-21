# Completed Work Archive Rule

Status: active

Updated on: 2026-05-21

Related rules:

- `docs/rules/iteration-development-framework.md`
- `docs/rules/directory-readmes.md`
- `docs/rules/stage-tracking.md`

## Rule

Completed planning packages must move out of the active planning namespace.

When a plan, roadmap, or staged implementation package is complete:

- move the completed plan files under `docs/completed/<package-name>/`,
- move completed per-stage plan files under `docs/completed/<package-name>/stages/`,
- move completed per-stage track records under `docs/completed/<package-name>/tracks/`,
- move completion summaries under the same completed package,
- leave active directories such as `docs/plans/`, `docs/track/`, and `docs/summary/` available for
  the next iteration,
- update references so active documents do not point to stale completed-work paths.

## Directory Shape

Use this shape for completed staged work:

```text
docs/completed/<package-name>/
  README.md
  staged-execution-plan.md
  <roadmap-or-plan>.md
  <completion-summary>.md
  stages/
    README.md
    stage-0-<name>-plan.md
    stage-1-<name>-plan.md
  tracks/
    README.md
    stage-0-<name>.md
    stage-1-<name>.md
```

Package names should be stable and specific, such as `mvp`, `public-beta`, or
`provider-expansion`.

## README Requirement

Completed archive directories are maintained directories. They must follow
`docs/rules/directory-readmes.md`.

At minimum:

- `docs/completed/` needs a README listing completed packages,
- each completed package needs a README explaining what was completed,
- each `tracks/` directory needs a README listing the track files.

## Active Namespace

Generic active filenames may be reused for future iterations after completed work is archived.

Examples:

- `docs/plans/staged-execution-plan.md`
- `docs/track/stage-0-<name>.md`
- `docs/summary/<active-summary>.md`

Do not leave completed stage records in active directories once the package has been marked
complete.
