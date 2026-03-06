# Search tools: email and documents (flat list of tools).

from pathlib import Path

from ..core import load_tools


def get_tools():
    """
    Load all tools under the tools root (discovers tool.py + capability_context.yaml).
    Returns a flat list of Tool instances.
    """
    tools_root = Path(__file__).resolve().parent.parent
    package_name = __package__.rsplit(".", 1)[0] if __package__ else "tools"
    return load_tools(tools_root, package_name=package_name)


__all__ = ["get_tools"]
