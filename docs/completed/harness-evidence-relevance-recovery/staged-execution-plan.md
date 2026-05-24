# Harness Evidence Relevance Recovery Staged Execution Plan

Status: active

## Stage Index

1. [Strict ticker relevance and concise partial support](harness-evidence-relevance-recovery-stages/stage-1-strict-relevance-and-concise-partials-plan.md)
2. [LLM-first limited answers](harness-evidence-relevance-recovery-stages/stage-2-llm-first-limited-answers-plan.md)

## Sequencing

Stage 1 removes noisy ticker evidence and reduces partial excerpt weight. Stage 2 removes the
remaining normal-path template dependency for evidence-present limited and guardrail answers.
After verification, archive the package and rerun the goal harness.
