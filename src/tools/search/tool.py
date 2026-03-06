# Search root tool: choose sub_tool (email | documents). Sub-tools loaded from dir structure.

from __future__ import annotations

from pathlib import Path

from ..core import Contract, PlanDefined, ToolDefined, ToolObject, load_tool_tree

NAME = "Search"
DESCRIPTION = "Choose a search source (email or documents), then run a query."

# Root search input: only choose which sub-tool to use next (no query yet)
SEARCH_INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["sub_tool"],
    "properties": {
        "sub_tool": {
            "type": "string",
            "enum": ["email", "documents"],
        },
    },
    "additionalProperties": False,
}

# Search output extends base (success) with findings: array of { term, snippet }
SEARCH_OUTPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["success", "findings"],
    "properties": {
        "success": {"type": "boolean"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "term": {"type": "string"},
                    "snippet": {"type": "string"},
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}


class SearchToolObject(ToolObject):
    """Root search tool. Input: choose sub_tool (email | documents). No query at this level."""

    def append_to_contract(self, parent_contract: Contract) -> Contract:
        search_tool_defined = ToolDefined(
            input_schema=SEARCH_INPUT_SCHEMA,
            output_schema=SEARCH_OUTPUT_SCHEMA,
        )
        return parent_contract.extend(
            tool_defined_delta=search_tool_defined,
            plan_defined_delta=PlanDefined(requirements=[]),
        )


def build_search_tool_tree() -> SearchToolObject:
    """
    Load the search tool tree from file structure (CAPABILITY.md, ON_FAILURE.md, parent/children
    inferred from paths). Returns the search root with contracts compiled.
    """
    tools_root = Path(__file__).resolve().parent.parent
    package_name = __package__.rsplit(".", 1)[0] if __package__ else "tools"
    roots = load_tool_tree(tools_root, package_name=package_name)
    search_root = next((r for r in roots if r.id == "search"), None)
    if search_root is None:
        raise LookupError("No tool with id 'search' found under tools root.")
    search_root.compile_contract()
    return search_root
