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

The system exposes **composable primitives** as **tool objects** (see §8): each has a contract, CAPABILITY.md, ON_FAILURE.md, and optionally sub-tools.

**Examples of capability primitives:**

- `search(source, query)` — with sub-tools such as notes search, email search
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
4. If criteria not met → trigger failure policy (e.g. supply the generic ON_FAILURE prompt so the agent can choose go up a level, try again, or exit).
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

When a tool fails, the orchestrator supplies the **generic ON_FAILURE** prompt so the agent can choose: go up a level, try again, or exit. If recovery is not possible (e.g. agent chooses exit or max retries), replanning may be triggered.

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

### 8. Tool Objects and Contracts

Tools are represented as **tool objects**: a first-class **Contract** plus agent-facing prompts and optional sub-tools. The contract defines what must be verified for a step to succeed; the actual tool output can be a large blob that is then checked against the contract.

#### Tool object structure

Tools form a **linked tree of nodes**: each tool has an optional **parent** and a list of **children** (sub_tools). You define the tree by creating nodes and linking them via `parent=` or `children=` (no separate “build tree” step beyond that). Compiling contracts is done by calling `compile_contract()` on the root once; it recurses so every node gets its contract set.

Each tool object bundles:

- **id**, **name**, **description** — Identifier and human-facing label and summary.
- **Contract** — A first-class object with two parts (see below). Used for validation, verification, and hierarchy.
- **CAPABILITY.md** — Agent-facing prompt: what the tool does, when to use it, how to call it.
- **ON_FAILURE.md** — **Generic** (system-wide) agent-facing prompt used on any tool failure. It prompts the agent to choose one of: **go up a level**, **try again**, or **exit**. The orchestrator supplies this same ON_FAILURE prompt after any failed step; it is not tool-specific.
- **parent**, **children** (sub_tools) — Optional parent and list of child tool objects whose contracts extend the parent’s (e.g. search → email, documents).

#### Tool directory structure (enforced)

Every tool and sub-tool lives in its own directory with a fixed layout. This structure is **enforced** under `src/tools` (validation runs when loading the tool tree).

Paths and relationships are **inferred from the file structure**: you never pass `capability_md_path`, `on_failure_md_path`, `parent`, or `children` explicitly. The loader discovers tool directories, infers each tool’s id (path relative to the tools root), CAPABILITY.md and ON_FAILURE.md paths (same directory as `tool.py`), and parent/children from the directory hierarchy. Each `tool.py` must define **NAME** and **DESCRIPTION** (module-level constants); the loader uses those when creating the tool instance.

Each tool directory must contain:

- **Sub-tool directories** (zero or more), each of which is itself a tool directory with the same layout
- **CAPABILITY.md**
- **ON_FAILURE.md** — Content is **generic** (same for all tools): prompts for go up a level, try again, or exit. The system may use one shared file or one copy per directory with identical content.
- **tool.py**

Example for the search tool and its sub-tools:

```
src/tools/search/
  email/
    CAPABILITY.md
    ON_FAILURE.md
    tool.py
  documents/
    CAPABILITY.md
    ON_FAILURE.md
    tool.py
  CAPABILITY.md
  ON_FAILURE.md
  tool.py
```

So each sub-tool has its own `tool.py` (and CAPABILITY.md, ON_FAILURE.md). The loader wires parent and children from the directory tree. Adding a new sub-tool means adding a new directory with those three files and defining NAME, DESCRIPTION, and the tool class in `tool.py`; no changes are required in the parent's `tool.py`.

#### On failure: generic ON_FAILURE prompt

When a tool fails, the orchestrator supplies the **generic ON_FAILURE** prompt (one system-wide prompt, not per-tool). It asks the agent to choose:

- **Go up a level** — Return to the parent tool (e.g. to try another sub-tool or escalate).
- **Try again** — Retry the same tool, possibly with different input.
- **Exit** — Abort or hand back to the user.

So recovery and movement on failure are handled by this single generic ON_FAILURE prompt; no tool-specific failure text is required.

#### Contract: tool_defined and plan_defined

The **Contract** is split into two parts:

- **tool_defined** (default) — The fixed input/output shape for this tool, expressed as JSON Schema. Defines the structure of the blob the tool returns and the inputs it accepts. Sub-tools extend the parent’s tool_defined (e.g. notes add file_path, note_name, line_numbers; email add email_name, timestamp, sender).
- **plan_defined** (requirements) — What must be satisfied for this step, supplied at runtime from the plan (e.g. required_findings, search criteria). The planner defines *what* must be found; the tool_defined describes *how* the tool is invoked and the shape of results.

So: one tool = one Contract (with tool_defined + plan_defined) + CAPABILITY.md + optional sub-tools; the system uses a generic ON_FAILURE prompt (go up / try again / exit) on any failure.

#### Contract hierarchy via inheritance (no merge)

Sub-tools **implement the parent** by extending the contract’s schema, not by merging at runtime. The hierarchy is defined in code: base → search → notes / email. Each sub-tool’s output schema is a **strict extension** of the parent’s (e.g. same required fields plus additional properties). When registering a sub-tool, the system checks that the child’s schema is compatible with the parent’s (e.g. via subclass or JSON Schema compatibility). There is no “merge with parent” step at execution time.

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
- Explicit ambiguity states and generic ON_FAILURE prompt (go up / try again / exit) for agent recovery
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
