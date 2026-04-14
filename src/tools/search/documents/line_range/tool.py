# Line Range: extract lines X through Y from a file.

from pathlib import Path

INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["file_path", "start_line", "end_line"],
    "properties": {
        "file_path": {"type": "string", "description": "Path to the file"},
        "start_line": {"type": "integer", "description": "First line to include (1-indexed)"},
        "end_line": {"type": "integer", "description": "Last line to include (1-indexed)"},
    },
    "additionalProperties": False,
}

OUTPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["file_path", "start_line", "end_line", "success", "lines", "total_lines_in_file"],
    "properties": {
        "file_path": {"type": "string"},
        "start_line": {"type": "integer"},
        "end_line": {"type": "integer"},
        "success": {"type": "boolean"},
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "line_number": {"type": "integer"},
                    "content": {"type": "string"},
                },
                "additionalProperties": True,
            },
        },
        "total_lines_in_file": {"type": "integer"},
    },
    "additionalProperties": True,
}


def run(input: dict) -> dict:
    """Extract lines start_line through end_line from file_path. Lines are 1-indexed."""
    file_path = Path(input["file_path"]).resolve()
    start = int(input["start_line"])
    end = int(input["end_line"])
    if start < 1 or end < 1 or start > end:
        return {
            "file_path": str(file_path),
            "start_line": start,
            "end_line": end,
            "success": False,
            "lines": [],
            "total_lines_in_file": 0,
        }
    try:
        text = file_path.read_text(errors="replace")
    except OSError:
        return {
            "file_path": str(file_path),
            "start_line": start,
            "end_line": end,
            "success": False,
            "lines": [],
            "total_lines_in_file": 0,
        }
    all_lines = text.splitlines()
    total = len(all_lines)
    # 1-indexed: start_line 1 -> index 0, end_line 3 -> index 2
    i_start = max(0, start - 1)
    i_end = min(total, end)
    selected = all_lines[i_start:i_end]
    lines = [
        {"line_number": i_start + 1 + j, "content": line}
        for j, line in enumerate(selected)
    ]
    return {
        "file_path": str(file_path),
        "start_line": start,
        "end_line": end,
        "success": True,
        "lines": lines,
        "total_lines_in_file": total,
    }


def format_log_invoked(input: dict) -> str:
    """One line for history when Line Range is invoked."""
    path = input.get("file_path", "")
    start = input.get("start_line", 0)
    end = input.get("end_line", 0)
    return f"Extract lines {start}-{end} from {path!r}."


def format_log_result(output: dict) -> str:
    """One line for history when Line Range returns."""
    if output.get("success"):
        n = len(output.get("lines") or [])
        return f"Returned {n} line(s)."
    return "Failed to read file."
