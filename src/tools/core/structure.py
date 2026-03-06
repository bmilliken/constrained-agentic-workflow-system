# Enforce standard tool directory structure and load tool tree from file paths.

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .tool import ToolObject

REQUIRED_FILES = ("CAPABILITY.md", "ON_FAILURE.md", "tool.py")
# core/ is infrastructure (base ToolObject, contract, structure), not a loadable tool
IGNORED_DIRECTORIES = frozenset(("__pycache__", ".git", ".ruff_cache", "core"))
TOOL_MODULE_NAME = "tool"


class ToolStructureError(Exception):
    """Raised when a tool directory does not match the required structure."""

    pass


def validate_tool_directory(path: Path) -> None:
    """
    Validate that the directory at path is a valid tool directory and that all
    subdirectories (sub-tools) are valid tool directories.

    Required structure per tool directory:
      - CAPABILITY.md
      - ON_FAILURE.md
      - tool.py
      - sub_tool_dir/   (zero or more; each must satisfy the same structure)
      - sub_tool_dir/
      - ...

    Raises ToolStructureError if any requirement is missing.
    """
    path = path.resolve()
    if not path.is_dir():
        raise ToolStructureError(f"Not a directory: {path}")

    missing = [f for f in REQUIRED_FILES if not (path / f).is_file()]
    if missing:
        raise ToolStructureError(
            f"Tool directory {path} is missing required files: {sorted(missing)}. "
            f"Required: {list(REQUIRED_FILES)}."
        )

    for child in path.iterdir():
        if not child.is_dir():
            continue
        if child.name in IGNORED_DIRECTORIES:
            continue
        validate_tool_directory(child)


def validate_tools_root(root: Path) -> None:
    """
    Validate every top-level tool under root (e.g. src/tools). Each direct
    subdirectory that looks like a tool (has tool.py) must satisfy the full
    structure; subdirectories of those are validated recursively.
    """
    root = root.resolve()
    if not root.is_dir():
        raise ToolStructureError(f"Tools root is not a directory: {root}")

    for item in root.iterdir():
        if not item.is_dir() or item.name.startswith(".") or item.name in IGNORED_DIRECTORIES:
            continue
        # Only directories with all required files are tool trees (e.g. search/); skip core/, etc.
        if all((item / f).is_file() for f in REQUIRED_FILES):
            validate_tool_directory(item)


def _tool_subdirs(dir_path: Path) -> list[Path]:
    """Return subdirectories that are tool directories (have tool.py)."""
    return [
        d
        for d in dir_path.iterdir()
        if d.is_dir()
        and d.name not in IGNORED_DIRECTORIES
        and not d.name.startswith(".")
        and (d / "tool.py").is_file()
    ]


def _module_name_for_dir(dir_path: Path, tools_root: Path) -> str:
    """Compute the Python module name for a tool directory (e.g. tools.search.email.tool)."""
    rel = dir_path.relative_to(tools_root)
    parts = rel.parts + (TOOL_MODULE_NAME,)
    return ".".join(parts)


def _get_tool_class_and_meta(module) -> tuple[type, str, str]:
    """From a loaded tool module, get the ToolObject subclass and NAME, DESCRIPTION."""
    from .tool import ToolObject

    tool_class = None
    for name, obj in vars(module).items():
        if (
            isinstance(obj, type)
            and issubclass(obj, ToolObject)
            and obj is not ToolObject
            and getattr(obj, "__module__", "") == module.__name__
        ):
            tool_class = obj
            break
    if tool_class is None:
        raise ToolStructureError(
            f"Module {module.__name__} must define exactly one ToolObject subclass in that module."
        )
    name = getattr(module, "NAME", None)
    if name is None:
        raise ToolStructureError(f"Module {module.__name__} must define NAME (str).")
    description = getattr(module, "DESCRIPTION", "")
    return tool_class, name, description


def _load_tool_from_dir(
    dir_path: Path, tools_root: Path, package_prefix: str
) -> ToolObject:
    """Load one tool from a directory: infer paths, parent/children from structure;
    create instance."""

    dir_path = dir_path.resolve()
    rel = dir_path.relative_to(tools_root)
    tool_id = str(rel).replace("\\", "/")
    capability_md_path = str(dir_path / "CAPABILITY.md")
    on_failure_md_path = str(dir_path / "ON_FAILURE.md")

    child_dirs = _tool_subdirs(dir_path)
    child_instances = [
        _load_tool_from_dir(d, tools_root, package_prefix)
        for d in sorted(child_dirs, key=lambda p: p.name)
    ]

    # Module name e.g. tools.search.email.tool or src.tools.search.email.tool
    module_name = f"{package_prefix}.{tool_id.replace('/', '.')}.{TOOL_MODULE_NAME}"
    if module_name in sys.modules:
        mod = sys.modules[module_name]
    else:
        # Ensure package root (parent of tools dir) is on path for imports
        parent_path = tools_root.parent
        if str(parent_path) not in sys.path:
            sys.path.insert(0, str(parent_path))
        mod = importlib.import_module(module_name)
    tool_class, name, description = _get_tool_class_and_meta(mod)
    instance = tool_class(
        id=tool_id,
        name=name,
        description=description,
        capability_md_path=capability_md_path,
        on_failure_md_path=on_failure_md_path,
        children=child_instances,
    )
    return instance


def load_tool_tree(tools_root: Path, package_name: str = "tools") -> list[ToolObject]:
    """
    Load all tool trees from the tools root. Validates structure, then discovers each
    top-level tool directory, loads its tool.py and sub-tools from file paths, infers
    id, CAPABILITY.md path, ON_FAILURE.md path, and parent/children from the directory
    structure. Returns one root ToolObject per top-level tool directory.
    """

    tools_root = tools_root.resolve()
    validate_tools_root(tools_root)
    roots: list[ToolObject] = []
    for item in sorted(tools_root.iterdir(), key=lambda p: p.name):
        if not item.is_dir() or item.name.startswith(".") or item.name in IGNORED_DIRECTORIES:
            continue
        if all((item / f).is_file() for f in REQUIRED_FILES):
            root = _load_tool_from_dir(item, tools_root, package_name)
            roots.append(root)
    return roots
