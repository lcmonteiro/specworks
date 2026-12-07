"""
`specworks model <phase>`: the model a phase uses, its source and its Claude Code alias, without the harness (REQ-CLI-028).
"""

import json
import os
import subprocess
import sys
import textwrap

import pytest
from typer.testing import CliRunner

from specworks.cli import app
from specworks.core.config import MODEL_KEYS
from specworks.core.models import HARNESS_MODEL_DEPRECATED
from support.config_set import make_project
from support.models import set_blocks
from support.modules import make_workspace

runner = CliRunner()


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.delenv("SPECWORKS_MODEL_MODEL", raising=False)
    return make_project(tmp_path, monkeypatch)


def model_json(*args):
    result = runner.invoke(app, ["model", *args, "--json"])
    try:
        return result.exit_code, json.loads(result.stdout)
    except json.JSONDecodeError:
        pytest.fail(result.output)


# @ac AC-CLI-028.1
def test_ac_cli_028_1_a_phases_model_as_json(project):
    code, data = model_json("test")
    assert code == 0, data
    assert data == {"phase": "test", "model": "sonnet", "source": "models.test", "claude": "sonnet"}


# @ac AC-CLI-028.1
def test_ac_cli_028_1_as_text(project):
    result = runner.invoke(app, ["model", "review"])
    assert result.exit_code == 0, result.output
    assert result.stdout.strip() == "opus"


# @ac AC-CLI-028.2
def test_ac_cli_028_2_a_model_that_is_not_a_claude_code_alias(project):
    set_blocks(project, "models: {default: gpt-4.1}\n")
    code, data = model_json("review")
    assert code == 0, data
    assert data == {"phase": "review", "model": "gpt-4.1", "source": "models.default", "claude": None}


# @ac AC-CLI-028.3
def test_ac_cli_028_3_no_model_named(project):
    set_blocks(project)
    code, data = model_json("refine")
    assert code == 0, data
    assert data == {"phase": "refine", "model": None, "source": None, "claude": None}
    result = runner.invoke(app, ["model", "refine"])
    assert result.exit_code == 0, result.output
    assert result.stdout.strip() == "no model is named for refine"


# @ac AC-CLI-028.4
def test_ac_cli_028_4_an_unknown_phase(project):
    code, data = model_json("deploy")
    assert code == 1
    assert set(data) == {"error"}
    assert all(key in data["error"] for key in MODEL_KEYS), data


# @ac AC-CLI-028.5
def test_ac_cli_028_5_the_deprecated_harness_model(project):
    set_blocks(project, "harness:\n  model: o3\n")
    code, data = model_json("code")
    assert code == 0, data
    assert data == {"phase": "code", "model": "o3", "source": "harness.model", "claude": None, "warning": HARNESS_MODEL_DEPRECATED}
    assert "models.default" in data["warning"]
    result = runner.invoke(app, ["model", "code"])
    assert result.exit_code == 0, result.output
    assert result.stdout.strip() == "o3"
    assert HARNESS_MODEL_DEPRECATED in result.stderr


# @ac AC-CLI-028.6
def test_ac_cli_028_6_from_inside_a_module(tmp_path, monkeypatch):
    monkeypatch.delenv("SPECWORKS_MODEL_MODEL", raising=False)
    make_workspace(tmp_path, monkeypatch)
    set_blocks(tmp_path, "models:\n  default: opus\n")
    monkeypatch.chdir(tmp_path / "services/billing")
    code, data = model_json("test")
    assert code == 0, data
    assert (data["model"], data["source"]) == ("opus", "models.default")


# @ac AC-CLI-028.7
def test_ac_cli_028_7_it_stays_light(project):
    code = textwrap.dedent(
        """
        import socket
        import sys

        tried = []

        class Missing:
            # The harness extra is not installed: importing chatinho or deepagents fails, and is recorded.
            def find_spec(self, name, path=None, target=None):
                if name.split(".")[0] in ("chatinho", "deepagents"):
                    tried.append(name)
                    raise ImportError(name)
                return None

        def no_network(*args, **kwargs):
            raise AssertionError("a request was made")

        sys.meta_path.insert(0, Missing())
        socket.socket.connect = no_network
        socket.create_connection = no_network
        from typer.testing import CliRunner
        from specworks.cli import app

        result = CliRunner().invoke(app, ["model", "test"])
        assert result.exit_code == 0, result.output
        assert result.stdout.strip() == "sonnet", result.output
        loaded = sorted(m for m in sys.modules if m.split(".")[0] in ("chatinho", "deepagents") or m.startswith("specworks.harness"))
        print("tried", tried, "loaded", loaded)
        """
    )
    env = {k: v for k, v in os.environ.items() if k != "SPECWORKS_MODEL_MODEL"}
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", cwd=project, env=env)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "tried [] loaded []"
