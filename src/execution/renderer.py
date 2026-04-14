# Prompt renderer: Jinja templates for branch and leaf with contract as goal.

from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

from tools.core.contract import Contract

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def render_findings(tool_name: str, blob: str, contract: Contract) -> dict[str, str]:
    """
    Render per-requirement findings from tool output (blob as JSON string) and contract.
    Called once per requirement; returns requirement -> summary string for merge into parent scope.
    """
    env = Environment(
        loader=FileSystemLoader(str(PROMPTS_DIR)),
        autoescape=False,
    )
    template = env.get_template("log_findings.j2")
    result: dict[str, str] = {}
    for req in contract.requirements:
        summary = template.render(
            tool_name=tool_name,
            blob=blob,
            requirement=req,
        ).strip()
        result[req] = summary
    return result


def format_findings_for_log(findings_dict: dict[str, str]) -> str:
    """Format per-requirement findings dict as one string for leaf_exit log entry."""
    if not findings_dict:
        return "No requirements."
    return "\n".join(f"For {req}: {s}" for req, s in findings_dict.items())


def _format_goal(contract: Contract) -> str:
    """Format contract requirements as goal text for prompts."""
    if not contract.requirements:
        return "Complete this step."
    return "\n".join(f"- {r}" for r in contract.requirements)


def render_branch(
    tool_name: str,
    children: list[dict[str, str]],
    contract: Contract,
    history: str = "",
) -> str:
    """
    Render the branch prompt (choose which sub-tool to enter).
    children: list of {id, name, description}. history: logbook.recent(n).
    """
    env = Environment(
        loader=FileSystemLoader(str(PROMPTS_DIR)),
        autoescape=False,
    )
    template = env.get_template("branch.j2")
    goal = _format_goal(contract)
    return template.render(
        tool_name=tool_name,
        children=children,
        goal=goal,
        history=history.strip(),
    ).strip()


def _input_fields_from_schema(schema: dict[str, Any]) -> list[dict[str, str]]:
    """Derive input_fields from JSON Schema: name and type only (no description)."""
    fields: list[dict[str, str]] = []
    props = schema.get("properties") or {}
    for name, prop in props.items():
        if not isinstance(prop, dict):
            continue
        typ = prop.get("type", "string")
        fields.append({"name": name, "type": typ, "description": ""})
    return fields


def render_leaf(
    tool_name: str,
    task_description: str,
    input_schema: dict[str, Any],
    contract: Contract,
    history: str = "",
    parameters: list[dict[str, str]] | None = None,
    input_guidance: str = "",
) -> str:
    """
    Render the leaf prompt (invoke with parameters).
    task_description: one short line (what the tool does), not output format.
    parameters: optional list of {name, type, description} from capability_context.
    input_guidance: optional "good vs bad" guidance for the input (e.g. query quality).
    """
    env = Environment(
        loader=FileSystemLoader(str(PROMPTS_DIR)),
        autoescape=False,
    )
    template = env.get_template("leaf.j2")
    goal = _format_goal(contract)
    if parameters:
        input_fields = [
            {
                "name": p.get("name", ""),
                "type": p.get("type", "string"),
                "description": p.get("description", ""),
            }
            for p in parameters
        ]
    else:
        input_fields = _input_fields_from_schema(input_schema)
    return template.render(
        tool_name=tool_name,
        task_description=task_description.strip(),
        input_fields=input_fields,
        input_guidance=input_guidance.strip(),
        goal=goal,
        history=history.strip(),
    ).strip()


def render_failure(
    tool_name: str,
    failed_step: str,
    error_message: str = "",
    history: str = "",
) -> str:
    """
    Render the failure prompt (choose recovery: go back | try again | ask user).
    history: logbook.recent(n).
    """
    env = Environment(
        loader=FileSystemLoader(str(PROMPTS_DIR)),
        autoescape=False,
    )
    template = env.get_template("failure.j2")
    return template.render(
        tool_name=tool_name,
        failed_step=failed_step,
        error_message=error_message.strip(),
        history=history.strip(),
    ).strip()
