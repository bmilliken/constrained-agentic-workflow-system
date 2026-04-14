#!/usr/bin/env python3
"""
Run each document search tool with sample input and print the logs they produce
(invoked + result), similar to preview_prompts.
Run from project root: PYTHONPATH=src python3 scripts/run_document_tools.py
"""
from __future__ import annotations

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
_src = _root / "src"
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from tools.search import get_all_branch_configs, get_search_branch_config, get_tools
from orchestrator import get_root

# Sample paths under project root so tools succeed when run from repo
PROJECT_ROOT = _root
SAMPLE_FILE = _root / "src" / "tools" / "search" / "documents" / "grep" / "tool.py"
SEARCH_PATH = _root / "src"


def main() -> None:
    tools = get_tools()
    branch_config = get_search_branch_config()
    all_branch_configs = get_all_branch_configs()
    root = get_root(tools, branch_config, "search", all_branch_configs)

    # Resolve Documents Search branch and collect leaf tools
    doc_tools = []
    for child in root.children:
        if child.name == "Documents Search" and hasattr(child.next_node, "children"):
            for sub in child.next_node.children:
                if hasattr(sub.next_node, "tool"):
                    doc_tools.append((sub.name, sub.next_node.tool))
            break

    if not doc_tools:
        print("No document child tools found.")
        return

    for name, tool in doc_tools:
        print("=" * 60)
        print(f"Tool: {name}")
        print("=" * 60)

        if name == "Grep Search":
            input_ = {
                "terms": "INPUT_SCHEMA, run",
                "path": str(SEARCH_PATH),
                "case_sensitive": False,
            }
        elif name == "Line Range":
            input_ = {
                "file_path": str(SAMPLE_FILE),
                "start_line": 1,
                "end_line": 10,
            }
        elif name == "File List":
            input_ = {
                "pattern": "**/tool.py",
                "path": str(SEARCH_PATH),
            }
        elif name == "File Read":
            input_ = {
                "file_path": str(SAMPLE_FILE),
                "max_lines": 15,
            }
        else:
            continue

        invoked_log = tool.format_log_invoked(input_)
        print(f"  [invoked]  {invoked_log}")

        output = tool.run(input_)
        result_log = tool.format_log_result(output)
        print(f"  [result]   {result_log}")

        # Short summary of output
        if name == "Grep Search":
            results = output.get("results") or []
            total_files = sum(len(r.get("files") or []) for r in results)
            print(f"  [summary]  {len(results)} term(s), {total_files} file(s) with matches")
        elif name == "Line Range":
            lines = output.get("lines") or []
            print(f"  [summary]  lines: {len(lines)} (success={output.get('success')})")
        elif name == "File List":
            files = output.get("files") or []
            print(f"  [summary]  {len(files)} file(s) listed")
        elif name == "File Read":
            content = output.get("content", "")
            truncated = output.get("truncated", False)
            print(f"  [summary]  {len(content)} chars, truncated={truncated}")

        print()

    print("Done. All document tools run with sample input and logs printed.")


if __name__ == "__main__":
    main()
