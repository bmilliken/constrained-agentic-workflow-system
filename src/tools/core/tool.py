# Single tool type: schema + run. No hierarchy.

from __future__ import annotations

from typing import Any, Callable

from .contract import Contract, PlanDefined, ToolDefined


class Tool:
    """
    A tool: input/output schema, run, and config (from capability_context.yaml).
    Config holds name, description, usage_notes, when_to_use, and id (injected by loader).
    """

    def __init__(
        self,
        input_schema: dict[str, Any],
        output_schema: dict[str, Any],
        run: Callable[[dict[str, Any]], dict[str, Any]],
        config: dict[str, Any],
    ) -> None:
        self.input_schema = input_schema
        self.output_schema = output_schema
        self.run = run
        self.config = config
        self.contract = Contract(
            tool_defined=ToolDefined(
                input_schema=dict(input_schema),
                output_schema=dict(output_schema),
            ),
            plan_defined=PlanDefined(requirements=[]),
        )
