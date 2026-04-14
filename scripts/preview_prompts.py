#!/usr/bin/env python3
"""
Preview every prompt by name (no LLM).
Run from project root: PYTHONPATH=src python3 scripts/preview_prompts.py
"""
from __future__ import annotations

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
_src = _root / "src"
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from execution import Logbook, render_branch, render_failure, render_leaf
from orchestrator import RunState, get_root
from tools.core.contract import Contract
from tools.search import get_all_branch_configs, get_search_branch_config, get_tools


def main() -> None:
    tools = get_tools()
    branch_config = get_search_branch_config()
    all_branch_configs = get_all_branch_configs()
    contract = Contract(requirements=["Find departure date", "Find flight number"])
    logbook = Logbook()

    root = get_root(tools, branch_config, "search", all_branch_configs)
    state = RunState(current_node=root, logbook=logbook, contract=contract, selected_tool=None)

    # --- Search Prompt (branch: choose sub-tool) ---
    search_prompt = render_branch(
        tool_name=state.current_node.branch_name,
        children=state.children,
        contract=contract,
        history=logbook.recent(20),
    )
    print("========== Search Prompt ==========\n")
    print(search_prompt)
    print()

    # Simulate choosing Email Search (reply with tool name); branch moves require justification
    state.advance_to_child("Email Search")
    logbook.append_branch_move(
        branch="Search",
        direction="into",
        node="Email Search",
        justification="user asked for flights",
    )

    # --- Email Search Prompt (leaf) ---
    email_tool = state.selected_tool
    assert email_tool is not None
    email_prompt = render_leaf(
        tool_name=email_tool.config["name"],
        task_description=email_tool.config.get("usage_notes", "Searches your email."),
        input_schema=email_tool.input_schema,
        contract=contract,
        history=logbook.recent(20),
        parameters=email_tool.config.get("parameters"),
        input_guidance=email_tool.config.get("input_guidance", ""),
    )
    print("========== Email Search Prompt ==========\n")
    print(email_prompt)
    print()

    # --- Documents Search (branch): show sub-choices ---
    logbook2 = Logbook()
    state2 = RunState(current_node=root, logbook=logbook2, contract=contract, selected_tool=None)
    state2.advance_to_child("Documents Search")
    logbook2.append_branch_move(
        branch="Search",
        direction="into",
        node="Documents Search",
        justification="user asked for document search",
    )
    assert state2.is_branch(), "Documents Search should be a branch with child tools"
    documents_branch_prompt = render_branch(
        tool_name=state2.current_node.branch_name,
        children=state2.children,
        contract=contract,
        history=logbook2.recent(20),
    )
    print("========== Documents Search (branch) Prompt ==========\n")
    print(documents_branch_prompt)
    print()

    # --- Grep Search Prompt (leaf under Documents) ---
    state2.advance_to_child("Grep Search")
    logbook2.append_branch_move(
        branch="Documents Search",
        direction="into",
        node="Grep Search",
        justification="need to find terms in files",
    )
    grep_tool = state2.selected_tool
    assert grep_tool is not None
    grep_prompt = render_leaf(
        tool_name=grep_tool.config["name"],
        task_description=grep_tool.config.get("usage_notes", ""),
        input_schema=grep_tool.input_schema,
        contract=contract,
        history=logbook2.recent(20),
        parameters=grep_tool.config.get("parameters"),
        input_guidance=grep_tool.config.get("input_guidance", ""),
    )
    print("========== Grep Search Prompt ==========\n")
    print(grep_prompt)
    print()

    # --- Simulate Grep run, set blob, then go_back (leaf exit with findings) ---
    fake_grep_output = {"terms": ["departure"], "success": True, "results": [{"term": "departure", "files": []}]}
    state2.set_current_leaf_blob_from_output(fake_grep_output)
    state2.go_back()
    print("========== After go_back from Grep (history with findings) ==========\n")
    print(logbook2.recent(20))
    print()

    # --- Failure Prompt (sample: Email Search failed) ---
    failure_history = "Chose Email Search. Reason: user asked for flights\n"
    failure_prompt = render_failure(
        tool_name="Email Search",
        failed_step="run",
        error_message="Timeout after 5s",
        history=failure_history,
    )
    print("========== Failure Prompt ==========\n")
    print(failure_prompt)
    print("\nDone. No LLM called; prompt preview only.")


if __name__ == "__main__":
    main()
