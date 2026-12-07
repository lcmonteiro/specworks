"""
The harness's chat models, one per phase peer, from the top level's ``models:`` block and the ``SPECWORKS_MODEL_*`` variables; a key's value is never shown.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import httpx
from langchain_core.language_models import BaseChatModel

from specworks.core.errors import SpecworksError
from specworks.core.models import MODEL_ENV
from specworks.harness.logins import LoginStore

MODEL_KEY = "SPECWORKS_MODEL_API_KEY"
MODEL_NAME = MODEL_ENV
MODEL_BASE_URL = "SPECWORKS_MODEL_BASE_URL"
MODEL_CONFIG_KEY = "harness.model"  # the deprecated top level config's model, used when MODEL_NAME is not set and there is no models block


# @req REQ-HARNESS-010
class ModelSettingsError(SpecworksError):
    """
    A model setting is missing or empty; the message names the variable, never a value. Implements REQ-HARNESS-010.
    """

    def __init__(self, variable: str) -> None:
        if variable == MODEL_NAME:
            message = f"no model: set models.default in the config or {MODEL_NAME}"
        else:
            message = f"{variable} is not set" + (" (or run `specworks login copilot`)" if variable == MODEL_KEY else "")
        super().__init__(message)
        self.variable = variable


class ModelAliasError(ModelSettingsError):
    """
    A setting names a Claude Code alias the harness cannot resolve: no Copilot model list (``listed`` False) or no usable match in it.

    The message names the setting and the alias, never a key. Implements REQ-HARNESS-017.
    """

    def __init__(self, setting: str, alias: str, *, listed: bool) -> None:
        if listed:
            message = f"{setting} is the alias {alias}, and no usable model of the Copilot model list matches it; set a model id instead"
        else:
            message = f"{setting} is the alias {alias}, which needs a stored Copilot login to resolve (specworks login copilot); set a model id instead"
        SpecworksError.__init__(self, message)
        self.variable = setting
        self.setting = setting
        self.alias = alias
        self.listed = listed


@dataclass
class HarnessModels:
    """
    The harness's chat models: the ``default`` one (the router's, and any peer's with no model of its own), each peer's by name, and the
    deprecation warning to show before the chat opens. Implements REQ-HARNESS-010.
    """

    default: BaseChatModel
    peers: dict[str, BaseChatModel]
    warning: str | None


def models_from_env(
    names: Sequence[str],
    env: Mapping[str, str] | None = None,
    *,
    root: Path | None = None,
    store: LoginStore | None = None,
    client: httpx.Client | None = None,
) -> HarnessModels:
    """
    The chat models of ``default`` and each peer of ``names``, from the top level's config at ``root`` and ``env`` (``os.environ`` when None).

    Each model is ``phase_model``'s; with a stored login, Copilot's model list is asked once, for a missing model (its default chat model)
    and for the aliases. One chat model is built per distinct model name, on the same key or session token, base URL and headers. Raises
    ``ModelSettingsError`` for a missing key with no login, then for no model, and ``ModelAliasError`` for an alias it cannot resolve, all
    before the chat opens. Implements REQ-HARNESS-010, REQ-HARNESS-012, REQ-HARNESS-013, REQ-HARNESS-017.
    """
    raise NotImplementedError
