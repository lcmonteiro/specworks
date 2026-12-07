"""
`specworks harness`: the harness chat in the terminal, imported only by this command (REQ-CLI-022).
"""

import re
import subprocess
import sys
import textwrap

import pytest
from typer.testing import CliRunner

from specworks.cli import app

runner = CliRunner()
HARNESS_MODULES = ("chatinho", "deepagents")


def needs_the_extra():
    for name in HARNESS_MODULES:
        pytest.importorskip(name)


@pytest.fixture
def harness_project(tmp_path, monkeypatch):
    needs_the_extra()
    from harness.scripted import make_project

    return make_project(tmp_path, monkeypatch)


def forget_harness(monkeypatch):
    """
    Take the harness out of the imported modules, so the command imports it again.
    """
    for name in list(sys.modules):
        if name == "specworks.harness" or name.startswith("specworks.harness."):
            monkeypatch.delitem(sys.modules, name)


# @ac AC-CLI-022.1
def test_ac_cli_022_1_without_the_extra(tmp_path, monkeypatch):
    from support.cli import make_project

    make_project(tmp_path, monkeypatch)
    forget_harness(monkeypatch)
    for name in HARNESS_MODULES:
        monkeypatch.setitem(sys.modules, name, None)  # importing it raises ImportError, as when it is not installed
    result = runner.invoke(app, ["harness"])
    assert result.exit_code == 1
    assert "specworks[harness]" in result.stderr
    assert "Python" not in result.stderr
    assert not re.search(r"\d+\.\d+", result.stderr)
    assert result.stderr.startswith("error: ")


# @ac AC-CLI-022.2
def test_ac_cli_022_2_no_key(harness_project, tmp_path, monkeypatch):
    import chatinho

    for variable in ("XDG_CONFIG_HOME", "APPDATA", "HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(tmp_path / "no-logins"))  # no stored login
    monkeypatch.delenv("SPECWORKS_MODEL_API_KEY", raising=False)
    monkeypatch.setenv("SPECWORKS_MODEL_MODEL", "gpt-test")
    opened = []
    monkeypatch.setattr(chatinho.ChatSession, "run", lambda self: opened.append(self))
    monkeypatch.setattr(chatinho.ChatSession, "start", lambda self: opened.append(self))
    result = runner.invoke(app, ["harness"])
    assert result.exit_code == 1
    assert "SPECWORKS_MODEL_API_KEY" in result.stderr
    assert "specworks login copilot" in result.stderr
    assert result.stderr.startswith("error: ")
    assert opened == []



def no_logins(tmp_path, monkeypatch):
    """
    No stored login: every place the login store may live points at an empty folder.
    """
    for variable in ("XDG_CONFIG_HOME", "APPDATA", "HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(tmp_path / "no-logins"))


# @ac AC-CLI-022.8
def test_ac_cli_022_8_no_model(harness_project, tmp_path, monkeypatch):
    from support.models import set_blocks

    no_logins(tmp_path, monkeypatch)
    set_blocks(harness_project)  # no models: and no harness: block
    monkeypatch.setenv("SPECWORKS_MODEL_API_KEY", "sk-secret")
    monkeypatch.delenv("SPECWORKS_MODEL_MODEL", raising=False)
    opened = opened_sessions(monkeypatch)
    result = runner.invoke(app, ["harness"])
    assert result.exit_code == 1
    assert result.stderr.startswith("error: ")
    assert "SPECWORKS_MODEL_MODEL" in result.stderr and "models.default" in result.stderr
    assert "sk-secret" not in result.stderr
    assert opened == []


# @ac AC-CLI-022.9
def test_ac_cli_022_9_an_alias_that_cannot_be_resolved(harness_project, tmp_path, monkeypatch):
    no_logins(tmp_path, monkeypatch)
    monkeypatch.setenv("SPECWORKS_MODEL_API_KEY", "sk-secret")
    monkeypatch.delenv("SPECWORKS_MODEL_MODEL", raising=False)
    opened = opened_sessions(monkeypatch)
    result = runner.invoke(app, ["harness"])  # the default config written by init names aliases
    assert result.exit_code == 1
    assert result.stderr.startswith("error: ")
    assert re.search(r"models\.[a-z]+ is the alias (sonnet|opus|haiku)", result.stderr), result.stderr
    assert "sk-secret" not in result.output
    assert opened == []


# @ac AC-CLI-022.10
def test_ac_cli_022_10_the_deprecated_harness_model(harness_project, tmp_path, monkeypatch):
    import specworks.harness.session as session_module
    from support.models import set_blocks

    no_logins(tmp_path, monkeypatch)
    set_blocks(harness_project, "harness:\n  model: gpt-4.1\n")
    monkeypatch.setenv("SPECWORKS_MODEL_API_KEY", "sk-secret")
    monkeypatch.delenv("SPECWORKS_MODEL_MODEL", raising=False)
    built = []
    real = session_module.build_harness

    def spy(ws, model, **kwargs):
        built.append((model, kwargs.get("models") or {}))
        return real(ws, model, **kwargs)

    monkeypatch.setattr(session_module, "build_harness", spy)
    opened = opened_sessions(monkeypatch)
    result = runner.invoke(app, ["harness"])
    assert result.exit_code == 0, result.output
    assert "harness.model" in result.stderr and "models.default" in result.stderr
    assert "sk-secret" not in result.output
    [(model, models)] = built
    assert model.model_name == "gpt-4.1"
    assert {m.model_name for m in models.values()} <= {"gpt-4.1"}
    assert len(opened) == 1


def opened_sessions(monkeypatch):
    """
    The sessions the command runs or starts, recorded instead of opening a terminal.
    """
    import chatinho

    opened = []
    monkeypatch.setattr(chatinho.ChatSession, "run", lambda self: opened.append(self))
    monkeypatch.setattr(chatinho.ChatSession, "start", lambda self: opened.append(self))
    return opened


# @ac AC-CLI-022.6
def test_ac_cli_022_6_the_chat_opens_with_nothing_said(harness_project, monkeypatch):
    from harness.scripted import ScriptedModel, chat, peer_id
    from specworks.core.workspace import load_workspace

    model = ScriptedModel(script={"refine": ["refining add x"]})
    session, user = chat(load_workspace(harness_project), model)
    assert user.messages() == [] and user.heard == []
    assert model.peers_run() == []
    # the user starts the change: `@refine add x`
    session, user = chat(load_workspace(harness_project), model, say="add x")
    assert model.peers_run() == ["refine"]
    first = user.messages()[0]
    assert first.text == "add x" and first.frm == 0 and first.to == peer_id(session, "refine")


# @ac AC-CLI-022.6
def test_ac_cli_022_6_the_command_says_nothing(harness_project, monkeypatch):
    import specworks.harness.session as session_module
    from harness.scripted import ScriptedModel
    from specworks.harness import HarnessModels

    monkeypatch.setattr(session_module, "models_from_env", lambda *_, **__: HarnessModels(ScriptedModel(), {}, None))
    opened = opened_sessions(monkeypatch)
    result = runner.invoke(app, ["harness"])
    assert result.exit_code == 0, result.output
    assert result.output == ""
    assert len(opened) == 1


# @ac AC-CLI-022.7
def test_ac_cli_022_7_no_change_option(harness_project, monkeypatch):
    opened = opened_sessions(monkeypatch)
    result = runner.invoke(app, ["harness", "--change", "add-x"])
    assert result.exit_code == 2
    assert "--change" in result.stderr
    assert opened == []


# @ac AC-CLI-022.5
def test_ac_cli_022_5_other_commands_stay_light():
    code = textwrap.dedent(
        """
        import sys

        tried = []

        class Missing:
            # The harness extra is not installed: importing chatinho or deepagents fails, and is recorded.
            def find_spec(self, name, path=None, target=None):
                if name.split(".")[0] in ("chatinho", "deepagents"):
                    tried.append(name)
                    raise ImportError(name)
                return None

        sys.meta_path.insert(0, Missing())
        import specworks
        from typer.testing import CliRunner
        from specworks.cli import app

        result = CliRunner().invoke(app, ["--help"])
        assert result.exit_code == 0, result.output
        assert "harness" in result.output
        loaded = sorted(m for m in sys.modules if m.split(".")[0] in ("chatinho", "deepagents"))
        print("tried", tried, "loaded", loaded)
        """
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "tried [] loaded []"
