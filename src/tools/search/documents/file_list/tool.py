# File List: find files by glob pattern, list with metadata.

from pathlib import Path
from datetime import datetime

INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["pattern"],
    "properties": {
        "pattern": {"type": "string", "description": "Glob pattern (e.g. *.md, **/*.py)"},
        "path": {"type": "string", "description": "Optional base directory"},
    },
    "additionalProperties": False,
}

OUTPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["pattern", "success", "files"],
    "properties": {
        "pattern": {"type": "string"},
        "success": {"type": "boolean"},
        "files": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "name": {"type": "string"},
                    "size_bytes": {"type": "integer"},
                    "modified_at": {"type": "string"},
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}


def run(input: dict) -> dict:
    """List files matching pattern under path (or cwd)."""
    pattern = input.get("pattern", "")
    path_str = input.get("path")
    base = Path(path_str).resolve() if path_str else Path.cwd()
    if not base.exists() or not base.is_dir():
        return {"pattern": pattern, "success": False, "files": []}
    files: list[dict] = []
    try:
        for p in sorted(base.glob(pattern)):
            if not p.is_file():
                continue
            stat = p.stat()
            try:
                mtime = datetime.fromtimestamp(stat.st_mtime).isoformat()
            except (OSError, ValueError):
                mtime = ""
            files.append({
                "file_path": str(p),
                "name": p.name,
                "size_bytes": stat.st_size,
                "modified_at": mtime,
            })
    except OSError:
        return {"pattern": pattern, "success": False, "files": []}
    return {"pattern": pattern, "success": True, "files": files}


def format_log_invoked(input: dict) -> str:
    """One line for history when File List is invoked."""
    pattern = input.get("pattern", "")
    path = input.get("path", "")
    if path:
        return f"List files matching {pattern!r} under {path!r}."
    return f"List files matching {pattern!r}."


def format_log_result(output: dict) -> str:
    """One line for history when File List returns."""
    files = output.get("files") or []
    return f"Found {len(files)} file(s)."
