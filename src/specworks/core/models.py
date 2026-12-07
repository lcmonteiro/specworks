"""
A phase's model: from the top level's ``models:`` block, ``SPECWORKS_MODEL_MODEL`` and the deprecated ``harness.model``.

Needs no provider and imports nothing of the harness, so ``specworks model`` stays light; the harness resolves aliases itself.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

from specworks.core.config import MODEL_KEYS, Config
from specworks.core.errors import ConfigError

MODEL_ENV = "SPECWORKS_MODEL_MODEL"  # the environment's model, used when the config's models block names none
CLAUDE_ALIASES = ("sonnet", "opus", "haiku")  # the models Claude Code's subagent tool takes by name
HARNESS_MODEL_DEPRECATED = "harness.model is deprecated: set models.default instead (specworks config set models.default <model>)"


# @req REQ-PROJ-037
def claude_alias(model: str | None) -> str | None:
    """
    The Claude Code alias of ``model``: the model itself when it is one of ``CLAUDE_ALIASES``, else None. Implements REQ-PROJ-037.
    """
    return model if model in CLAUDE_ALIASES else None


@dataclass(frozen=True)
class PhaseModel:
    """
    The model of a phase key, where it came from and its Claude Code alias. Implements REQ-PROJ-037.
    """

    phase: str
    model: str | None  # None when no setting names one
    source: str | None  # models.<phase>, models.default, SPECWORKS_MODEL_MODEL or harness.model; None with no model
    claude: str | None  # the Claude Code alias (claude_alias), or None
    warning: str | None  # HARNESS_MODEL_DEPRECATED when the config has a harness block, else None


# @req REQ-PROJ-037
def phase_model(config: Config, phase: str, env: Mapping[str, str] | None = None) -> PhaseModel:
    """
    The model of ``phase`` from the top level's ``config`` and ``env`` (``os.environ`` when None).

    The order is ``models.<phase>``, ``models.default``, ``SPECWORKS_MODEL_MODEL`` (set and not empty), then
    ``harness.model`` only when the config has no ``models:`` block. Raises ``ConfigError`` naming ``MODEL_KEYS``
    for a phase that is not one of them. Implements REQ-PROJ-037.
    """
    if phase not in MODEL_KEYS:
        raise ConfigError(f"unknown phase '{phase}'; use one of: {', '.join(MODEL_KEYS)}")
    env = os.environ if env is None else env
    models = config.models or {}
    # The deprecation is said whenever the block is there, even when models: makes it ignored.
    warning = HARNESS_MODEL_DEPRECATED if config.harness is not None else None
    found: tuple[str, str] | None = None
    if phase in models:
        found = models[phase], f"models.{phase}"
    elif "default" in models:
        found = models["default"], "models.default"
    elif variable := env.get(MODEL_ENV, "").strip():
        found = variable, MODEL_ENV
    elif config.models is None and config.harness is not None and config.harness.model:
        found = config.harness.model, "harness.model"
    if found is None:
        return PhaseModel(phase, None, None, None, warning)
    model, source = found
    return PhaseModel(phase, model, source, claude_alias(model), warning)
