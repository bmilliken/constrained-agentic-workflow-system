# Search tools: email and documents (flat list of tools); Search branch context for routing/prompts.

from pathlib import Path

from ..core import load_branch_config, load_tools

_SEARCH_DIR = Path(__file__).resolve().parent


def get_tools():
    """
    Load all tools under the tools root (discovers tool.py + capability_context.yaml).
    Returns a flat list of Tool instances.
    """
    tools_root = _SEARCH_DIR.parent
    package_name = __package__.rsplit(".", 1)[0] if __package__ else "tools"
    return load_tools(tools_root, package_name=package_name)


def get_search_branch_config():
    """
    Load branch_context.yaml for the Search tool (name, description, downstream).
    Use for prompts and logbook when referring to the Search branch.
    """
    return load_branch_config(_SEARCH_DIR)


__all__ = ["get_tools", "get_search_branch_config"]
