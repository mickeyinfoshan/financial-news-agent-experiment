# Task Inputs

This directory contains task-level inputs for development workflows.

The active product behavior cases live in [`goal.md`](goal.md). These cases are used by the
agent harness auto-loop rule in [`../rules/agent-harness-auto-loop.md`](../rules/agent-harness-auto-loop.md)
to evaluate the current development agent and initiate the next iteration when gaps remain.

To trigger the workflow, ask the current agent to run the agent harness auto-loop from
`docs/tasks/goal.md`.
