# Base tool object: tree node with contract compilation.

from __future__ import annotations

from .contract import Contract


class ToolObject:
    """
    Base tool object: a node in a linked tree. Has parent, children (sub_tools),
    name, description, id, contract (set by compile_contract), and paths.
    Define the tree by setting parent= or children=.
    Subclasses implement append_to_contract(parent_contract) -> Contract.
    """

    def __init__(
        self,
        id: str,
        name: str,
        description: str,
        capability_md_path: str,
        on_failure_md_path: str,
        parent: ToolObject | None = None,
        children: list[ToolObject] | None = None,
    ) -> None:
        self.id = id
        self.name = name
        self.description = description
        self.contract: Contract | None = None
        self.capability_md_path = capability_md_path
        self.on_failure_md_path = on_failure_md_path
        self.parent = parent
        self.sub_tools: list[ToolObject] = []

        if children is not None:
            for child in children:
                child.parent = self
                self.sub_tools.append(child)
        elif parent is not None:
            parent.sub_tools.append(self)

    def append_to_contract(self, parent_contract: Contract) -> Contract:
        """
        Receive the in-progress (parent) contract and return the contract for
        this tool (parent + this tool's contribution). Subclasses must override.
        """
        raise NotImplementedError("Subclasses must implement append_to_contract")

    def compile_contract(self) -> Contract:
        """
        Build this tool's contract from the hierarchy, then compile all children
        (so one call on the root compiles the whole tree).
        If no parent, start with Contract.base(); else use parent.contract
        (parent must already be compiled). Then set self.contract and recurse.
        """
        if self.parent is None:
            in_progress = Contract.base()
        else:
            if self.parent.contract is None:
                raise RuntimeError(
                    f"Parent {self.parent.id} must be compiled before child {self.id}"
                )
            in_progress = self.parent.contract
        self.contract = self.append_to_contract(in_progress)
        for child in self.sub_tools:
            child.compile_contract()
        return self.contract

    def register_sub_tool(self, sub: ToolObject) -> None:
        """Register a sub-tool: set its parent and append to sub_tools."""
        sub.parent = self
        self.sub_tools.append(sub)
