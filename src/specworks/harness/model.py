"""
The harness's chat models, one per phase peer, from the top level's ``models:`` block and the ``SPECWORKS_MODEL_*`` variables; a key's value is never shown.
"""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import httpx
from langchain_core.language_models import BaseChatModel

from specworks.core.config import CONFIG_FILE, WORKFLOW_DIR, Config, is_config_file, load_config
from specworks.core.errors import SpecworksError
from specworks.core.models import CLAUDE_ALIASES, MODEL_ENV, PhaseModel, phase_model
from specworks.harness.copilot import EDITOR_HEADERS, CopilotSession, default_model_of, resolve_alias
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


# @req REQ-HARNESS-017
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


# @req REQ-HARNESS-010
# @req REQ-HARNESS-012
# @req REQ-HARNESS-013
# @req REQ-HARNESS-017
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
    env = os.environ if env is None else env
    explicit_key = bool(env.get(MODEL_KEY, "").strip())
    # An explicit key wins: the stored logins are then neither read nor used.
    login = None if explicit_key else (LoginStore() if store is None else store).find(root)
    if not explicit_key and login is None:
        raise ModelSettingsError(MODEL_KEY)
    config = _top_config(root)
    # default first, then the peers in order: the order an error names the first setting it cannot use.
    found = {name: phase_model(config, name, env) for name in ("default", *names)}
    if login is None:
        if any(each.model is None for each in found.values()):
            raise ModelSettingsError(MODEL_NAME)
        for each in found.values():
            if each.model in CLAUDE_ALIASES:
                raise ModelAliasError(_setting(each), str(each.model), listed=False)
    from langchain_openai import ChatOpenAI  # here, so building the model is the only place that needs it
    from pydantic import SecretStr

    base_url = env.get(MODEL_BASE_URL) or None
    if login is None:
        # The key is a SecretStr, so the model's repr and its errors never show it.
        key = SecretStr(env[MODEL_KEY])
        resolved = {name: str(each.model) for name, each in found.items()}
        chats: dict[str, BaseChatModel] = {model: ChatOpenAI(model=model, api_key=key, base_url=base_url) for model in set(resolved.values())}
    else:
        session = CopilotSession(login, client=client)
        session.token()  # the first exchange gives the API base, and fails now, not mid-chat, for a login GitHub no longer accepts
        resolved = _resolve_listed(session, found)
        chats = {
            model: ChatOpenAI(model=model, api_key=session.token, base_url=base_url or session.api_base, default_headers=EDITOR_HEADERS)
            for model in set(resolved.values())
        }
    return HarnessModels(
        default=chats[resolved["default"]],
        peers={name: chats[resolved[name]] for name in names},
        warning=found["default"].warning,
    )


def _top_config(root: Path | None) -> Config:
    """
    The config at ``root`` (the top level's), or an empty one when there is no root or no config: then only the environment names a model.
    """
    if root is None or not is_config_file(root / WORKFLOW_DIR / CONFIG_FILE):
        return Config(root=root or Path.cwd())
    return load_config(root)


def _setting(found: PhaseModel) -> str:
    """
    The setting a model came from, as an error names it.
    """
    return found.source or f"models.{found.phase}"


# @req REQ-HARNESS-013
# @req REQ-HARNESS-017
def _resolve_listed(session: CopilotSession, found: Mapping[str, PhaseModel]) -> dict[str, str]:
    """
    Each phase's model name with a Copilot login: Copilot's default chat model for a phase no setting names, an alias resolved from the
    model list, any other model as it is written. The list is asked once, and only when a phase needs it.
    """
    needs_list = any(each.model is None or each.model in CLAUDE_ALIASES for each in found.values())
    entries = (session.models() or []) if needs_list else []
    resolved = {}
    for name, each in found.items():
        if each.model is None:
            model = default_model_of(entries)
            if model is None:
                raise ModelSettingsError(MODEL_NAME)
        elif each.model in CLAUDE_ALIASES:
            model = resolve_alias(each.model, entries)
            if model is None:
                raise ModelAliasError(_setting(each), each.model, listed=True)
        else:
            model = each.model
        resolved[name] = model
    return resolved
