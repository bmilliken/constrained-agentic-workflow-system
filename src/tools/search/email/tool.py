# Email search: own input/output schema and run. No hierarchy; no subclass.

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
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "term": {"type": "string"},
                    "snippet": {"type": "string"},
                    "email_name": {"type": "string"},
                    "timestamp": {"type": "string"},
                    "sender": {"type": "string"},
                },
                "additionalProperties": True,
            },
        },
    },
    "additionalProperties": True,
}


def run(input: dict) -> dict:
    """Execute email search. Input must match INPUT_SCHEMA; output matches OUTPUT_SCHEMA."""
    # Stub: real implementation would call email search backend
    _ = input.get("query", "")
    return {"findings": []}
