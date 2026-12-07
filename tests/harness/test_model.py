"""
The harness's models, one per phase peer, from the models block and the SPECWORKS_MODEL_* variables, and a key that is never shown
(REQ-HARNESS-002, REQ-HARNESS-010, REQ-HARNESS-012, REQ-HARNESS-013).
"""

import asyncio
import logging
import sys
from functools import cached_property

import openai
import pytest
from langchain_openai import ChatOpenAI

from harness.scripted import ScriptedModel, chat, new_change, peer_id, read_chat, touches
from specworks.harness import HarnessModels, ModelSettingsError, models_from_env
from specworks.harness.confine import shell_env
from specworks.harness.logins import Login, LoginStore
from specworks.harness.model import MODEL_BASE_URL, MODEL_KEY, MODEL_NAME
from specworks.harness.peers import PEERS
from specworks.harness.workspaces import SpecworksWorktrees
from support.copilot import Clock, FakeGitHub
from support.models import set_blocks

KEY = "sk-secret"
SETTINGS = {MODEL_KEY: KEY, MODEL_NAME: "gpt-test", MODEL_BASE_URL: "http://127.0.0.1:9/v1"}
NO_MODEL = "no model: set models.default in the config or SPECWORKS_MODEL_MODEL"
NAMES = [cls.name for cls in PEERS]


def with_harness_model(root, model):
    """
    ``root`` as a project whose top level's config sets ``harness.model`` to ``model``, with no models block.
    """
    return set_blocks(root, f"harness:\n  model: {model}\n")


def model_of(models, name):
    """
    The chat model the peer ``name`` runs on: its own, else the default one.
    """
    return models.peers.get(name, models.default)


def every(models):
    """
    The default chat model, then each peer's, in the order of ``NAMES``.
    """
    return [models.default, *(model_of(models, name) for name in NAMES)]


def names_of(models):
    return {m.model_name for m in every(models)}


def build(env, root, **kwargs):
    return models_from_env(NAMES, env, root=root, **kwargs)


# @ac AC-HARNESS-010.1
def test_ac_harness_010_1_read_from_the_environment(tmp_path):
    models = build(dict(SETTINGS), set_blocks(tmp_path / "project"))
    assert isinstance(models, HarnessModels)
    assert models.warning is None
    for model in every(models):
        assert isinstance(model, ChatOpenAI)
        assert model.model_name == "gpt-test"
        assert str(model.openai_api_base) == "http://127.0.0.1:9/v1"
        assert model.openai_api_key is not None and model.openai_api_key.get_secret_value() == KEY


# @ac AC-HARNESS-010.1
def test_ac_harness_010_1_os_environ_by_default(tmp_path, monkeypatch):
    for name, value in SETTINGS.items():
        monkeypatch.setenv(name, value)
    models = models_from_env(NAMES, root=set_blocks(tmp_path / "project"))
    assert names_of(models) == {"gpt-test"}
    assert all(m.openai_api_key.get_secret_value() == KEY for m in every(models))


# @ac AC-HARNESS-010.2
@pytest.mark.parametrize("variable", [MODEL_KEY, MODEL_NAME])
@pytest.mark.parametrize("value", [None, ""], ids=["missing", "empty"])
def test_ac_harness_010_2_a_missing_variable(variable, value, tmp_path):
    env = dict(SETTINGS)
    if value is None:
        del env[variable]
    else:
        env[variable] = value
    with pytest.raises(ModelSettingsError) as error:
        build(env, set_blocks(tmp_path / "project"), store=LoginStore(tmp_path / "no-logins"))
    assert error.value.variable == variable
    assert variable in str(error.value)
    assert KEY not in str(error.value)
    assert ("specworks login copilot" in str(error.value)) == (variable == MODEL_KEY)
    if variable == MODEL_NAME:
        assert str(error.value) == NO_MODEL and "models.default" in str(error.value)


# @ac AC-HARNESS-010.2
def test_ac_harness_010_2_the_key_is_checked_first(tmp_path):
    # No key and an alias the key could not resolve: the key's error comes first.
    root = set_blocks(tmp_path / "project", "models: {default: sonnet}\n")
    with pytest.raises(ModelSettingsError) as error:
        build({}, root, store=LoginStore(tmp_path / "no-logins"))
    assert error.value.variable == MODEL_KEY


# @ac AC-HARNESS-010.2
def test_ac_harness_010_2_no_model_in_a_project_without_one(tmp_path):
    root = set_blocks(tmp_path / "project")
    with pytest.raises(ModelSettingsError) as error:
        build({MODEL_KEY: KEY}, root, store=LoginStore(tmp_path / "no-logins"))
    assert str(error.value) == NO_MODEL
    assert KEY not in str(error.value)


# @ac AC-HARNESS-010.5
def test_ac_harness_010_5_the_model_from_the_config(tmp_path):
    root = with_harness_model(tmp_path / "project", "gpt-4.1")
    models = build({MODEL_KEY: KEY}, root, store=LoginStore(tmp_path / "no-logins"))
    assert names_of(models) == {"gpt-4.1"}
    assert all(m.openai_api_key.get_secret_value() == KEY for m in every(models))


# @ac AC-HARNESS-010.5
def test_ac_harness_010_5_an_empty_variable_falls_back_to_the_config(tmp_path):
    root = with_harness_model(tmp_path / "project", "gpt-4.1")
    models = build({MODEL_KEY: KEY, MODEL_NAME: "  "}, root, store=LoginStore(tmp_path / "no-logins"))
    assert names_of(models) == {"gpt-4.1"}


# @ac AC-HARNESS-010.6
def test_ac_harness_010_6_the_variable_wins_over_the_config(tmp_path):
    root = with_harness_model(tmp_path / "project", "gpt-4.1")
    models = build({MODEL_KEY: KEY, MODEL_NAME: "o3"}, root, store=LoginStore(tmp_path / "no-logins"))
    assert names_of(models) == {"o3"}


# @ac AC-HARNESS-010.7
def test_ac_harness_010_7_a_model_per_phase(tmp_path):
    root = set_blocks(tmp_path / "project", "models: {default: gpt-4.1, review: o4-mini}\n")
    models = build({**SETTINGS, MODEL_NAME: "o3"}, root, store=LoginStore(tmp_path / "no-logins"))
    assert model_of(models, "review").model_name == "o4-mini"
    assert models.default.model_name == "gpt-4.1"
    assert {model_of(models, name).model_name for name in NAMES if name != "review"} == {"gpt-4.1"}
    for model in every(models):
        assert str(model.openai_api_base) == "http://127.0.0.1:9/v1"
        assert model.openai_api_key.get_secret_value() == KEY


# @ac AC-HARNESS-002.4
def test_ac_harness_002_4_each_peer_on_its_own_model(project, ws):
    first = ScriptedModel(script={"test": ["testing"]})
    other = ScriptedModel(script={"refine": ["refining"]})

    async def then(session, user):
        await user.say("and refine it", to=peer_id(session, "refine"))

    _, user = chat(ws, other, models={"test": first}, say="write the tests", to="test", then=then)
    assert first.peers_run() == ["test"]
    assert other.peers_run() == ["refine"]
    texts = [m.text for m in user.messages()]
    assert "testing" in texts and "refining" in texts


def auth_error():
    """
    The error an OpenAI-compatible API raises for a bad key, with the key in its message as some APIs echo it.
    """
    import httpx

    response = httpx.Response(401, request=httpx.Request("POST", "http://127.0.0.1:9/v1/chat/completions"))
    return openai.AuthenticationError(f"Incorrect API key provided: {KEY}", response=response, body=None)


# @ac AC-HARNESS-010.3
def test_ac_harness_010_3_the_key_never_shown(project, ws, monkeypatch, caplog):
    monkeypatch.setenv(MODEL_KEY, KEY)
    change = new_change(project)
    model = ScriptedModel(script={"refine": [touches(change, auth_error())]})
    with caplog.at_level(logging.DEBUG):
        _, user = chat(ws, model, say="add x")
    replies = [m for m in user.messages() if m.frm != 0]
    assert replies, "the failed run must still reply"
    assert all(KEY not in m.text for m in user.messages())
    assert KEY not in caplog.text
    assert all(KEY not in r.getMessage() and KEY not in str(r.exc_info or "") for r in caplog.records)
    assert read_chat(change), "the conversation is written"
    assert KEY not in (change.path / "chat.jsonl").read_text(encoding="utf-8")


# @ac AC-HARNESS-010.3
def test_ac_harness_010_3_the_key_never_in_a_peers_shell(project, ws, monkeypatch):
    for name, value in SETTINGS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("SPECWORKS_LANGFUSE_SECRET_KEY", "lf-secret")

    async def main():
        checkout = await SpecworksWorktrees(ws).provision("refine", "refine")
        return await checkout.run(f'"{sys.executable}" -c "import os; print(sorted(os.environ.items()))"')

    output = asyncio.run(main())
    assert output.startswith("exit code 0")
    assert "PATH" in output
    assert KEY not in output and "lf-secret" not in output
    assert MODEL_KEY not in output and "SPECWORKS_LANGFUSE_SECRET_KEY" not in output


# @ac AC-HARNESS-010.3
def test_ac_harness_010_3_the_shells_environment():
    env = {"PATH": "/bin", MODEL_KEY: KEY, MODEL_NAME: "gpt-test", "SPECWORKS_LANGFUSE_SECRET_KEY": "lf-secret", "SPECWORKS_OTHER": "kept"}
    assert shell_env(env) == {"PATH": "/bin", "SPECWORKS_OTHER": "kept"}
    assert MODEL_KEY in env, "the given environment is not changed"


OAUTH = "gho_secret"
LOGIN_SETTINGS = {MODEL_NAME: "gpt-test"}


class StoredLogin:
    """
    A fake GitHub, a store in a temporary folder and a project root, for building a model from a stored login.
    """

    def __init__(self, tmp_path, **github):
        self.base = tmp_path / "config"
        self.clock = Clock()
        self.github = FakeGitHub(now=self.clock.time, **github)
        self.root = set_blocks(tmp_path / "project")

    @cached_property
    def store(self):
        return LoginStore(self.base)

    def stored(self, scope="global", token=OAUTH):
        self.github.valid.add(token)
        self.store.save(scope, self.root if scope == "local" else None, Login(token))

    def models(self, env=None):
        return build(LOGIN_SETTINGS if env is None else env, self.root, store=self.store, client=self.github.client())

    def model(self, env=None):
        """
        The default chat model, after checking every peer runs on the same model name.
        """
        models = self.models(env)
        assert len(names_of(models)) == 1, names_of(models)
        return models.default


@pytest.fixture
def login(tmp_path):
    return StoredLogin(tmp_path)


def key_of(model):
    key = model.openai_api_key
    return key() if callable(key) else key.get_secret_value()


# @ac AC-HARNESS-012.1
def test_ac_harness_012_1_the_key_from_the_login(login):
    login.stored()
    model = login.model()
    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "gpt-test"
    assert str(model.openai_api_base).rstrip("/") == "https://api.individual.githubcopilot.com"
    assert key_of(model) == login.github.last_session(OAUTH)
    assert login.github.exchanges() >= 1


# @ac AC-HARNESS-012.1
def test_ac_harness_012_1_the_copilot_api_when_the_exchange_names_none(tmp_path):
    login = StoredLogin(tmp_path, api=None)
    login.stored()
    assert str(login.model().openai_api_base).rstrip("/") == "https://api.githubcopilot.com"


# @ac AC-HARNESS-012.1
def test_ac_harness_012_1_an_empty_key_is_a_missing_one(login):
    login.stored()
    model = login.model({**LOGIN_SETTINGS, MODEL_KEY: "  "})
    assert key_of(model) == login.github.last_session(OAUTH)


# @ac AC-HARNESS-012.2
def test_ac_harness_012_2_local_before_global(login):
    login.stored("global", "gho_secret_global")
    login.stored("local", "gho_secret_local")
    model = login.model()
    assert key_of(model) == login.github.last_session("gho_secret_local")
    assert "gho_secret_global" not in login.github.sessions, "the global login is not exchanged"


# @ac AC-HARNESS-012.3
def test_ac_harness_012_3_an_explicit_key_wins(login, monkeypatch):
    login.stored()

    def forbidden(*_args, **_kwargs):
        raise AssertionError("a stored login was read")

    monkeypatch.setattr(LoginStore, "find", forbidden)
    monkeypatch.setattr(LoginStore, "load", forbidden)
    model = login.model(dict(SETTINGS))
    assert key_of(model) == KEY
    assert login.github.requests == [], "no exchange is made"


# @ac AC-HARNESS-012.6
def test_ac_harness_012_6_the_base_url_set_by_the_user(login):
    login.stored()
    model = login.model({**LOGIN_SETTINGS, MODEL_BASE_URL: "http://127.0.0.1:9/v1"})
    assert str(model.openai_api_base) == "http://127.0.0.1:9/v1"
    assert key_of(model) == login.github.last_session(OAUTH)


# @ac AC-HARNESS-010.4
def test_ac_harness_010_4_a_logins_tokens_never_shown(project, ws, login, caplog):
    login.stored()
    model = login.model()
    session_token = login.github.last_session(OAUTH)
    assert OAUTH not in repr(model) and session_token not in repr(model)

    def echoing_error():
        """
        An API error that repeats both tokens, as some APIs echo the credentials they got.
        """
        import httpx

        response = httpx.Response(401, request=httpx.Request("POST", "http://127.0.0.1:9/v1/chat/completions"))
        return openai.AuthenticationError(f"Incorrect credentials: {OAUTH} {session_token}", response=response, body=None)

    change = new_change(project)
    scripted = ScriptedModel(script={"refine": [touches(change, echoing_error())]})
    with caplog.at_level(logging.DEBUG):
        _, user = chat(ws, scripted, say="add x")
    replies = [m for m in user.messages() if m.frm != 0]
    assert replies, "the failed run must still reply"
    for token in (OAUTH, session_token):
        assert all(token not in m.text for m in user.messages())
        assert token not in caplog.text
        assert read_chat(change), "the conversation is written"
        assert token not in (change.path / "chat.jsonl").read_text(encoding="utf-8")


def picker(model_id, category="versatile", shown=True, policy="enabled", preview=False):
    """
    A model list entry the picker shows (or not), with its category, policy state and preview flag; no ``is_chat_default``.
    """
    entry = {"id": model_id, "model_picker_enabled": shown, "model_picker_category": category, "preview": preview}
    if policy is not None:
        entry["policy"] = {"state": policy}
    return entry


MODELS = {
    "object": "list",
    "data": [
        {"id": "gpt-4o-mini", "is_chat_default": False, "is_chat_fallback": True},
        {"id": "gpt-4.1", "is_chat_default": True},
        {"id": "o3", "is_chat_default": False},
    ],
}


# @ac AC-HARNESS-013.1
def test_ac_harness_013_1_copilots_default_used(tmp_path):
    login = StoredLogin(tmp_path, models=MODELS)
    login.stored()
    model = login.model({})
    assert model.model_name == "gpt-4.1"
    asked = login.github.model_requests()
    assert len(asked) == 1
    assert str(asked[0].url).startswith("https://api.individual.githubcopilot.com")
    assert asked[0].headers["authorization"] == f"Bearer {login.github.last_session(OAUTH)}"
    assert key_of(model) == login.github.last_session(OAUTH)


# @ac AC-HARNESS-013.1
def test_ac_harness_013_1_the_default_from_the_session(tmp_path):
    from specworks.harness.copilot import CopilotSession

    login = StoredLogin(tmp_path, models=MODELS)
    login.stored()
    session = CopilotSession(login.store.find(None), client=login.github.client(), now=login.clock.time)
    assert session.default_model() == "gpt-4.1"


# @ac AC-HARNESS-013.2
@pytest.mark.parametrize("named", ["variable", "harness model", "models block"])
def test_ac_harness_013_2_no_request_when_a_model_is_named(tmp_path, named):
    login = StoredLogin(tmp_path, models=MODELS)
    login.stored()
    env = {MODEL_NAME: "o3"} if named == "variable" else {}
    if named == "harness model":
        with_harness_model(login.root, "o3")
    if named == "models block":
        set_blocks(login.root, "models: {default: o3}\n")
    model = login.model(env)
    assert model.model_name == "o3"
    assert login.github.model_requests() == []


# @ac AC-HARNESS-013.3
@pytest.mark.parametrize(
    "models, status",
    [
        ({"data": [{"id": "gpt-4.1", "is_chat_default": False}]}, 200),
        ({"data": [picker("beta", preview=True), picker("blocked", policy="disabled"), picker("hidden", shown=False), picker("bare", policy=None)]}, 200),
        ({"data": [picker("", category="versatile"), picker(7, category="versatile")]}, 200),
        ({"data": []}, 200),
        ({"models": [{"id": "gpt-4.1", "is_chat_default": True}]}, 200),
        ({"data": [{"id": "", "is_chat_default": True}]}, 200),
        ({"data": [{"id": 7, "is_chat_default": True}]}, 200),
        ("not json", 200),
        ([{"id": "gpt-4.1", "is_chat_default": True}], 200),
        (MODELS, 500),
        (MODELS, 401),
        ("network", 200),
    ],
    ids=["none marked", "none usable", "no usable id", "empty", "no data", "empty id", "id not text", "not json", "a bare list", "server error", "rejected", "network error"],
)
def test_ac_harness_013_3_no_default_to_use(tmp_path, models, status):
    import httpx

    login = StoredLogin(tmp_path, models=httpx.ConnectError("unreachable") if models == "network" else models, models_status=status)
    login.stored()
    with pytest.raises(ModelSettingsError) as error:
        login.model({})
    message = str(error.value)
    assert NO_MODEL in message
    assert OAUTH not in message and login.github.last_session(OAUTH) not in message
    assert len(login.github.model_requests()) == 1


# @ac AC-HARNESS-013.4
def test_ac_harness_013_4_a_versatile_picker_model_when_none_is_marked(tmp_path):
    models = {
        "data": [
            picker("haiku", category="lightweight"),
            picker("beta", preview=True),
            picker("blocked", policy="disabled"),
            picker("hidden", shown=False),
            picker("sonnet"),
            picker("gpt"),
        ]
    }
    login = StoredLogin(tmp_path, models=models)
    login.stored()
    assert login.model({}).model_name == "sonnet"


# @ac AC-HARNESS-013.5
def test_ac_harness_013_5_any_category_when_none_is_versatile(tmp_path):
    models = {"data": [picker("lite-beta", category="versatile", preview=True), picker("haiku", category="lightweight"), picker("opus", category="powerful")]}
    login = StoredLogin(tmp_path, models=models)
    login.stored()
    assert login.model({}).model_name == "haiku"


# @ac AC-HARNESS-013.6
def test_ac_harness_013_6_only_the_phases_no_setting_names(tmp_path):
    login = StoredLogin(tmp_path, models=MODELS)
    login.stored()
    set_blocks(login.root, "models: {test: o3}\n")
    models = login.models({})
    assert model_of(models, "test").model_name == "o3"
    assert models.default.model_name == "gpt-4.1"
    assert {model_of(models, name).model_name for name in NAMES if name != "test"} == {"gpt-4.1"}
    assert len(login.github.model_requests()) == 1
    assert all(key_of(m) == login.github.last_session(OAUTH) for m in every(models))
