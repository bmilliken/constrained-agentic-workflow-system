# Generic ON_FAILURE prompt (placeholder)

Agent-facing prompt supplied by the orchestrator after any tool failure. Presents three options:

1. **Go up a level** — Return to the parent tool (e.g. try another sub-tool or escalate).
2. **Try again** — Retry the same tool, possibly with different input.
3. **Exit** — Abort or hand back to the user.

*(Content to be filled when implementing the execution/orchestrator integration.)*
