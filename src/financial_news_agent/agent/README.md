# Agent Runtime

This package contains the minimal contracts for the agentic research loop.

The first iteration keeps the contracts lightweight:

- `ResearchState` records the current run state.
- `AgentAction` records an intended or executed action.
- `AgentObservation` records what the system observed after an action.
- `StopReason` records why the agent stopped.

The runtime should stay bounded and traceable. A completed run must be explainable through its
action and observation records, not only through the final answer.
