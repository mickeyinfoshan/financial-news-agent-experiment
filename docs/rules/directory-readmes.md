# Directory README Rule

Status: active

Updated on: 2026-05-21

## Rule

Every new maintained directory must include a README.

When adding a new source, docs, test, script, fixture, or configuration directory:

- add a `README.md` in that directory in the same change,
- explain the directory's ownership boundary and purpose,
- link to child directory README files when useful,
- keep parent README files concise and avoid repeating child-level details.

## Exclusions

Generated or tool-owned directories do not need README files.

Examples:

- `__pycache__/`
- `.pytest_cache/`
- `.ruff_cache/`
- `.uv-cache/`
- `*.egg-info/`
- virtual environments
- build or distribution output directories

## Review Check

Before marking a change complete, check that every new maintained directory introduced by the
change has a corresponding `README.md`.
