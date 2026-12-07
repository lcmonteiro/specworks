"""
The Claude Code aliases (sonnet, opus, haiku) resolved from Copilot's model list, once, before the session starts (REQ-HARNESS-017).
"""

import httpx
import pytest

from specworks.harness import ModelAliasError, ModelSettingsError, models_from_env
from specworks.harness.copilot import resolve_alias
from specworks.harness.logins import Login, LoginStore
from specworks.harness.model import MODEL_KEY, MODEL_NAME
from specworks.harness.peers import PEERS
from support.config_set import make_project
from support.copilot import Clock, FakeGitHub
from support.models import set_blocks

OAUTH = "gho_secret"
KEY = "sk-secret"
NAMES = [cls.name for cls in PEERS]


def picker(model_id, category="versatile", shown=True, policy="enabled", preview=False):
    """
    A model list entry the picker shows (or not), with its category, policy state and preview flag.
    """
    return {"id": model_id, "model_picker_enabled": shown, "model_picker_category": category, "preview": preview, "policy": {"state": policy}}


USABLE = [picker("gpt-4.1"), picker("claude-sonnet-4"), picker("claude-sonnet-4.5"), picker("claude-opus-4.1")]


class CopilotLogin:
    """
    A stored Copilot login on a fake GitHub whose model list is ``entries``, and a project root.
    """

    def __init__(self, tmp_path, entries=None, *, models=None, status=200, root=None):
        clock = Clock()
        self.github = FakeGitHub(now=clock.time, valid={OAUTH}, models={"data": entries} if models is None else models, models_status=status)
        self.store = LoginStore(tmp_path / "config")
        self.store.save("global", None, Login(OAUTH))
        self.root = root if root is not None else set_blocks(tmp_path / "project")

    def models(self, env=None):
        return models_from_env(NAMES, {} if env is None else env, root=self.root, store=self.store, client=self.github.client())

    def tokens(self):
        return [OAUTH, *self.github.sessions.get(OAUTH, [])]


def model_of(models, name):
    return models.peers.get(name, models.default)


def every(models):
    return [models.default, *(model_of(models, name) for name in NAMES)]


# @ac AC-HARNESS-017.1
def test_ac_harness_017_1_an_alias_resolved(tmp_path):
    login = CopilotLogin(tmp_path, USABLE)
    set_blocks(login.root, "models: {test: sonnet}\n")
    models = login.models()
    assert model_of(models, "test").model_name == "claude-sonnet-4.5"


# @ac AC-HARNESS-017.1
@pytest.mark.parametrize(
    "alias, ids, chosen",
    [
        ("sonnet", ["gpt-4.1", "claude-sonnet-4", "claude-sonnet-4.5", "claude-opus-4.1"], "claude-sonnet-4.5"),
        ("sonnet", ["claude-3.7-sonnet", "claude-sonnet-4"], "claude-sonnet-4"),
        ("sonnet", ["claude-sonnet-4.5", "claude-sonnet-4.5-fast"], "claude-sonnet-4.5"),
        ("opus", ["anthropic/claude-opus-4.1", "claude-opus-4"], "anthropic/claude-opus-4.1"),
        ("haiku", ["Claude-Haiku-4.5", "claude-3.5-haiku"], "Claude-Haiku-4.5"),
        ("opus", ["claude-sonnet-4.5", "opusx-9", "claude-opus-4.1"], "claude-opus-4.1"),
    ],
    ids=["the highest version", "the numbers in order", "the earlier on a tie", "after a slash", "any case", "only as a word"],
)
def test_ac_harness_017_1_the_alias_picked_from_the_list(alias, ids, chosen):
    assert resolve_alias(alias, [picker(i) for i in ids]) == chosen


# @ac AC-HARNESS-017.2
def test_ac_harness_017_2_only_usable_models(tmp_path):
    login = CopilotLogin(tmp_path, [picker("claude-opus-5", preview=True), picker("claude-opus-6", policy="disabled"), picker("claude-opus-7", shown=False), picker("claude-opus-4.1")])
    set_blocks(login.root, "models: {default: opus}\n")
    models = login.models()
    assert {m.model_name for m in every(models)} == {"claude-opus-4.1"}


# @ac AC-HARNESS-017.3
def test_ac_harness_017_3_one_list_for_every_alias(tmp_path, monkeypatch):
    (tmp_path / "project").mkdir()
    root = make_project(tmp_path / "project", monkeypatch)  # the default config written by init
    entries = [picker("gpt-4.1"), picker("claude-sonnet-4.5"), picker("claude-opus-4.1"), picker("claude-haiku-4.5")]
    login = CopilotLogin(tmp_path, entries, root=root)
    models = login.models()
    assert len(login.github.model_requests()) == 1
    for name in NAMES:
        assert model_of(models, name).model_name == ("claude-sonnet-4.5" if name in ("test", "code") else "claude-opus-4.1"), name
    assert models.default.model_name == "claude-opus-4.1"


# @ac AC-HARNESS-017.4
def test_ac_harness_017_4_a_model_id_used_as_written(tmp_path):
    login = CopilotLogin(tmp_path, USABLE)
    set_blocks(login.root, "models: {default: gpt-4.1}\n")
    models = login.models()
    assert {m.model_name for m in every(models)} == {"gpt-4.1"}
    assert login.github.model_requests() == []


# @ac AC-HARNESS-017.4
def test_ac_harness_017_4_the_variable_used_as_written_too(tmp_path):
    login = CopilotLogin(tmp_path, USABLE)
    models = login.models({MODEL_NAME: "claude-sonnet-4"})
    assert {m.model_name for m in every(models)} == {"claude-sonnet-4"}
    assert login.github.model_requests() == []


# @ac AC-HARNESS-017.5
def test_ac_harness_017_5_no_model_list(tmp_path):
    root = set_blocks(tmp_path / "project", "models: {test: sonnet, default: gpt-4.1}\n")
    with pytest.raises(ModelAliasError) as error:
        models_from_env(NAMES, {MODEL_KEY: KEY}, root=root, store=LoginStore(tmp_path / "no-logins"))
    assert isinstance(error.value, ModelSettingsError)
    assert str(error.value) == "models.test is the alias sonnet, which needs a stored Copilot login to resolve (specworks login copilot); set a model id instead"
    assert KEY not in str(error.value) and KEY not in repr(error.value)


# @ac AC-HARNESS-017.5
def test_ac_harness_017_5_the_default_named_first(tmp_path):
    root = set_blocks(tmp_path / "project", "models: {default: opus, test: sonnet}\n")
    with pytest.raises(ModelAliasError) as error:
        models_from_env(NAMES, {MODEL_KEY: KEY}, root=root, store=LoginStore(tmp_path / "no-logins"))
    assert (error.value.setting, error.value.alias) == ("models.default", "opus")


# @ac AC-HARNESS-017.6
def test_ac_harness_017_6_no_matching_model(tmp_path):
    entries = [picker("claude-haiku-4.5", preview=True), picker("claude-haiku-5", policy="disabled"), picker("haikunator-2"), picker("gpt-4.1")]
    login = CopilotLogin(tmp_path, entries)
    set_blocks(login.root, "models: {default: haiku}\n")
    with pytest.raises(ModelAliasError) as error:
        login.models()
    assert str(error.value) == "models.default is the alias haiku, and no usable model of the Copilot model list matches it; set a model id instead"
    assert all(token not in str(error.value) for token in login.tokens())


# @ac AC-HARNESS-017.6
@pytest.mark.parametrize(
    "models, status",
    [("not json", 200), ({"models": []}, 200), ([picker("claude-haiku-4.5")], 200), ({"data": [picker("claude-haiku-4.5")]}, 500), ("network", 200)],
    ids=["not json", "no data", "a bare list", "server error", "network error"],
)
def test_ac_harness_017_6_no_model_list_to_read(tmp_path, models, status):
    login = CopilotLogin(tmp_path, models=httpx.ConnectError("unreachable") if models == "network" else models, status=status)
    set_blocks(login.root, "models: {default: haiku}\n")
    with pytest.raises(ModelSettingsError) as error:
        login.models()
    message = str(error.value)
    assert "models.default" in message and "haiku" in message
    assert all(token not in message for token in login.tokens())
    assert len(login.github.model_requests()) == 1
