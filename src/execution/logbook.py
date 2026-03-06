# Logbook: story-style log entries for branch, leaf, and failure. In-memory only.

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from jinja2 import Environment, FileSystemLoader


class _LeafTool(Protocol):
    """Protocol for tools that provide log formatters (format_log_invoked, format_log_result)."""

    def format_log_invoked(self, input: dict[str, Any]) -> str: ...
    def format_log_result(self, output: dict[str, Any]) -> str: ...

JUSTIFICATION_CAP = 100
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


class Logbook:
    """
    In-memory log of decisions: branch (routing), leaf (invocation/result), failure (recovery).
    Append via append_branch, append_leaf, append_failure; read via recent(n).
    """

    def __init__(self) -> None:
        self.entries: list[str] = []
        env = Environment(
            loader=FileSystemLoader(str(PROMPTS_DIR)),
            autoescape=False,
        )
        self._tmpl_branch = env.get_template("log_branch.j2")
        self._tmpl_failure = env.get_template("log_failure.j2")

    @staticmethod
    def _cap_justification(s: str | None) -> str:
        if not s:
            return ""
        s = s.strip()
        if len(s) > JUSTIFICATION_CAP:
            return s[: JUSTIFICATION_CAP - 3] + "..."
        return s

    def append_branch(
        self,
        branch: str,
        direction: str,
        target_type: str,
        node: str,
        justification: str | None = None,
    ) -> None:
        """Append one line: at branch X moved direction to target_type node [— justification]."""
        justification = self._cap_justification(justification)
        line = self._tmpl_branch.render(
            branch=branch,
            direction=direction,
            target_type=target_type,
            node=node,
            justification=justification or None,
        ).strip()
        self.entries.append(line)

    def append_leaf(
        self,
        tool: _LeafTool,
        input: dict[str, Any] | None = None,
        output: dict[str, Any] | None = None,
        justification: str | None = None,
    ) -> None:
        """Append one or two lines from the tool's format_log_invoked / format_log_result."""
        justification = self._cap_justification(justification)
        suffix = f" — {justification}" if justification else ""
        if input is not None:
            line = tool.format_log_invoked(input) + suffix
            self.entries.append(line)
        if output is not None:
            line = tool.format_log_result(output) + suffix
            self.entries.append(line)

    def append_failure(
        self,
        node: str,
        context: str,
        error_summary: str,
        action: str,
        justification: str | None = None,
    ) -> None:
        """Append one line: at context node failed: error_summary → action [— justification]."""
        justification = self._cap_justification(justification)
        line = self._tmpl_failure.render(
            node=node,
            context=context,
            error_summary=error_summary,
            action=action,
            justification=justification or None,
        ).strip()
        self.entries.append(line)

    def recent(self, n: int) -> str:
        """Return the last n log lines as a single string (newline-joined)."""
        if n <= 0:
            return ""
        lines = self.entries[-n:]
        return "\n".join(lines)
