# ON_FAILURE.md (convention)

Each tool directory has an **ON_FAILURE.md** file. It is an **agent-facing prompt**: it describes what the agent should do when this tool fails (e.g. retry with a different input, escalate to the parent tool, or try another sub-tool). The orchestrator supplies it to the agent after a failed step so the agent can decide recovery.

Keep it short. List clear options (retry, escalate, try sibling sub-tool, etc.).
