"""
A phase's model: the `models:` block checked (REQ-PROJ-003), the lookup (REQ-PROJ-037), the default config's models (REQ-PROJ-009)
and setting one by text edit (REQ-PROJ-038).
"""

import importlib.util

import pytest

from specworks.core.config import MODEL_KEYS, PHASE_KEYS, load_config
from specworks.core.config_file import set_config_value
from specworks.core.errors import ConfigError
from specworks.core.models import HARNESS_MODEL_DEPRECATED, PhaseModel, phase_model
from specworks.core.workspace import load_workspace
from specworks.tools.skills import packaged_skills
from support.config_set import make_project, read
from support.models import block_lines, set_blocks
from support.modules import make_workspace, run_json

NO_ENV: dict[str, str] = {}
HARNESS_MODEL_REFUSED = "harness.model can no longer be set: set models.default instead (specworks config set models.default <model>)"


@pytest.fixture
def project(tmp_path, monkeypatch):
    return make_project(tmp_path, monkeypatch)


def config_with(root, block):
    """
    The top level's ``Config`` of a project at ``root`` whose config holds ``block`` and no other models or harness block.
    """
    return load_config(set_blocks(root, block))


def comments(text):
    return [line for line in text.splitlines() if line.lstrip().startswith("#")]


# --- the config block (REQ-PROJ-003) -----------------------------------------


# @ac AC-PROJ-003.13
@pytest.mark.parametrize(
    "block, named",
    [
        ("models: opus\n", "models"),
        ("models: [opus]\n", "models"),
        ("models:\n  deploy: opus\n", "models"),
        ("models:\n  test: 3\n", "models.test"),
        ("models:\n  default: [opus]\n", "models.default"),
        ('models:\n  review: ""\n', "models.review"),
        ("models:\n  review: '  '\n", "models.review"),
        ("models:\n  code:\n", "models.code"),
    ],
    ids=["text", "a list", "an unknown key", "a number", "a list value", "empty", "blank", "null"],
)
def test_ac_proj_003_13_models_refused(tmp_path, block, named):
    with pytest.raises(ConfigError) as error:
        config_with(tmp_path, block)
    message = str(error.value)
    assert named in message
    if named == "models":
        assert "default" in message and "refine" in message and "test" in message, "the accepted keys are named"


# @ac AC-PROJ-003.13
def test_ac_proj_003_13_models_load(tmp_path):
    assert config_with(tmp_path, "").models is None
    assert config_with(tmp_path, "models: {default: opus, test: sonnet}\n").models == {"default": "opus", "test": "sonnet"}
    assert config_with(tmp_path, "models:\n  review: '  o3  '\n").models == {"review": "o3"}, "a model is stripped"


# @ac AC-PROJ-003.14
def test_ac_proj_003_14_models_in_a_module(tmp_path, monkeypatch):
    make_workspace(tmp_path, monkeypatch)
    billing = tmp_path / "services/billing" / ".specworks/config.yml"
    billing.write_text(billing.read_text(encoding="utf-8") + "models:\n  default: opus\n", encoding="utf-8")
    code, data = run_json("context")
    assert code == 1, data
    assert "module 'billing': 'models' is set in the top level's config, not in a module's; remove it" in data["error"]


# --- a phase's model (REQ-PROJ-037) --------------------------------------------


# @ac AC-PROJ-037.1
def test_ac_proj_037_1_the_phases_own_model(tmp_path):
    config = config_with(tmp_path, "models: {default: opus, test: sonnet}\n")
    found = phase_model(config, "test", {"SPECWORKS_MODEL_MODEL": "gpt-4.1"})
    assert found == PhaseModel(phase="test", model="sonnet", source="models.test", claude="sonnet", warning=None)


# @ac AC-PROJ-037.2
def test_ac_proj_037_2_the_default_for_a_phase_not_named(tmp_path):
    config = config_with(tmp_path, "models: {default: opus, test: sonnet}\n")
    assert phase_model(config, "review", NO_ENV) == PhaseModel("review", "opus", "models.default", "opus", None)
    assert phase_model(config, "default", NO_ENV) == PhaseModel("default", "opus", "models.default", "opus", None)


# @ac AC-PROJ-037.2
def test_ac_proj_037_2_the_default_wins_over_the_variable(tmp_path):
    config = config_with(tmp_path, "models: {default: gpt-4.1}\n")
    found = phase_model(config, "review", {"SPECWORKS_MODEL_MODEL": "o3"})
    assert (found.model, found.source, found.claude) == ("gpt-4.1", "models.default", None)


# @ac AC-PROJ-037.3
def test_ac_proj_037_3_the_variable_when_the_config_names_none(tmp_path):
    config = config_with(tmp_path, "")
    found = phase_model(config, "code", {"SPECWORKS_MODEL_MODEL": "gpt-4.1"})
    assert found == PhaseModel("code", "gpt-4.1", "SPECWORKS_MODEL_MODEL", None, None)


# @ac AC-PROJ-037.3
def test_ac_proj_037_3_the_variable_from_the_environment_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("SPECWORKS_MODEL_MODEL", "  haiku  ")
    found = phase_model(config_with(tmp_path, ""), "code")
    assert (found.model, found.source, found.claude) == ("haiku", "SPECWORKS_MODEL_MODEL", "haiku")


# @ac AC-PROJ-037.4
@pytest.mark.parametrize("env", [{}, {"SPECWORKS_MODEL_MODEL": ""}, {"SPECWORKS_MODEL_MODEL": "   "}], ids=["unset", "empty", "blank"])
def test_ac_proj_037_4_no_model_anywhere(tmp_path, env):
    assert phase_model(config_with(tmp_path, ""), "refine", env) == PhaseModel("refine", None, None, None, None)


# @ac AC-PROJ-037.5
def test_ac_proj_037_5_the_deprecated_harness_model(tmp_path):
    config = config_with(tmp_path, "harness:\n  model: o3\n")
    assert phase_model(config, "design", NO_ENV) == PhaseModel("design", "o3", "harness.model", None, HARNESS_MODEL_DEPRECATED)
    assert "models.default" in HARNESS_MODEL_DEPRECATED
    found = phase_model(config, "design", {"SPECWORKS_MODEL_MODEL": "gpt-4.1"})
    assert (found.model, found.source) == ("gpt-4.1", "SPECWORKS_MODEL_MODEL"), "the variable still wins, as before this change"
    assert found.warning == HARNESS_MODEL_DEPRECATED


# @ac AC-PROJ-037.5
def test_ac_proj_037_5_the_pinned_deprecation():
    assert HARNESS_MODEL_DEPRECATED == "harness.model is deprecated: set models.default instead (specworks config set models.default <model>)"


# @ac AC-PROJ-037.6
def test_ac_proj_037_6_the_harness_model_ignored_beside_models(tmp_path):
    config = config_with(tmp_path, "harness:\n  model: o3\nmodels:\n  code: sonnet\n")
    assert phase_model(config, "review", NO_ENV) == PhaseModel("review", None, None, None, HARNESS_MODEL_DEPRECATED)
    found = phase_model(config, "code", NO_ENV)
    assert (found.model, found.source, found.warning) == ("sonnet", "models.code", HARNESS_MODEL_DEPRECATED)


# @ac AC-PROJ-037.6
def test_ac_proj_037_6_an_empty_models_block_is_a_block(tmp_path):
    config = config_with(tmp_path, "harness:\n  model: o3\nmodels: {}\n")
    assert phase_model(config, "review", NO_ENV) == PhaseModel("review", None, None, None, HARNESS_MODEL_DEPRECATED)


# @ac AC-PROJ-037.7
@pytest.mark.parametrize("phase", ["deploy", "specworks-test", ""])
def test_ac_proj_037_7_an_unknown_phase(tmp_path, phase):
    config = config_with(tmp_path, "models: {default: opus}\n")
    with pytest.raises(ConfigError) as error:
        phase_model(config, phase, NO_ENV)
    message = str(error.value)
    assert all(key in message for key in MODEL_KEYS), message


# @ac AC-PROJ-037.8
def test_ac_proj_037_8_asked_from_a_module(tmp_path, monkeypatch):
    make_workspace(tmp_path, monkeypatch)
    set_blocks(tmp_path, "models:\n  default: opus\n")
    monkeypatch.chdir(tmp_path / "services/billing")
    ws = load_workspace(tmp_path / "services/billing")
    assert ws.current.name == "billing"
    found = phase_model(ws.top.config, "test", NO_ENV)
    assert (found.model, found.source) == ("opus", "models.default")


# @ac AC-PROJ-037.9
def test_ac_proj_037_9_the_phase_keys_match_the_skills():
    skills = [name.removeprefix("specworks-") for name in packaged_skills()]
    assert list(PHASE_KEYS) == sorted(skills)
    assert MODEL_KEYS == ("default", *PHASE_KEYS)


# @ac AC-PROJ-037.9
@pytest.mark.skipif(any(importlib.util.find_spec(name) is None for name in ("chatinho", "deepagents")), reason="needs the harness extra")
def test_ac_proj_037_9_the_phase_keys_match_the_harness_peers():
    from specworks.harness.peers import PEERS

    assert sorted(cls.name for cls in PEERS) == list(PHASE_KEYS)


# --- the default config (REQ-PROJ-009) -----------------------------------------


# @ac AC-PROJ-009.4
def test_ac_proj_009_4_the_phases_models(project):
    config = load_config(project)
    assert config.models == {"default": "opus", "test": "sonnet", "code": "sonnet"}
    for key in MODEL_KEYS:
        found = phase_model(config, key, NO_ENV)
        assert found.model == ("sonnet" if key in ("test", "code") else "opus"), key
        assert found.warning is None


# --- setting a phase's model (REQ-PROJ-038) ------------------------------------


# @ac AC-PROJ-038.1
def test_ac_proj_038_1_a_model_set_with_the_comments_kept(project):
    before = read(project)
    set_config_value(project, "models.review", "sonnet")
    text = read(project)
    assert load_config(project).models == {"default": "opus", "test": "sonnet", "code": "sonnet", "review": "sonnet"}
    assert len(block_lines(text, "models", "review")) == 1
    assert comments(before) and all(line in text.splitlines() for line in comments(before))


# @ac AC-PROJ-038.2
def test_ac_proj_038_2_replaced_and_cleared(project):
    set_config_value(project, "models.test", "haiku")
    text = read(project)
    assert load_config(project).models["test"] == "haiku"
    assert len(block_lines(text, "models", "test")) == 1
    set_config_value(project, "models.test", "")
    config = load_config(project)
    assert "test" not in (config.models or {})
    assert block_lines(read(project), "models", "test") == []
    assert config.models == {"default": "opus", "code": "sonnet"}, "the other models are unchanged"


# @ac AC-PROJ-038.3
def test_ac_proj_038_3_added_to_a_config_without_models(tmp_path):
    set_blocks(tmp_path)
    set_config_value(tmp_path, "models.default", "opus")
    assert load_config(tmp_path).models == {"default": "opus"}


# @ac AC-PROJ-038.4
def test_ac_proj_038_4_a_model_with_yaml_characters(project):
    set_config_value(project, "models.default", "org/model: v2 # beta")
    assert load_config(project).models["default"] == "org/model: v2 # beta"


# @ac AC-PROJ-038.5
@pytest.mark.parametrize("key", ["models.deploy", "models.specworks-test", "models"])
def test_ac_proj_038_5_an_unknown_phase_key(project, key):
    before = read(project)
    with pytest.raises(ConfigError) as error:
        set_config_value(project, key, "opus")
    message = str(error.value)
    assert all(f"models.{name}" in message for name in MODEL_KEYS), message
    assert read(project) == before


# @ac AC-PROJ-038.6
@pytest.mark.parametrize("value", ["gpt-4.1", ""], ids=["set", "cleared"])
def test_ac_proj_038_6_the_harness_model_refused(project, value):
    set_blocks(project, "harness:\n  model: o3\n")
    before = read(project)
    with pytest.raises(ConfigError) as error:
        set_config_value(project, "harness.model", value)
    assert str(error.value) == HARNESS_MODEL_REFUSED
    assert read(project) == before
