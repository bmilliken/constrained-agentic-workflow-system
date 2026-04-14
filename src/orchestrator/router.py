# Router: build root branch and resolve children from flat tools + branch config.

from __future__ import annotations

from tools.core.tool import Tool

from .state import AtBranch, AtLeaf, BranchChild

# Optional: name -> (branch_id, config) for nested branches
BranchConfigsByName = dict[str, tuple[str, dict]]


def _build_branch(
    tools: list[Tool],
    branch_config: dict,
    branch_id: str,
    branch_configs_by_name: BranchConfigsByName | None,
) -> AtBranch:
    """Build one AtBranch; downstream names resolve to tools or nested branches."""
    branch_name = branch_config.get("name", branch_id)
    downstream_names = branch_config.get("downstream") or []
    name_to_tool = {t.config["name"]: t for t in tools}
    children: list[BranchChild] = []
    for name in downstream_names:
        tool = name_to_tool.get(name)
        if tool is not None:
            child_id = tool.config.get("id", name)
            children.append(
                BranchChild(
                    id=child_id,
                    name=tool.config.get("name", name),
                    description=tool.config.get("description", ""),
                    next_node=AtLeaf(tool=tool),
                )
            )
            continue
        if branch_configs_by_name:
            sub = branch_configs_by_name.get(name)
            if sub is not None:
                sub_id, sub_config = sub
                sub_branch = _build_branch(
                    tools, sub_config, sub_id, branch_configs_by_name
                )
                children.append(
                    BranchChild(
                        id=sub_id,
                        name=sub_config.get("name", name),
                        description=sub_config.get("description", ""),
                        next_node=sub_branch,
                    )
                )
    return AtBranch(
        branch_id=branch_id,
        branch_name=branch_name,
        children=children,
    )


def get_root(
    tools: list[Tool],
    branch_config: dict,
    branch_id: str,
    branch_configs_by_name: BranchConfigsByName | None = None,
) -> AtBranch:
    """
    Build the root AtBranch from a flat list of tools and branch config.
    branch_config must have "name", "description", and optionally "downstream" (list of tool/branch names).
    Each downstream name is matched to a tool (AtLeaf) or, if branch_configs_by_name is provided, to a nested branch (AtBranch).
    """
    return _build_branch(tools, branch_config, branch_id, branch_configs_by_name)
