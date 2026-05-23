# Claim-Level Verification Method

Status: deferred

Reviewed on: 2026-05-23

## Why Deferred

Claim-level verification is useful, but it is not part of the current agentic-runtime recovery
scope. Implementing it now would add another evaluator subsystem before the product has the basic
agent loop: search, observe, evaluate, retry, and answer.

The current priority is behavior, not a full claim audit framework.

## Deferred Method

When this is reopened, keep the method narrow:

1. Generate a normal user-facing answer.
2. Extract only factual and high-impact synthesis claims from the answer.
3. Map each extracted claim to the cited evidence IDs already used in the answer.
4. Ask an LLM judge a small bounded question for each claim:
   `supported`, `partially_supported`, `unsupported`, or `not_auditable`.
5. Validate the judge output with code.
6. Let code decide the action:
   - keep supported claims,
   - weaken or remove unsupported claims,
   - request more search only when the missing support is material,
   - fail closed if support cannot be repaired.

The verifier is an internal quality gate. It must not force the final answer into a claim-list
format.

## Current Non-Goal

Do not implement this in the first agentic runtime stage:

- no claim extraction subsystem,
- no claim-source support matrix,
- no semantic entailment scoring,
- no hidden evidence map,
- no separate claim-level repair loop.

## Reopen Criteria

Reopen this only after the core agent loop exists and can demonstrate better behavior on live
company and industry questions. At that point, use this method to harden citation support rather
than to define the first agentic behavior.
