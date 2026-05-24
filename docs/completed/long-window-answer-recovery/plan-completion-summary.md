# Long-Window Answer Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

## Summary

The long-window answer recovery iteration targeted the two remaining partial cases from the
post-provider-coverage harness: the Nvidia month-storyline answer still had too narrow an evidence
window, and the renewable-energy industry answer found representative-company evidence but looped
because the LLM prompt viability check did not accept that industry-shaped evidence.

The agent now carries industry expansion terms into answer prompting, accepts strong no-ticker
industry term matches for representative-company evidence, stops gracefully with cited partial
findings when an LLM prompt viability failure follows sufficient evidence, and queries bounded
subwindows for long single-ticker Finnhub company-news requests.

## Completed Scope

- Stage 1 improved industry answer viability and prevented max-step loops after sufficient evidence.
- Stage 2 added bounded long-window Finnhub retrieval for single-ticker company questions.
- Stage 3 ran full verification, recorded acceptance, and archived the iteration package.

## Stage Commits

```text
f6f3ef8 feat(stage-1): improve industry answer viability
c362561 feat(stage-2): broaden long-window company retrieval
```

This archive commit contains Stage 3 acceptance, completion summary, and the completed package move.

## Verification Results

Final verification included:

```text
uv --cache-dir .uv-cache run pytest
uv --cache-dir .uv-cache run ruff check .
```

Results:

- full pytest: 190 passed, 6 skipped.
- ruff: all checks passed.

Focused verification included:

```text
uv --cache-dir .uv-cache run pytest tests/unit/test_llm_prompt_builder.py tests/integration/test_agentic_orchestrator.py tests/unit/test_agent_evaluation_policy.py
uv --cache-dir .uv-cache run ruff check src/financial_news_agent/answering/prompts.py src/financial_news_agent/agent/orchestrator.py tests/unit/test_llm_prompt_builder.py tests/integration/test_agentic_orchestrator.py
uv --cache-dir .uv-cache run pytest tests/unit/test_finnhub_news_adapter.py
uv --cache-dir .uv-cache run ruff check src/financial_news_agent/adapters/news/finnhub.py tests/unit/test_finnhub_news_adapter.py
```

Results:

- Stage 1 focused tests: 19 passed; ruff passed.
- Stage 2 focused tests: 7 passed; ruff passed.

## Known Limitations

- Live provider quota or upstream empty results can still force limited answers.
- Long-window subwindow retrieval is intentionally capped and currently applies only to
  single-ticker Finnhub requests.
- Industry expansion remains explicit and currently covers renewable energy only.
- The initiating goal harness must still judge the actual agent output after this archive commit.

## Deferred Work

- Re-run the initiating goal harness after this archive is committed.
- If any goal case remains partial or failed, use that fresh captured output to initiate or update
  the next auto-loop iteration.

## Archive Location

The completed package lives under:

```text
docs/completed/long-window-answer-recovery/
```
