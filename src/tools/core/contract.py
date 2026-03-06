# Contract types: ToolDefined, PlanDefined, Contract; JSON Schema merge.

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# JSON Schema is a dict; tool input/output shapes are described by these schemas.
JSONSchema = dict[str, Any]


@dataclass(frozen=True)
class ToolDefined:
    """Fixed input/output shape for a tool. Immutable so we can extend without mutating parent."""

    input_schema: JSONSchema
    output_schema: JSONSchema


@dataclass
class PlanDefined:
    """Requirements for a step (e.g. required_findings). Filled per step at runtime;
    may be extended when building contract down the hierarchy."""

    requirements: list[str] = field(default_factory=list)


@dataclass
class Contract:
    """Contract for a tool: tool_defined (schema) and plan_defined (requirements).
    Extend via extend(), do not mutate."""

    tool_defined: ToolDefined
    plan_defined: PlanDefined

    @classmethod
    def base(cls) -> Contract:
        """Minimal contract every tool must satisfy. Seed when the root tool has no parent."""
        return cls(
            tool_defined=ToolDefined(
                input_schema={},
                output_schema={
                    "type": "object",
                    "required": ["success"],
                    "properties": {"success": {"type": "boolean"}},
                    "additionalProperties": True,
                },
            ),
            plan_defined=PlanDefined(requirements=[]),
        )

    def extend(
        self,
        tool_defined_delta: ToolDefined | None = None,
        plan_defined_delta: PlanDefined | None = None,
    ) -> Contract:
        """Return a new Contract with this one merged with the deltas. Does not mutate self."""
        new_tool_defined = self.tool_defined
        if tool_defined_delta is not None:
            # Input schema is unique per tool: use this level's delta only (no merge).
            # Empty delta keeps parent's.
            new_input = (
                dict(tool_defined_delta.input_schema)
                if tool_defined_delta.input_schema
                else dict(self.tool_defined.input_schema)
            )
            new_output = _merge_json_schema(
                self.tool_defined.output_schema,
                tool_defined_delta.output_schema,
            )
            new_tool_defined = ToolDefined(
                input_schema=new_input,
                output_schema=new_output,
            )

        new_requirements = list(self.plan_defined.requirements)
        if plan_defined_delta is not None:
            new_requirements = new_requirements + list(plan_defined_delta.requirements)
        new_plan_defined = PlanDefined(requirements=new_requirements)

        return Contract(tool_defined=new_tool_defined, plan_defined=new_plan_defined)


def _merge_json_schema(base: JSONSchema, fragment: JSONSchema) -> JSONSchema:
    """Merge fragment into base using allOf so the result is valid JSON Schema."""
    if not fragment:
        return dict(base)
    if not base:
        return dict(fragment)
    return {
        "allOf": [dict(base), dict(fragment)],
    }
