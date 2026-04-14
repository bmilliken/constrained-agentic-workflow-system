# Project Report: Constrained Agentic Workflow System for Personal Automation

## Overview

This project aims to build a constrained, deterministic, yet still agentic personal automation system capable of handling tasks such as:

- Email management
- Calendar event creation and modification
- Note searching and updating
- Multi-step task execution

The system must be capable of running locally on a high-end gaming PC using a 70B parameter LLaMA-class model. The primary objective is reliability, debuggability, and composability — not open-ended autonomy.

This system is explicitly designed to avoid the instability commonly observed in general-purpose autonomous agent frameworks.

---

## Core Philosophy

The system is based on the following principles:

1. **Deterministic orchestration must own control flow.**
2. **The LLM proposes plans but does not control execution.**
3. **All tool usage is constrained and schema-validated.**
4. **Workflows are capability-based, not task-specific.**
5. **Failure handling and ambiguity are explicit.**
6. **Context windows remain small and compartmentalized.**
7. **Planning is structured and contract-bound.**

The system prioritizes engineering discipline over prompt improvisation.

---

## System Architecture

### 1. Orchestrator (Deterministic Control Layer)

The orchestrator is pure code and owns:

- State machine management
- Plan validation
- Step execution
- Tool invocation
- Error detection
- Logging and audit trail
- Early exit conditions
- Replanning triggers

The LLM never directly mutates global state.

---

### 2. Phase 1: Constrained Planning

The planning phase generates a structured execution contract.

**Planning constraints:**

- Must reference only existing workflows (capability primitives)
- Must define one step at a time
- Must specify required outputs for each step
- Must define failure policy per step
- Must not invent new tools or capabilities

Planning output is generated in two forms:

- `plan.json` (machine-authoritative)
- `plan.md` (human-readable)

Markdown is never the execution authority.

---

### 3. Capability Primitives (Not Task Workflows)

The system exposes **composable primitives** as **tools** (see §8): each has a contract (input/output schema) and a run function. Agent-facing prompts are Jinja templates in `src/execution/prompts/` (e.g. leaf, failure).

**Examples of capability primitives:**

- `search(source, query)` — e.g. email search, documents search
- `extract_structured_data(schema, text)`
- `resolve_ambiguity(options)`
- `create_calendar_event(fields)`
- `update_note(fields)`
- `draft_email(context)`

The planner composes these primitives to achieve goals. Each tool’s contract defines what must be verified (requirements); a verifier produces booleans from the tool output so the orchestrator can enforce success and failure policy.

This avoids building rigid domain-specific mega-workflows.

---

### 4. Phase 2: Deterministic Execution

Each step is executed sequentially.

**Execution process:**

1. Pass step inputs to the tool (per the tool object’s contract).
2. Tool returns a structured output (blob); a verifier checks it against the step’s contract requirements and produces a verification result (booleans + success).
3. Orchestrator uses the verification result to decide whether required outputs are satisfied.
4. If criteria not met → trigger failure policy (e.g. supply the failure prompt, rendered from `failure.j2`, so the agent can choose go up a level, try again, or ask the user).
5. Only after successful discovery steps can action steps execute.

Action steps (e.g., calendar creation) are **gated by validated verification results** (and any needed data from the tool output).

---

### 5. Ambiguity Handling

Ambiguity is treated as a **formal state**.

**Triggers for ambiguity include:**

- Multiple valid matches
- Conflicting structured outputs
- Missing required fields
- Insufficient confidence in extraction

**Ambiguity resolution options:**

- Ask user for clarification
- Invoke replanning
- Abort execution

Ambiguity detection is not left to subjective model “confidence.”

---

### 6. Replanning Mechanism

Replanning is **explicit**.

Triggered when:

- A step fails (verification result is not satisfied)
- Required outputs are missing
- Ambiguity cannot be resolved automatically

When a tool fails, the orchestrator supplies the **failure prompt** (rendered from `failure.j2`) so the agent can choose: go up a level, try again, or ask the user. If recovery is not possible (e.g. agent chooses ask the user or max retries), replanning may be triggered.

Replanner receives:

- Original goal
- Completed steps
- Failed step details
- Available capability primitives

Replanning produces a revised structured plan.

---

### 7. Context Containment Strategy

To ensure local 70B feasibility:

- Each workflow receives only relevant context
- Outputs are summarized before being passed upstream
- No full conversation history leakage into sub-agents
- State is stored externally and re-injected minimally

The system avoids unbounded context growth.

---

### 8. Tools and Contracts

There is a single **Tool** type: identity, config, input/output schema, and **run**. The loader returns a **flat list** of tools (no hierarchy). The contract defines what must be verified for a step to succeed; the actual tool output can be a large blob that is then checked against the contract.

#### Tool structure

Each **Tool** has: **id**, **name**, **description** (from config); **config** (capability_context.yaml); **input_schema**, **output_schema** (JSON Schema); **run(input) -> dict**; **contract** (set at load time). Agent-facing prompts are shared Jinja templates (e.g. leaf.j2, failure.j2). A **tool directory** has **tool.py** (INPUT_SCHEMA, OUTPUT_SCHEMA, run) and **capability_context.yaml** (name, description, usage_notes, when_to_use). The loader recursively finds all such directories and returns a flat list; names must be unique. Example layout:

```
src/tools/search/email/
  tool.py
  capability_context.yaml
src/tools/search/documents/
  tool.py
  capability_context.yaml
```

#### On failure: generic ON_FAILURE prompt

When a tool fails, the orchestrator supplies the **generic ON_FAILURE** prompt (one system-wide prompt, not per-tool). It asks the agent to choose:

- **Go back** — Return to the previous step or escalate.
- **Try again** — Retry the same tool, possibly with different input.
- **Ask the user** — Hand back to the user for clarification, input, or escalation.

So recovery and movement on failure are handled by this single generic ON_FAILURE prompt; no tool-specific failure text is required.

#### Memory / logbook (history)

The **logbook** records what has happened so far as short, natural-language lines. These lines are passed into the Jinja prompts as **history**, alongside the initial question and the plan. The LLM is not told they are a "log" or "branch/leaf"; it just sees what happened and what to do next.

The orchestrator holds an in-memory `Logbook` and appends one line per event:

- **Routing:** `logbook.append_branch(branch, direction, target_type, node, justification=None)` → line like "Chose Email Search. — user asked for flights". From `log_branch.j2`.
- **Invocation/result:** `logbook.append_leaf(tool, input=..., output=..., justification=...)` → lines from the tool's `format_log_invoked` / `format_log_result` in **tool.py** (e.g. "Searched email for 'x'." / "Found 3 message(s).").
- **Failure/recovery:** `logbook.append_failure(node, context, error_summary, action, justification=None)` → line like "Email Search failed: timeout. → retry". From `log_failure.j2`.

When rendering prompts (leaf.j2, failure.j2), pass **`history=logbook.recent(20)`** so the template gets the last 20 lines. The templates render `{{ history }}` with no "log" label; the model just sees the story and the instruction (what to do).

#### Prompts as Jinja templates (high level)

All agent-facing prompts are **Jinja templates** rendered at runtime with context (e.g. tools, goal, conversation, error details). The system uses two prompt types:

- **Leaf/capability prompt** — Used when the agent is at a tool that calls a function.

- **ON_FAILURE prompt** — Used after any tool failure. A single generic template; context supplies error message and failed step. It asks the agent to choose: go back, try again, or ask the user. User contact is only offered here.

Template and context details (exact variables, file layout) are defined when implementing the execution layer; this section only fixes the roles of the two prompt types.

#### Contract: tool_defined and plan_defined

The **Contract** is split into two parts:

- **tool_defined** (default) — The fixed input/output shape for this tool, expressed as JSON Schema. Defines the structure of the blob the tool returns and the inputs it accepts. Each tool defines its own schema fully (no merging).
- **plan_defined** (requirements) — What must be satisfied for this step, supplied at runtime from the plan (e.g. required_findings, search criteria). The planner defines *what* must be found; the tool_defined describes *how* the tool is invoked and the shape of results.

So: one tool = one Contract (tool_defined + plan_defined) + capability_context.yaml + run; the system uses a generic ON_FAILURE prompt (go back / try again / ask the user) on any failure.

#### Tool schema (no hierarchy)

Each tool defines its **own** input and output schema in tool.py (INPUT_SCHEMA, OUTPUT_SCHEMA). There is no hierarchy or schema merging; the loader builds a flat list of tools.

#### JSON structures for results

Tool inputs and outputs use **JSON-serializable structures** (dicts and lists) so the same format works across all tools and can be implemented in any runtime (Python, over HTTP, in logs). Input and output shape are described with JSON Schema. The orchestrator and verifier consume these structures directly.

#### Tool output vs contract requirements vs verification result

There is an important distinction between what the tool returns and what the contract requires:

| Concept | Meaning |
|--------|--------|
| **Tool output** | The full blob the tool actually returns (e.g. many findings, snippets, metadata). Can be large and tool-specific. |
| **Contract requirements** | The minimal set of things that must be *verified* for the step to succeed. Defined as a list of criteria (e.g. “departure date found”, “flight number found”) — a checklist, not the values themselves. |
| **Verification result** | The result of checking the blob against the contract: **one boolean per requirement** plus an overall `success`. Produced by a **verifier** (e.g. another LLM or deterministic logic). This is what the orchestrator uses for control flow. |

So: the tool may return a ton of information, but the **contract** only specifies what must be confirmed (the requirements). A verifier (e.g. an LLM given the blob and the list of requirements) answers “was each requirement met?” with booleans. The orchestrator then uses that verification result — not the raw blob — to decide success, trigger ON_FAILURE, or allow the next step. The contract requirements are thus booleans (satisfied or not), not the actual values in the blob.

#### Verification step: one agent, one prompt

Verification is **not** a tool (the planner does not schedule a “verify” step). The orchestrator runs verification automatically after each tool call. The design is to **start with one verification agent** and a single prompt:

- The verifier receives the **tool output** (blob) and the **contract** (e.g. the list of requirement labels from plan_defined).
- It returns a **verification result**: one boolean per requirement plus overall `success`, in a structured form (e.g. JSON).
- Its instructions live in a single **.md file** (e.g. `VERIFICATION.md`) that describes this role: given output and contract requirements, produce the booleans. The system can later add per-tool verification prompts if needed.

The verification agent lives in the **execution layer**, not under tools. For example: `src/execution/verification/` with a verifier module (e.g. `verifier.py`) that implements `verify(tool_output, contract) -> VerificationResult`, and a prompt file (e.g. `VERIFICATION.md`) that the verifier loads and passes to the LLM. The orchestrator calls the execution layer to run the tool and then the verifier; it never invokes the verifier as a capability primitive.

---

## Roadmap: Scoped context, unified log, and findings

We are working toward a model where **primary tools** (e.g. Search) maintain **scope-level context** and a **unified event log**, so that moves up and down the tool tree are recorded consistently and the LLM receives only the context it needs at each level.

### Unified event log

- **Single append-only log** of events. Each event has a type; **justification** is required on every **branch move** (going down into a child or back up to a parent). **Findings** are required when **leaving a leaf** (moving up from a tool after it has run).
- Event types: `branch_move` (with justification), `leaf_invoked`, `leaf_result`, `leaf_exit` (with findings), `failure`. Justifications and findings are part of the log entries, not separate systems. The log is the one place to read “what happened,” “why we moved,” and “what we learned.”

### Scope stack (scope-level context)

- **Scope ≈ local variables.** Each node (branch or leaf) has a **scope frame**. Going **down** pushes a frame; going **up** pops it. Only **leaf** frames hold a **blob** (the full tool output); that blob is dropped when we pop. Branch frames hold only **contract_summary** (per-requirement summaries merged from children).
- When we **leave a leaf**: we run a **findings** step (see below), append a `leaf_exit` log entry with those findings, **merge** the leaf’s per-requirement summaries into the parent frame’s `contract_summary`, then pop (and discard the blob). When we **leave a branch**: we append a `branch_move` with justification and pop. So the log never pops; the scope stack does, and only contract-level information is carried up.

### Findings (J2 template)

- When leaving a leaf, we need a **summary of findings** for the log and for merging into the parent’s contract summary. Findings are produced by a **Jinja2 template** that receives context: tool name, tool output as **JSON blob**, and contract requirements. The template is called (e.g. once per requirement) to produce **per-requirement summaries**; those are merged into the parent’s `contract_summary` and also formatted as a single string for the `leaf_exit` log entry. No LLM call for findings; the template is deterministic given the blob and contract.

### Rules we enforce

- **Moving between branches** (down or up) → always log with a **justification**.
- **Moving up from a tool** → always log with **findings** (template-rendered from blob + contract).

This keeps the log and scope model aligned: branch moves are justified; leaf exits are summarized. The orchestrator (when implemented) will use these primitives: structured log, scope stack, `advance_to_child` / `go_back`, and the findings template after each leaf run.

---

## Example Use Case: Flight Discovery + Calendar Event

**User request:**
“Find out when I fly out and add a calendar event.”

**High-level flow:**

1. Planner composes steps using primitives.
2. System executes search step.
3. Extract structured flight data.
4. Validate required fields.
5. If validated → create calendar event.
6. Produce final confirmation message.

**Ambiguity handling:**
If multiple flights found → ambiguity state → ask user.

---

## What This System Is Not

It is **not:**

- A self-modifying autonomous agent
- A freeform tool-exploration loop
- A workspace-owning self-directed AI
- An open-ended research agent

It **is:**

- A bounded, composable, multi-step task agent
- A deterministic workflow engine with LLM-assisted reasoning nodes

---

## Agenticity Definition (Project Standard)

This system qualifies as agentic if it:

- Generates multi-step plans
- Selects between available capability primitives
- Uses tools to modify external systems
- Adapts when steps fail
- Replans under uncertainty

It does not require unbounded autonomy to be agentic.

---

## Expected Failure Modes

- Incorrect initial plan selection
- Insufficient schema specification
- Ambiguity loops
- Missing edge case handling
- Over-reliance on semantic evaluation

**Mitigation strategies:**

- Contract-based verification (requirements → booleans; verifier checks tool output)
- JSON-serializable tool outputs and schemas
- Explicit ambiguity states and generic ON_FAILURE prompt (go up / try again / ask the user) for agent recovery
- Structured replanning
- Strong logging

---

## Tradeoffs

**What is sacrificed:**

- Emergent autonomy
- Creative strategy exploration
- Self-directed workspace mutation

**What is gained:**

- Predictability
- Debuggability
- Local-model viability
- Explicit control boundaries
- Recoverability

---

## Long-Term Vision

This architecture is intended to scale by:

- Adding new capability primitives
- Expanding schema library
- Improving validation logic
- Enhancing replanning heuristics

Without increasing entropy or reducing determinism.

---

## Development

This repo uses [pre-commit](https://pre-commit.com/) and [Commitizen](https://commitizen-tools.github.io/commitizen/) for consistent commits and hook automation.

### One-time setup

1. Create a virtual environment (optional but recommended): `python3 -m venv .venv` and activate it.
2. Install dev dependencies: `pip install -e ".[dev]"`.
3. Install the Git hook: `pre-commit install`.

### Making commits

Use `cz commit` or `cz c` instead of `git commit`. Commitizen will prompt for type, scope, and description and write a conventional commit message; the pre-commit hook will validate it.

---

## Final Summary

The goal is to build a constrained agentic orchestration system that:

- Runs reliably on a local 70B model
- Composes capability primitives to solve multi-step tasks
- Maintains deterministic control flow
- Treats planning as a contract
- Treats ambiguity as a first-class state
- Prioritizes engineering discipline over prompt magic

This system represents a middle path between rigid automation and unbounded autonomous agents — optimized for personal productivity and local deployment.
