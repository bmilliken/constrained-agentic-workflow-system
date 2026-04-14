# Search tools: email and documents (flat list of tools); Search branch context for routing/prompts.

from pathlib import Path

from ..core import load_branch_config, load_tools

_SEARCH_DIR = Path(__file__).resolve().parent
_TOOLS_ROOT = _SEARCH_DIR.parent


def get_tools():
    """
    Load all tools under the tools root (discovers tool.py + capability_context.yaml).
    Returns a flat list of Tool instances.
    """
    package_name = __package__.rsplit(".", 1)[0] if __package__ else "tools"
    return load_tools(_TOOLS_ROOT, package_name=package_name)


def get_search_branch_config():
    """
    Load branch_context.yaml for the Search tool (name, description, downstream).
    Use for prompts and logbook when referring to the Search branch.
    """
    return load_branch_config(_SEARCH_DIR)


def get_all_branch_configs():
    """
    Discover all branch_context.yaml under the search dir and return
    name -> (branch_id, config). branch_id is the path relative to tools root (e.g. "search", "search/documents").
    Use when building the router tree so nested branches (e.g. Documents Search) resolve.
    """
    result = {}
    for path in _SEARCH_DIR.rglob("*"):
        if not path.is_dir():
            continue
        branch_file = path / "branch_context.yaml"
        if not branch_file.is_file():
            continue
        try:
            config = load_branch_config(path)
        except Exception:
            continue
        name = config.get("name")
        if not name:
            continue
        rel = path.relative_to(_TOOLS_ROOT)
        branch_id = str(rel).replace("\\", "/")
        result[name] = (branch_id, config)
    return result


__all__ = ["get_tools", "get_search_branch_config", "get_all_branch_configs"]
