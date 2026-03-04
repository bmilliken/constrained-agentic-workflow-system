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

The system exposes **composable primitives** rather than hard-coded task workflows.

**Examples of capability primitives:**

- `search(source, query)`  
- `extract_structured_data(schema, text)`  
- `resolve_ambiguity(options)`  
- `create_calendar_event(fields)`  
- `update_note(fields)`  
- `draft_email(context)`  

The planner composes these primitives to achieve goals.

This avoids building rigid domain-specific mega-workflows.

---

### 4. Phase 2: Deterministic Execution

Each step is executed sequentially.

**Execution process:**

1. Pass step inputs to specialized sub-agent.  
2. Sub-agent returns structured output with status and summary.  
3. Orchestrator validates required outputs.  
4. If criteria not met → trigger failure policy.  
5. Only after successful discovery steps can action steps execute.

Action steps (e.g., calendar creation) are **gated by validated structured data**.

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

- A step fails  
- Required outputs are missing  
- Ambiguity cannot be resolved automatically  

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

- Typed outputs  
- Deterministic validation  
- Explicit ambiguity states  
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