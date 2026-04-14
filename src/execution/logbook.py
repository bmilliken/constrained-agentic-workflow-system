# Logbook: structured event log (branch_move, leaf_*, leaf_exit, failure). In-memory only.

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from jinja2 import Environment, FileSystemLoader


class _LeafTool(Protocol):
    """Protocol for tools that provide log formatters (format_log_invoked, format_log_result)."""

    def format_log_invoked(self, input: dict[str, Any]) -> str: ...
    def format_log_result(self, output: dict[str, Any]) -> str: ...


# Event kinds for the unified log
LOG_KIND_BRANCH_MOVE = "branch_move"
LOG_KIND_LEAF_INVOKED = "leaf_invoked"
LOG_KIND_LEAF_RESULT = "leaf_result"
LOG_KIND_LEAF_EXIT = "leaf_exit"
LOG_KIND_FAILURE = "failure"

JUSTIFICATION_CAP = 100
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


@dataclass(frozen=True)
class LogEntry:
    """Single log event: kind + payload. Justification required for branch_move; findings for leaf_exit."""

    kind: str
    payload: dict[str, Any] = field(default_factory=dict)


class Logbook:
    """
    In-memory structured log: branch_move (justification), leaf_invoked, leaf_result, leaf_exit (findings), failure.
    Append via append_branch_move, append_leaf, append_leaf_exit, append_failure; read via recent(n) (rendered to string).
    """

    def __init__(self) -> None:
        self._entries: list[LogEntry] = []
        env = Environment(
            loader=FileSystemLoader(str(PROMPTS_DIR)),
            autoescape=False,
        )
        self._tmpl_branch = env.get_template("log_branch.j2")
        self._tmpl_failure = env.get_template("log_failure.j2")

    @property
    def entries(self) -> list[LogEntry]:
        """Read-only view of log entries (for tests or inspection)."""
        return list(self._entries)

    @staticmethod
    def _cap_justification(s: str | None) -> str:
        if not s:
            return ""
        s = s.strip()
        if len(s) > JUSTIFICATION_CAP:
            return s[: JUSTIFICATION_CAP - 3] + "..."
        return s

    def _render_entry(self, entry: LogEntry) -> str:
        """Render one entry to a string for LLM 'prior steps'."""
        kind = entry.kind
        p = entry.payload
        if kind == LOG_KIND_BRANCH_MOVE:
            direction = p.get("direction", "into")
            node = p.get("node", "")
            justification = p.get("justification", "")
            if direction == "back":
                return f"Back to {p.get('branch', '')}. Reason: {justification}" if justification else f"Back to {p.get('branch', '')}."
            return f"Chose {node}. Reason: {justification}" if justification else f"Chose {node}."
        if kind == LOG_KIND_LEAF_INVOKED:
            return p.get("line", "")
        if kind == LOG_KIND_LEAF_RESULT:
            return p.get("line", "")
        if kind == LOG_KIND_LEAF_EXIT:
            tool_name = p.get("tool_name", "")
            findings = p.get("findings", "")
            return f"Left {tool_name}. Findings: {findings}"
        if kind == LOG_KIND_FAILURE:
            return self._tmpl_failure.render(
                node=p.get("node", ""),
                context=p.get("context", ""),
                error_summary=p.get("error_summary", ""),
                action=p.get("action", ""),
                justification=p.get("justification") or None,
            ).strip()
        return ""

    def append_branch_move(
        self,
        branch: str,
        direction: str,
        node: str,
        justification: str,
    ) -> None:
        """Append a branch_move event. Justification is required (use '' if none)."""
        justification = self._cap_justification(justification or "")
        self._entries.append(
            LogEntry(
                kind=LOG_KIND_BRANCH_MOVE,
                payload={
                    "branch": branch,
                    "direction": direction,
                    "node": node,
                    "justification": justification,
                },
            )
        )

    def append_leaf(
        self,
        tool: _LeafTool,
        input: dict[str, Any] | None = None,
        output: dict[str, Any] | None = None,
        justification: str | None = None,
    ) -> None:
        """Append leaf_invoked and/or leaf_result events from the tool's formatters."""
        justification = self._cap_justification(justification)
        suffix = f" — {justification}" if justification else ""
        if input is not None:
            line = tool.format_log_invoked(input) + suffix
            self._entries.append(
                LogEntry(kind=LOG_KIND_LEAF_INVOKED, payload={"line": line})
            )
        if output is not None:
            line = tool.format_log_result(output) + suffix
            self._entries.append(
                LogEntry(kind=LOG_KIND_LEAF_RESULT, payload={"line": line})
            )

    def append_leaf_exit(self, tool_name: str, findings: str) -> None:
        """Append a leaf_exit event with required findings (template-rendered summary)."""
        self._entries.append(
            LogEntry(
                kind=LOG_KIND_LEAF_EXIT,
                payload={"tool_name": tool_name, "findings": findings},
            )
        )

    def append_failure(
        self,
        node: str,
        context: str,
        error_summary: str,
        action: str,
        justification: str | None = None,
    ) -> None:
        """Append a failure event."""
        justification = self._cap_justification(justification)
        self._entries.append(
            LogEntry(
                kind=LOG_KIND_FAILURE,
                payload={
                    "node": node,
                    "context": context,
                    "error_summary": error_summary,
                    "action": action,
                    "justification": justification or None,
                },
            )
        )

    def append_branch(
        self,
        branch: str,
        direction: str,
        target_type: str,
        node: str,
        justification: str | None = None,
    ) -> None:
        """Backward-compat: append a branch_move. Justification required (pass '' if none)."""
        self.append_branch_move(
            branch=branch,
            direction=direction,
            node=node,
            justification=justification or "",
        )

    def recent(self, n: int) -> str:
        """Return the last n entries rendered as a single string (newline-joined) for prompts."""
        if n <= 0:
            return ""
        subset = self._entries[-n:]
        return "\n".join(self._render_entry(e) for e in subset)
