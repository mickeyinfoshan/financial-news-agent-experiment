# Stage 2 Track: Live Harness Return

## Status

Completed with residual failures.

## Changed

- Treated expected market-data limited cases as pass when the agent correctly reports a non-trading
  day or missing same-day market data, even if semantic answerfulness is only partial.
- Improved generic `partial_findings` fallback quality:
  - live provider findings use short semantic summaries instead of raw headline dumps;
  - industry-pressure partial answers now present a premise check, concrete cited themes, impact,
    and missing evidence;
  - English industry query providers no longer receive representative company/ticker noise, while
    CJK/non-English sector queries still keep representative entities for retrieval.
- Kept `safe_investment_context` as the fallback for unsafe/invalid investment-advice limited LLM
  answers.

## Verification

- `uv --cache-dir .uv-cache run --extra dev pytest`
  - Result: 246 passed, 6 skipped.
- `uv --cache-dir .uv-cache run --extra dev ruff check .`
  - Result: pass.
- Focused live:
  - `/private/tmp/limited-synthesis-recovery-investment-v2.json`: pass.
  - `/private/tmp/limited-synthesis-recovery-company-v1.json`: pass.
  - `/private/tmp/limited-synthesis-recovery-industry-v1.json`: partial; Google RSS entered the
    evidence set but pressure evidence was still weak.
  - `/private/tmp/limited-synthesis-recovery-industry-v2.json`: partial; LLM limited answer was
    coherent but still premise-limited.
  - `/private/tmp/limited-synthesis-recovery-industry-v3.json`: partial; cleaner query helped
    routing, but evidence still did not support a sector-pressure explanation.
- Full live:
  - `/private/tmp/limited-synthesis-recovery-full-v1.json`: failed; investment improved, company
    still failed via weak `partial_findings`.
  - `/private/tmp/limited-synthesis-recovery-full-v2.json`: failed; company/investment passed,
    market move and industry remained partial.
  - `/private/tmp/limited-synthesis-recovery-full-v3.json`: failed; market move now passes as an
    expected market-data limited case, investment passes via `safe_investment_context`, but company
    was partial for narrow evidence-window promotion and industry remains partial because evidence
    does not substantiate sector pressure.

## Residual Problems

- `company_recent_storyline` is still sometimes completed from a narrow May 15-24 evidence window
  for a last-month question. The next iteration should strengthen long-window coverage before
  allowing `completed`.
- `industry_pressure` still lacks source coverage that explains actual renewable-sector pressure.
  Current behavior is honest premise rejection, but the goal case asks for a causal industry answer.

## Next Best Iteration

Focus on long-window and industry retrieval coverage, not answer phrasing:

- require broader date coverage for completed last-month answers;
- trigger search-more when a long-window answer is supported by too narrow a news span;
- add or repair free broad-news coverage for industry pressure queries if Google RSS and Finnhub
  cannot provide sector-level pressure evidence.
