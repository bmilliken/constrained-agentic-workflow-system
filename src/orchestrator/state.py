# Run state: current node, logbook, contract, selected tool, scope stack. Stateless architecture.

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from execution.logbook import Logbook
from tools.core.contract import Contract
from tools.core.tool import Tool


@dataclass
class BranchChild:
    """A child of a branch: descriptor for prompts and the next node (leaf or sub-branch)."""

    id: str
    name: str
    description: str
    next_node: AtBranch | AtLeaf


@dataclass
class AtBranch:
    """Current position is a branch; LLM chooses one of children to advance."""

    branch_id: str
    branch_name: str
    children: list[BranchChild]


@dataclass
class AtLeaf:
    """Current position is a leaf tool; can run the tool."""

    tool: Tool


@dataclass
class ScopeFrame:
    """
    One frame on the scope stack. Only leaf frames have blob; branch frames have contract_summary (merged from children).
    parent is the node we return to when we go_back.
    """

    scope_id: str
    type: str  # "branch" | "leaf"
    contract_summary: dict[str, str] = field(default_factory=dict)
    blob: str | None = None
    parent: AtBranch | AtLeaf | None = None


@dataclass
class RunState:
    """
    State object for a run. Holds current node, logbook, contract, selected tool, and scope stack.
    Scope stack is pushed on advance_to_child and popped on go_back; only leaf frames hold blob.
    """

    current_node: AtBranch | AtLeaf
    logbook: Logbook
    contract: Contract
    selected_tool: Tool | None
    scope_stack: list[ScopeFrame] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Ensure scope stack has at least the root frame when at a branch."""
        if not self.scope_stack and isinstance(self.current_node, AtBranch):
            self.scope_stack = [
                ScopeFrame(
                    scope_id=self.current_node.branch_id,
                    type="branch",
                    contract_summary={},
                    blob=None,
                    parent=None,
                )
            ]

    def is_branch(self) -> bool:
        return isinstance(self.current_node, AtBranch)

    def is_leaf(self) -> bool:
        return isinstance(self.current_node, AtLeaf)

    @property
    def children(self) -> list[BranchChild]:
        if not isinstance(self.current_node, AtBranch):
            return []
        return self.current_node.children

    @property
    def tool(self) -> Tool | None:
        if isinstance(self.current_node, AtLeaf):
            return self.current_node.tool
        return None

    def advance_to_child(self, child_id: str) -> None:
        """
        Advance to the node for the chosen child_id. Pushes a new scope frame (branch or leaf).
        child_id is the tool name (e.g. "Email Search") or the child id; both are matched.
        Sets selected_tool when advancing to a leaf.
        """
        if not isinstance(self.current_node, AtBranch):
            return
        for child in self.current_node.children:
            if child.name == child_id or child.id == child_id:
                next_node = child.next_node
                parent = self.current_node
                if isinstance(next_node, AtBranch):
                    frame = ScopeFrame(
                        scope_id=next_node.branch_id,
                        type="branch",
                        contract_summary={},
                        blob=None,
                        parent=parent,
                    )
                else:
                    leaf_tool = next_node.tool
                    scope_id = leaf_tool.config.get("id", leaf_tool.config["name"])
                    frame = ScopeFrame(
                        scope_id=scope_id,
                        type="leaf",
                        contract_summary={},
                        blob=None,
                        parent=parent,
                    )
                self.scope_stack.append(frame)
                self.current_node = next_node
                if isinstance(next_node, AtLeaf):
                    self.selected_tool = next_node.tool
                else:
                    self.selected_tool = None
                return
        raise ValueError(f"Unknown child_id: {child_id!r}")

    def set_current_leaf_blob(self, blob: str) -> None:
        """
        Set the current frame's blob (JSON-serialized tool output). Call after a leaf tool has run.
        No-op if current node is not a leaf or stack is empty.
        """
        if not self.scope_stack or not isinstance(self.current_node, AtLeaf):
            return
        self.scope_stack[-1].blob = blob

    def set_current_leaf_blob_from_output(self, output: dict[str, Any]) -> None:
        """
        Set the current frame's blob from the raw tool output dict (JSON-serialized).
        Call after a leaf tool has run. No-op if current node is not a leaf or stack is empty.
        """
        self.set_current_leaf_blob(json.dumps(output, indent=2))

    def go_back(self, justification: str = "") -> None:
        """
        Pop the current scope and set current_node to the parent. Logs branch_move (with justification)
        or leaf_exit (with findings from template). For leaf, merges per-requirement findings into parent's contract_summary.
        """
        if not self.scope_stack:
            return
        frame = self.scope_stack[-1]
        parent = frame.parent
        if parent is None:
            return
        if isinstance(self.current_node, AtLeaf):
            from execution import format_findings_for_log, render_findings

            tool_name = self.current_node.tool.config["name"]
            blob = frame.blob or "{}"
            findings_dict = render_findings(tool_name, blob, self.contract)
            findings_str = format_findings_for_log(findings_dict)
            self.logbook.append_leaf_exit(tool_name, findings_str)
            if len(self.scope_stack) >= 2:
                parent_frame = self.scope_stack[-2]
                for req, summary in findings_dict.items():
                    parent_frame.contract_summary[req] = summary
        else:
            branch_name = parent.branch_name if isinstance(parent, AtBranch) else ""
            node_name = self.current_node.branch_name
            self.logbook.append_branch_move(
                branch=branch_name,
                direction="back",
                node=node_name,
                justification=justification or "",
            )
        self.scope_stack.pop()
        self.current_node = parent
        if isinstance(parent, AtLeaf):
            self.selected_tool = parent.tool
        else:
            self.selected_tool = None
