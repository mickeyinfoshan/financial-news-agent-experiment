# Agentic Research Loop Stage 3 Audit: Evidence Sufficiency Decision

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/agentic-research-loop/stages/stage-3-evidence-sufficiency-decision-plan.md`](../completed/agentic-research-loop/stages/stage-3-evidence-sufficiency-decision-plan.md)
- Track: [`../completed/agentic-research-loop/tracks/stage-3-evidence-sufficiency-decision.md`](../completed/agentic-research-loop/tracks/stage-3-evidence-sufficiency-decision.md)
- Stage commit: `42336cf feat(stage-3): add evidence sufficiency decisions`

## Result

Agentic Research Loop Stage 3 passed. The implementation added a mechanical sufficiency policy
that can return sufficient, search-more, or limited decisions before answer generation; completed
answers now require a sufficient evidence decision rather than only citation mechanics.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add sufficiency decision actions `sufficient`, `search_more`, and `limited` | Passed | `SufficiencyAction` defines all three values; `EvidenceSufficiencyDecision` carries action, reason, suggested queries, warnings, and metadata. |
| Check evidence count versus plan minimum | Passed | `evaluate_evidence_sufficiency` compares `len(news_evidence)` with `plan.minimum_evidence_count`. |
| Check source dates versus requested timeframe | Passed | `_timeframe_mismatch` returns limited reasons when all evidence predates or follows the requested window. |
| Check obvious entity/ticker mismatch | Passed | `_ticker_mismatch` compares planned tickers against evidence metadata and searchable text. |
| Check provider warnings that make retrieval incomplete | Passed | `_blocking_provider_warning` treats missing API key, provider error, and unsupported provider warnings as blocking evidence. |
| Check evidence window too narrow | Passed | `_narrow_evidence_window` flags concentrated evidence for multi-day questions. |
| Suggest follow-up search queries when evidence is weak | Passed | `_search_more_decision` uses `_follow_up_query` and records an `evidence_search_more` warning. |
| Make timeframe mismatch and narrow windows fail sufficiency when material | Passed | Timeframe mismatch immediately returns limited; narrow windows search once and then return limited. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Hardcoded company or industry facet lists | Not found. |
| Claim-level support verification | Not found. |
| Comprehensive coverage model | Not found; policy remains mechanical. |
| Let caveat alone convert insufficient evidence into completed | Not found; limited sufficiency sets `StopReason.INSUFFICIENT_EVIDENCE`. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Insufficient evidence can trigger `search_more` | Passed | Low evidence and narrow-window branches return `SufficiencyAction.SEARCH_MORE` on the first search attempt. |
| Insufficient evidence can return `limited` when no repair is available | Passed | The same branches return `SufficiencyAction.LIMITED` after a search attempt. |
| Completed answer requires sufficient evidence | Passed | `AgentOrchestrator._evaluate_evidence` records sufficiency action; `choose_next_action` returns `SEARCH_MORE` or `RETURN_LIMITED` before answer generation when evidence is not sufficient. |
| Tests cover timeframe mismatch, low evidence count, and narrow evidence window | Passed | `tests/unit/test_evidence_sufficiency.py` contains `test_timeframe_mismatch_returns_limited`, `test_low_evidence_requests_search_more_before_limited`, and `test_narrow_evidence_window_searches_once_then_limits`. |

## Deviation Notes

No deviation found.
