# Grep Search: search files for terms, return paths and content snippets.

import re
from pathlib import Path

INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["terms"],
    "properties": {
        "terms": {"type": "string", "description": "Comma-separated search terms"},
        "path": {"type": "string", "description": "Optional directory or file to search in"},
        "case_sensitive": {"type": "boolean", "description": "Whether matching is case-sensitive"},
    },
    "additionalProperties": False,
}

OUTPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["terms", "success", "results"],
    "properties": {
        "terms": {"type": "array", "items": {"type": "string"}},
        "success": {"type": "boolean"},
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["term", "files"],
                "properties": {
                    "term": {"type": "string"},
                    "files": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["file_path", "snippets"],
                            "properties": {
                                "file_path": {"type": "string"},
                                "snippets": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "line_number": {"type": "integer"},
                                            "content": {"type": "string"},
                                            "context_before": {"type": "string"},
                                            "context_after": {"type": "string"},
                                        },
                                        "additionalProperties": True,
                                    },
                                },
                            },
                            "additionalProperties": True,
                        },
                    },
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}

CONTEXT_LINES = 1


def _search_file(
    file_path: Path,
    term: str,
    case_sensitive: bool,
) -> list[dict]:
    """Search a single file for term; return list of snippet dicts."""
    snippets: list[dict] = []
    try:
        text = file_path.read_text(errors="replace")
    except OSError:
        return snippets
    flags = 0 if case_sensitive else re.IGNORECASE
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.search(re.escape(term), line, flags):
            line_no = i + 1
            context_before = lines[i - CONTEXT_LINES] if i >= CONTEXT_LINES else ""
            context_after = lines[i + CONTEXT_LINES] if i + CONTEXT_LINES < len(lines) else ""
            snippets.append({
                "line_number": line_no,
                "content": line,
                "context_before": context_before,
                "context_after": context_after,
            })
    return snippets


def _grep_path(base: Path, term: str, case_sensitive: bool) -> list[dict]:
    """Grep under base (file or directory) for term; return list of {file_path, snippets}."""
    file_results: list[dict] = []
    if base.is_file():
        paths = [base]
    elif base.is_dir():
        paths = [p for p in base.rglob("*") if p.is_file()]
    else:
        return file_results
    for p in paths:
        try:
            snippets = _search_file(p, term, case_sensitive)
            if snippets:
                file_results.append({
                    "file_path": str(p),
                    "snippets": snippets,
                })
        except (OSError, UnicodeDecodeError):
            continue
    return file_results


def run(input: dict) -> dict:
    """Execute grep search. Input must match INPUT_SCHEMA; output matches OUTPUT_SCHEMA."""
    terms_str = input.get("terms", "")
    terms = [t.strip() for t in terms_str.split(",") if t.strip()]
    path_str = input.get("path")
    case_sensitive = input.get("case_sensitive", False)
    base = Path(path_str).resolve() if path_str else Path.cwd()
    if not base.exists():
        return {
            "terms": terms,
            "success": False,
            "results": [{"term": t, "files": []} for t in terms],
        }
    results = []
    for term in terms:
        files = _grep_path(base, term, case_sensitive)
        results.append({"term": term, "files": files})
    return {
        "terms": terms,
        "success": True,
        "results": results,
    }


def format_log_invoked(input: dict) -> str:
    """One line for history when Grep Search is invoked."""
    terms = input.get("terms", "")
    path = input.get("path", "")
    if path:
        return f"Grep search for {terms!r} under {path!r}."
    return f"Grep search for {terms!r}."


def format_log_result(output: dict) -> str:
    """One line for history when Grep Search returns."""
    results = output.get("results") or []
    total_files = set()
    total_snippets = 0
    for r in results:
        for f in r.get("files") or []:
            total_files.add(f.get("file_path", ""))
            total_snippets += len(f.get("snippets") or [])
    return f"Found {len(total_files)} file(s), {total_snippets} snippet(s)."
