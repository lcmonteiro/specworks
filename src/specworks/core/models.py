"""
A phase's model: from the top level's ``models:`` block, ``SPECWORKS_MODEL_MODEL`` and the deprecated ``harness.model``.

Needs no provider and imports nothing of the harness, so ``specworks model`` stays light; the harness resolves aliases itself.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from specworks.core.config import Config

MODEL_ENV = "SPECWORKS_MODEL_MODEL"  # the environment's model, used when the config's models block names none
CLAUDE_ALIASES = ("sonnet", "opus", "haiku")  # the models Claude Code's subagent tool takes by name
HARNESS_MODEL_DEPRECATED = "harness.model is deprecated: set models.default instead (specworks config set models.default <model>)"


def claude_alias(model: str | None) -> str | None:
    """
    The Claude Code alias of ``model``: the model itself when it is one of ``CLAUDE_ALIASES``, else None. Implements REQ-PROJ-037.
    """
    raise NotImplementedError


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


def phase_model(config: Config, phase: str, env: Mapping[str, str] | None = None) -> PhaseModel:
    """
    The model of ``phase`` from the top level's ``config`` and ``env`` (``os.environ`` when None).

    The order is ``models.<phase>``, ``models.default``, ``SPECWORKS_MODEL_MODEL`` (set and not empty), then
    ``harness.model`` only when the config has no ``models:`` block. Raises ``ConfigError`` naming ``MODEL_KEYS``
    for a phase that is not one of them. Implements REQ-PROJ-037.
    """
    return PhaseModel(phase, None, None, None, None)  # stub: not implemented yet (the code half of implement)
