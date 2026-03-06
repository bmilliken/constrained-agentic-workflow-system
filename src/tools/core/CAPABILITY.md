# CAPABILITY.md (convention)

Each tool directory has a **CAPABILITY.md** file. It is an **agent-facing prompt**: it describes what the tool does, when to use it, and how to call it (parameters, behavior). The planner and agent use it to choose and invoke tools correctly.

Keep it short and concrete. Do not duplicate the contract schema; describe capability in natural language.
