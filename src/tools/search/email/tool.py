# Email search sub-tool: input (query), output (findings with email_name, timestamp, sender).

from __future__ import annotations

from ...core import Contract, PlanDefined, ToolDefined, ToolObject

NAME = "Email Search"
DESCRIPTION = "Search in email."

EMAIL_INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["query"],
    "properties": {
        "query": {"type": "string"},
    },
    "additionalProperties": False,
}

EMAIL_OUTPUT_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "term": {"type": "string"},
                    "snippet": {"type": "string"},
                    "email_name": {"type": "string"},
                    "timestamp": {"type": "string"},
                    "sender": {"type": "string"},
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}


class EmailSearchToolObject(ToolObject):
    """Email search sub-tool. Input: query. Output: findings with email_name, timestamp, sender."""

    def append_to_contract(self, parent_contract: Contract) -> Contract:
        email_tool_defined = ToolDefined(
            input_schema=EMAIL_INPUT_SCHEMA,
            output_schema=EMAIL_OUTPUT_SCHEMA,
        )
        return parent_contract.extend(
            tool_defined_delta=email_tool_defined,
            plan_defined_delta=PlanDefined(requirements=[]),
        )
