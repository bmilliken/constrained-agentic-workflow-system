# Documents search sub-tool: input (query), output (one finding per file,
# each with file_path, note_name, matches[]).

from __future__ import annotations

from ...core import Contract, PlanDefined, ToolDefined, ToolObject

NAME = "Documents Search"
DESCRIPTION = "Search in documents."

DOCUMENTS_INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["query"],
    "properties": {
        "query": {"type": "string"},
    },
    "additionalProperties": False,
}

# Output blob: query, success, findings. One finding per file; each file has
# file_path, note_name, and matches[] (term, snippet, line_numbers per hit).
DOCUMENTS_OUTPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["query", "success", "findings"],
    "properties": {
        "query": {"type": "string"},
        "success": {"type": "boolean"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["file_path", "note_name", "matches"],
                "properties": {
                    "file_path": {"type": "string"},
                    "note_name": {"type": "string"},
                    "matches": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "term": {"type": "string"},
                                "snippet": {"type": "string"},
                                "line_numbers": {
                                    "type": "array",
                                    "items": {"type": "integer"},
                                },
                            },
                            "additionalProperties": True,
                        },
                    },
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}


class DocumentsSearchToolObject(ToolObject):
    """Documents search sub-tool. Input: query. Output: one finding per file
    (file_path, note_name, matches with term/snippet/line_numbers)."""

    def append_to_contract(self, parent_contract: Contract) -> Contract:
        documents_tool_defined = ToolDefined(
            input_schema=DOCUMENTS_INPUT_SCHEMA,
            output_schema=DOCUMENTS_OUTPUT_SCHEMA,
        )
        return parent_contract.extend(
            tool_defined_delta=documents_tool_defined,
            plan_defined_delta=PlanDefined(requirements=[]),
        )
