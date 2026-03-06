# Discover and load tools: flat list of Tool (tool.py + capability_context.yaml per dir).

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any, Callable

from .config_loader import ConfigLoadError, load_leaf_config
from .tool import Tool

# core/ is infrastructure, not a loadable tool
IGNORED_DIRECTORIES = frozenset(("__pycache__", ".git", ".ruff_cache", "core"))
TOOL_MODULE_NAME = "tool"


class ToolStructureError(Exception):
    """Raised when a tool directory does not match the required structure."""

    pass


def _is_tool_dir(path: Path) -> bool:
    """True if directory has tool.py and capability_context.yaml."""
    return (path / "tool.py").is_file() and (path / "capability_context.yaml").is_file()


def _find_tool_dirs(tools_root: Path) -> list[Path]:
    """Recursively find all directories that are tool dirs (tool.py + capability_context.yaml)."""
    found: list[Path] = []
    for d in tools_root.rglob("*"):
        if not d.is_dir() or d.name in IGNORED_DIRECTORIES or d.name.startswith("."):
            continue
        if _is_tool_dir(d):
            found.append(d)
    return sorted(found, key=lambda p: str(p))


def _get_schemas_and_run(module: Any) -> tuple[
    dict[str, Any], dict[str, Any], Callable[[dict[str, Any]], dict[str, Any]]
]:
    """From a tool module, get INPUT_SCHEMA, OUTPUT_SCHEMA, and run."""
    input_schema = getattr(module, "INPUT_SCHEMA", None)
    output_schema = getattr(module, "OUTPUT_SCHEMA", None)
    run = getattr(module, "run", None)
    if input_schema is None:
        raise ToolStructureError(
            f"Module {module.__name__} must define INPUT_SCHEMA (JSON Schema dict)."
        )
    if output_schema is None:
        raise ToolStructureError(
            f"Module {module.__name__} must define OUTPUT_SCHEMA (JSON Schema dict)."
        )
    if run is None or not callable(run):
        raise ToolStructureError(
            f"Module {module.__name__} must define run(input: dict) -> dict."
        )
    return input_schema, output_schema, run


def _load_one_tool(dir_path: Path, tools_root: Path, package_prefix: str) -> Tool:
    """Load a single tool from a directory (tool.py + capability_context.yaml)."""
    dir_path = dir_path.resolve()
    rel = dir_path.relative_to(tools_root)
    tool_id = str(rel).replace("\\", "/")
    try:
        config = load_leaf_config(dir_path)
    except ConfigLoadError as e:
        raise ToolStructureError(str(e)) from e
    module_name = f"{package_prefix}.{tool_id.replace('/', '.')}.{TOOL_MODULE_NAME}"
    if module_name in sys.modules:
        mod = sys.modules[module_name]
    else:
        parent_path = tools_root.parent
        if str(parent_path) not in sys.path:
            sys.path.insert(0, str(parent_path))
        mod = importlib.import_module(module_name)
    input_schema, output_schema, run_fn = _get_schemas_and_run(mod)
    format_log_invoked = getattr(mod, "format_log_invoked", None)
    format_log_result = getattr(mod, "format_log_result", None)
    if format_log_invoked is not None and not callable(format_log_invoked):
        format_log_invoked = None
    if format_log_result is not None and not callable(format_log_result):
        format_log_result = None
    config["id"] = tool_id
    return Tool(
        input_schema=input_schema,
        output_schema=output_schema,
        run=run_fn,
        config=config,
        format_log_invoked=format_log_invoked,
        format_log_result=format_log_result,
    )


def _validate_names_unique(tools: list[Tool]) -> None:
    """Raise ToolStructureError if any tool name appears more than once."""
    seen: set[str] = set()
    duplicates: list[str] = []
    for t in tools:
        name = t.config["name"]
        if name in seen:
            duplicates.append(name)
        else:
            seen.add(name)
    if duplicates:
        raise ToolStructureError(
            f"Tool names must be unique. Duplicate name(s): {sorted(set(duplicates))}."
        )


def load_tools(tools_root: Path, package_name: str = "tools") -> list[Tool]:
    """
    Discover all tool directories under tools_root (tool.py + capability_context.yaml),
    load each as a Tool, and return a flat list. Validates that tool names are unique.
    """
    tools_root = tools_root.resolve()
    if not tools_root.is_dir():
        raise ToolStructureError(f"Tools root is not a directory: {tools_root}")
    dirs = _find_tool_dirs(tools_root)
    tools = [_load_one_tool(d, tools_root, package_name) for d in dirs]
    _validate_names_unique(tools)
    return tools


def validate_tools_root(root: Path) -> None:
    """
    Validate that at least one tool directory exists under root.
    Each tool dir must have tool.py and capability_context.yaml.
    """
    root = root.resolve()
    if not root.is_dir():
        raise ToolStructureError(f"Tools root is not a directory: {root}")
    dirs = _find_tool_dirs(root)
    for d in dirs:
        try:
            load_leaf_config(d)
        except ConfigLoadError as e:
            raise ToolStructureError(str(e)) from e


def validate_tool_directory(path: Path) -> None:
    """Validate that path is a valid tool directory (tool.py + capability_context.yaml)."""
    path = path.resolve()
    if not path.is_dir():
        raise ToolStructureError(f"Not a directory: {path}")
    if not (path / "tool.py").is_file():
        raise ToolStructureError(f"Tool directory {path} must contain tool.py.")
    try:
        load_leaf_config(path)
    except ConfigLoadError as e:
        raise ToolStructureError(str(e)) from e
