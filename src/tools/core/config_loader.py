# Load and validate tool config YAML (capability_context.yaml, branch_context.yaml).

from __future__ import annotations

from pathlib import Path

import yaml


class ConfigLoadError(Exception):
    """Raised when a config file is missing or invalid."""

    pass


CONFIG_FILE = "capability_context.yaml"
REQUIRED_KEYS = ("name", "description", "usage_notes", "when_to_use")

BRANCH_CONTEXT_FILE = "branch_context.yaml"
REQUIRED_BRANCH_KEYS = ("name", "description")


def load_leaf_config(path: Path) -> dict:
    """
    Load capability_context.yaml from the given directory.
    Requires name, description, usage_notes, when_to_use. Optional: examples.
    Raises ConfigLoadError if file missing or required keys missing.
    """
    config_path = path / CONFIG_FILE
    if not config_path.is_file():
        raise ConfigLoadError(
            f"Tool directory {path} must contain {CONFIG_FILE}."
        )
    raw = yaml.safe_load(config_path.read_text())
    if not isinstance(raw, dict):
        raise ConfigLoadError(
            f"{config_path} must be a YAML object (key-value)."
        )
    missing = [k for k in REQUIRED_KEYS if not raw.get(k)]
    if missing:
        raise ConfigLoadError(
            f"{config_path} must contain: {list(REQUIRED_KEYS)}. Missing: {missing}."
        )
    return raw


def load_branch_config(path: Path) -> dict:
    """
    Load branch_context.yaml from the given directory.
    Requires name, description. Optional: upstream, downstream (e.g. list of child tool names).
    Raises ConfigLoadError if file missing or required keys missing.
    """
    config_path = path / BRANCH_CONTEXT_FILE
    if not config_path.is_file():
        raise ConfigLoadError(
            f"Branch directory {path} must contain {BRANCH_CONTEXT_FILE}."
        )
    raw = yaml.safe_load(config_path.read_text())
    if not isinstance(raw, dict):
        raise ConfigLoadError(
            f"{config_path} must be a YAML object (key-value)."
        )
    missing = [k for k in REQUIRED_BRANCH_KEYS if not raw.get(k)]
    if missing:
        raise ConfigLoadError(
            f"{config_path} must contain: {list(REQUIRED_BRANCH_KEYS)}. Missing: {missing}."
        )
    return raw
