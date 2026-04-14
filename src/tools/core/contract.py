# Contract: what must be completed for a step.

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Contract:
    """What must be completed for this step. Verification checks tool output against requirements."""

    requirements: list[str] = field(default_factory=list)
