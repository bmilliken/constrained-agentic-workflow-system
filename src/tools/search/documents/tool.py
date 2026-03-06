# Documents search: own input/output schema and run. No hierarchy; no subclass.

INPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["query"],
    "properties": {
        "query": {"type": "string"},
    },
    "additionalProperties": False,
}

OUTPUT_SCHEMA: dict = {
    "type": "object",
    "required": ["query", "success", "findings"],
    "properties": {
        "query": {"type": "string"},
        "success": {"type": "boolean"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["file_path", "note_name", "matches"],
                "properties": {
                    "file_path": {"type": "string"},
                    "note_name": {"type": "string"},
                    "matches": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "term": {"type": "string"},
                                "snippet": {"type": "string"},
                                "line_numbers": {"type": "array", "items": {"type": "integer"}},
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


def run(input: dict) -> dict:
    """Execute documents search. Input must match INPUT_SCHEMA; output matches OUTPUT_SCHEMA."""
    # Stub: real implementation would call documents search backend
    query = input.get("query", "")
    return {"query": query, "success": True, "findings": []}
