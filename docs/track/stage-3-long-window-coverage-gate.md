# Stage 3 Track: Long-Window Coverage Gate

## Status

Completed with residual source-coverage gap.

## Changed

- Raised default agent loop budget from 12 to 16 steps so a run can complete:
  plan, initial search, market data, evidence evaluation, two search-more attempts, answer
  generation, repair, re-evaluation, and final return.
- Added long-window coverage gating for ticker/company questions:
  - for 21+ day questions with tickers, evidence must span at least 60% of the requested window
    before the agent may treat it as complete;
  - for a 30-day question, that means at least 18 days of evidence coverage.
- Added the same span check in completion coverage evaluation so an LLM-completed answer cannot
  bypass the evidence gate.
- Improved company partial fallback synthesis with a two-sided storyline:
  - operating/demand context;
  - market debate or caution context;
  - explicit evidence-window limits.

## Verification

- `uv --cache-dir .uv-cache run --extra dev pytest`
  - Result: 249 passed, 6 skipped.
- `uv --cache-dir .uv-cache run --extra dev ruff check .`
  - Result: pass.
- Focused live:
  - `/private/tmp/limited-synthesis-recovery-company-window-v5.json`
  - Result: `company_recent_storyline` no longer returns `completed` from a 14-day evidence span.
    It returns `partial_findings` with `evidence_window_too_narrow`; semantic verdict remains
    partial because the current sources still do not provide enough full-window Nvidia coverage.

## Residual Problem

This stage fixes false completion. It does not solve the source coverage gap: Finnhub plus Google
RSS still tend to retrieve concentrated Nvidia evidence for the last-month question. Yahoo Finance
search JSON was tested as a possible free source but was too noisy to add safely without additional
filtering/ranking work.
