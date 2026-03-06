# Single tool type: schema + run. No hierarchy.

from __future__ import annotations

from typing import Any, Callable

from .contract import Contract, PlanDefined, ToolDefined

# Optional formatters for logbook: (input|output) -> str; leaf tool.py can define these.
FormatLogInvoked = Callable[[dict[str, Any]], str]
FormatLogResult = Callable[[dict[str, Any]], str]


class Tool:
    """
    A tool: input/output schema, run, and config (from capability_context.yaml).
    Config holds name, description, usage_notes, when_to_use, and id (injected by loader).
    Optional format_log_invoked / format_log_result for logbook; defaults return minimal lines.
    """

    def __init__(
        self,
        input_schema: dict[str, Any],
        output_schema: dict[str, Any],
        run: Callable[[dict[str, Any]], dict[str, Any]],
        config: dict[str, Any],
        format_log_invoked: FormatLogInvoked | None = None,
        format_log_result: FormatLogResult | None = None,
    ) -> None:
        self.input_schema = input_schema
        self.output_schema = output_schema
        self.run = run
        self.config = config
        self._format_log_invoked = format_log_invoked
        self._format_log_result = format_log_result
        self.contract = Contract(
            tool_defined=ToolDefined(
                input_schema=dict(input_schema),
                output_schema=dict(output_schema),
            ),
            plan_defined=PlanDefined(requirements=[]),
        )

    def format_log_invoked(self, input: dict[str, Any]) -> str:
        """One line for logbook when this tool is invoked. Leaf tool.py may override via loader."""
        if self._format_log_invoked is not None:
            return self._format_log_invoked(input)
        return f"Ran {self.config['name']}."

    def format_log_result(self, output: dict[str, Any]) -> str:
        """One line for logbook when this tool returns. Leaf tool.py may override via loader."""
        if self._format_log_result is not None:
            return self._format_log_result(output)
        return "Done."
