# File Read: read entire file content with optional line limit.

from pathlib import Path

INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["file_path"],
    "properties": {
        "file_path": {"type": "string", "description": "Path to the file"},
        "max_lines": {"type": "integer", "description": "Optional maximum lines to return (truncate after)"},
    },
    "additionalProperties": False,
}

OUTPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["file_path", "success", "content", "truncated", "total_lines"],
    "properties": {
        "file_path": {"type": "string"},
        "success": {"type": "boolean"},
        "content": {"type": "string"},
        "truncated": {"type": "boolean"},
        "total_lines": {"type": "integer"},
    },
    "additionalProperties": True,
}


def run(input: dict) -> dict:
    """Read file content; optionally truncate after max_lines."""
    file_path = Path(input["file_path"]).resolve()
    max_lines = input.get("max_lines")
    try:
        text = file_path.read_text(errors="replace")
    except OSError:
        return {
            "file_path": str(file_path),
            "success": False,
            "content": "",
            "truncated": False,
            "total_lines": 0,
        }
    lines = text.splitlines()
    total = len(lines)
    truncated = False
    if max_lines is not None and max_lines >= 0 and total > max_lines:
        lines = lines[:max_lines]
        truncated = True
    content = "\n".join(lines)
    return {
        "file_path": str(file_path),
        "success": True,
        "content": content,
        "truncated": truncated,
        "total_lines": total,
    }


def format_log_invoked(input: dict) -> str:
    """One line for history when File Read is invoked."""
    path = input.get("file_path", "")
    max_lines = input.get("max_lines")
    if max_lines is not None:
        return f"Read {path!r} (max {max_lines} lines)."
    return f"Read {path!r}."


def format_log_result(output: dict) -> str:
    """One line for history when File Read returns."""
    if output.get("success"):
        total = output.get("total_lines", 0)
        truncated = output.get("truncated", False)
        if truncated:
            return f"Returned {total} line(s) (truncated)."
        return f"Returned {total} line(s)."
    return "Failed to read file."
