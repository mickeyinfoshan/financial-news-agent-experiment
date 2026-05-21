# Stage Tracking Rule

Status: active

Updated on: 2026-05-21

Related rule: `docs/rules/commit-messages.md`

Framework rule: `docs/rules/iteration-development-framework.md`

## Rule

Every roadmap stage must have a track document when implementation is complete.

Before a stage is considered complete:

- add or update its track document under `docs/track/`,
- record the implemented scope, task status, exit criteria, verification commands, and deferred work,
- include that track document in the stage completion commit.

## Commit Requirement

Stage completion work must be committed.

Use the stage commit format defined in `docs/rules/commit-messages.md`:

```text
feat(stage-<number>): <summary>
```

Do not mark a stage complete only in conversation or only in code. The repository must contain both
the implementation and the corresponding track record.
