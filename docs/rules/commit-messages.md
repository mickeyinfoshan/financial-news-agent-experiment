# Commit Message Rule

Status: active

Updated on: 2026-05-21

## Rule

Use this format for all new commits:

```text
<type>(<scope>): <summary>
```

Allowed types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `build`, `ci`.

Keep the summary short, lowercase, and without a trailing period.

## Stage Commits

Every completed roadmap stage must be committed separately:

```text
feat(stage-<number>): <summary>
```

Examples:

```text
feat(stage-4): add market context
feat(stage-5): add fixture regression harness
```

## Non-Stage Examples

```text
docs(rules): add commit message rule
chore(git): ignore local environment secrets
```

## Disallowed Examples

```text
Implement stage 4 market context
Ignore local environment secrets
```
