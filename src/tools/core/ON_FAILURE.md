# ON_FAILURE.md (convention)

The system uses a **single generic ON_FAILURE prompt** for all tools. It lives at **`src/execution/ON_FAILURE.md`** and is supplied by the orchestrator after any failed step. It prompts the agent to choose: **go up a level**, **try again**, or **exit**.

Each tool directory still contains an **ON_FAILURE.md** file for structure validation; its content is a stub that points to the generic prompt. Do not put tool-specific failure text here—use the generic prompt only.
