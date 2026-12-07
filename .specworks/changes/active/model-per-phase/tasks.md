# Tasks: model-per-phase

## 1. The `models:` block and the phase keys

- [x] 1.1 Add `PHASE_KEYS`, `MODEL_KEYS`, `load_models` and `Config.models` to `src/specworks/core/config.py` as stubs (`load_models` returns None) and add `"models"` to `CONFIG_KEYS` (REQ-PROJ-003, REQ-PROJ-037); verify `uv run mypy` passes
- [ ] 1.2 [test] Write failing tests in `tests/project/` for the `models:` checks, a module's `models` refused, and the phase keys equal to `packaged_skills()` without `specworks-` and to the harness's `PEERS` names, tagged `@ac AC-PROJ-003.13`, `@ac AC-PROJ-003.14`, `@ac AC-PROJ-037.9`; keep the existing tests of AC-PROJ-003.1 to AC-PROJ-003.12 passing unchanged (REQ-PROJ-003, AC-PROJ-003.1, AC-PROJ-003.2, AC-PROJ-003.3, AC-PROJ-003.4, AC-PROJ-003.5, AC-PROJ-003.6, AC-PROJ-003.7, AC-PROJ-003.8, AC-PROJ-003.9, AC-PROJ-003.10, AC-PROJ-003.11, AC-PROJ-003.12); verify the new ones fail on the stub
- [ ] 1.3 [code] Implement `load_models` (mapping of `MODEL_KEYS` to non-empty strings, errors naming `models` with the accepted keys or `models.<key>`) and refuse `models` in a module's config, tagged `@req REQ-PROJ-003` (REQ-PROJ-003); verify `specworks run lint` and loading `models: {default: opus, test: sonnet}` by hand

## 2. A phase's model

- [x] 2.1 Add `src/specworks/core/models.py` as stubs: `MODEL_ENV`, `CLAUDE_ALIASES`, `HARNESS_MODEL_DEPRECATED`, `claude_alias`, `PhaseModel` and `phase_model` (returns a `PhaseModel` with no model) (REQ-PROJ-037); verify `uv run mypy` passes
- [ ] 2.2 [test] Write failing tests in `tests/project/` for the lookup order, the source, the alias, the deprecation and an unknown phase, tagged `@ac AC-PROJ-037.1` to `@ac AC-PROJ-037.8` (AC-PROJ-037.1, AC-PROJ-037.2, AC-PROJ-037.3, AC-PROJ-037.4, AC-PROJ-037.5, AC-PROJ-037.6, AC-PROJ-037.7, AC-PROJ-037.8); verify they fail on the stub
- [ ] 2.3 [code] Implement `phase_model` and `claude_alias` as design D1 and D4 say, with the pinned `HARNESS_MODEL_DEPRECATED`, tagged `@req REQ-PROJ-037` (REQ-PROJ-037); verify `specworks run lint` and `python -c` on a sample `Config`

## 3. The default config and setting a model

- [x] 3.1 Extend `SETTABLE_KEYS` with `models.<key>` for every `MODEL_KEYS` and without `harness.model` in `src/specworks/core/config_file.py` (REQ-PROJ-025, REQ-PROJ-038); verify `uv run mypy` passes
- [ ] 3.2 [test] Write failing tests in `tests/project/` for the default config's models, setting, replacing, clearing and adding a model with the comments kept, a model with YAML characters, an unknown phase key and `harness.model` refused, tagged `@ac AC-PROJ-009.4`, `@ac AC-PROJ-038.1` to `@ac AC-PROJ-038.6`; keep the tests of AC-PROJ-009.1, AC-PROJ-009.3 and AC-PROJ-025.1 to AC-PROJ-025.13 passing (REQ-PROJ-009, REQ-PROJ-025, AC-PROJ-009.1, AC-PROJ-009.3, AC-PROJ-009.4, AC-PROJ-025.1, AC-PROJ-025.2, AC-PROJ-025.3, AC-PROJ-025.4, AC-PROJ-025.5, AC-PROJ-025.6, AC-PROJ-025.7, AC-PROJ-025.8, AC-PROJ-025.9, AC-PROJ-025.10, AC-PROJ-025.11, AC-PROJ-025.12, AC-PROJ-025.13, AC-PROJ-038.1, AC-PROJ-038.2, AC-PROJ-038.3, AC-PROJ-038.4, AC-PROJ-038.5, AC-PROJ-038.6); verify they fail on the stub
- [ ] 3.3 [test] Delete the tests of REQ-PROJ-035 (`AC-PROJ-035.*`, `set_config_value(..., "harness.model", ...)` in `tests/project/test_harness_config.py`) (REQ-PROJ-035 removed); verify `grep -rn "AC-PROJ-035" tests` finds nothing
- [ ] 3.4 [code] Add the commented `models:` block (`default: opus`, `test: sonnet`, `code: sonnet`) to `DEFAULT_CONFIG`, tagged `@req REQ-PROJ-009` (REQ-PROJ-009); verify `specworks init` in a temporary folder writes it and `load_config` there gives those models
- [ ] 3.5 [code] Implement `set_config_value` for `models.<key>` (set with `_set_block_line`, clear with `_remove_block_entry`) and refuse `harness.model` before writing with the pinned message; move the `@req REQ-PROJ-035` tags to `@req REQ-PROJ-038` and drop REQ-PROJ-035 from the docstrings (REQ-PROJ-025, REQ-PROJ-038, REQ-PROJ-035 removed); verify `specworks run lint` and `grep -rn "REQ-PROJ-035" src` finds nothing

## 4. The `config set` and `model` commands

- [x] 4.1 Add `specworks model <phase> [--json]` to `src/specworks/cli/project.py` as a stub that prints `{"phase": <phase>}` (REQ-CLI-028); verify `uv run specworks model --help`
- [ ] 4.2 [test] Write failing tests in `tests/cli/` for the `model` command and for `config set models.*` from a module and `config set harness.model` refused, tagged `@ac AC-CLI-028.1` to `@ac AC-CLI-028.7`, `@ac AC-CLI-013.8`, `@ac AC-CLI-013.9`; keep the tests of AC-CLI-013.1 to AC-CLI-013.7 passing (REQ-CLI-013, AC-CLI-013.1, AC-CLI-013.2, AC-CLI-013.3, AC-CLI-013.4, AC-CLI-013.5, AC-CLI-013.6, AC-CLI-013.7, AC-CLI-013.8, AC-CLI-013.9, AC-CLI-028.1, AC-CLI-028.2, AC-CLI-028.3, AC-CLI-028.4, AC-CLI-028.5, AC-CLI-028.6, AC-CLI-028.7); verify they fail on the stub
- [ ] 4.3 [code] Implement the `model` command on `phase_model(ws.top.config, phase)`: JSON and text output, the warning on stderr, an unknown phase as an error, no harness import, tagged `@req REQ-CLI-028` (REQ-CLI-028); verify `uv run specworks model test --json` in this repository and `python -X importtime` shows no chatinho
- [ ] 4.4 [code] Write `models.*` to the top level's config in `config set` and update its help text, tagged `@req REQ-CLI-013` (REQ-CLI-013); verify `uv run specworks config set models.test haiku --json` in a sample project with a module

## 5. Copilot's model list and aliases

- [x] 5.1 Add `CopilotSession.models`, `default_model_of` and `resolve_alias` to `src/specworks/harness/copilot.py` as stubs (`resolve_alias` returns None) (REQ-HARNESS-013, REQ-HARNESS-017); verify `uv run mypy` passes
- [ ] 5.2 [test] Write failing tests in `tests/harness/` for picking an alias among usable models by version, previews left out, one list for every alias, an id used as written, and no list or no match refused, tagged `@ac AC-HARNESS-017.1` to `@ac AC-HARNESS-017.6`; keep the tests of AC-HARNESS-013.1 to AC-HARNESS-013.5 passing (moved onto `models_from_env`) and add `@ac AC-HARNESS-013.6` (REQ-HARNESS-013, AC-HARNESS-013.1, AC-HARNESS-013.2, AC-HARNESS-013.3, AC-HARNESS-013.4, AC-HARNESS-013.5, AC-HARNESS-013.6, AC-HARNESS-017.1, AC-HARNESS-017.2, AC-HARNESS-017.3, AC-HARNESS-017.4, AC-HARNESS-017.5, AC-HARNESS-017.6); verify they fail on the stubs
- [ ] 5.3 [code] Split `default_model` into `models()` (one request, None on any failure) and `default_model_of`, and implement `resolve_alias` as design D7 says, tagged `@req REQ-HARNESS-013` and `@req REQ-HARNESS-017` (REQ-HARNESS-013, REQ-HARNESS-017); verify `specworks run lint`

## 6. A model per peer

- [x] 6.1 Replace `model_from_env` with `models_from_env`, `HarnessModels` and `ModelAliasError` in `src/specworks/harness/model.py`, and give `build_harness` its `models=` keyword in `src/specworks/harness/session.py`, as stubs (REQ-HARNESS-002, REQ-HARNESS-010, REQ-HARNESS-015); verify `uv run mypy` passes
- [ ] 6.2 [test] Write failing tests in `tests/harness/` for each peer on its own model, the lookup order, the router on the default model and the key never shown, tagged `@ac AC-HARNESS-002.4`, `@ac AC-HARNESS-010.7`, `@ac AC-HARNESS-015.5`; move the tests of AC-HARNESS-002.1 to AC-HARNESS-002.3, AC-HARNESS-010.1 to AC-HARNESS-010.6 and AC-HARNESS-015.1 to AC-HARNESS-015.4 onto `models_from_env` (REQ-HARNESS-002, REQ-HARNESS-010, REQ-HARNESS-015, AC-HARNESS-002.1, AC-HARNESS-002.2, AC-HARNESS-002.3, AC-HARNESS-002.4, AC-HARNESS-010.1, AC-HARNESS-010.2, AC-HARNESS-010.3, AC-HARNESS-010.4, AC-HARNESS-010.5, AC-HARNESS-010.6, AC-HARNESS-010.7, AC-HARNESS-015.1, AC-HARNESS-015.2, AC-HARNESS-015.3, AC-HARNESS-015.4, AC-HARNESS-015.5); verify they fail on the stubs
- [ ] 6.3 [test] Write failing tests in `tests/cli/` for the harness's model errors and warning, tagged `@ac AC-CLI-022.8`, `@ac AC-CLI-022.9`, `@ac AC-CLI-022.10`; keep the tests of AC-CLI-022.1, AC-CLI-022.2, AC-CLI-022.5, AC-CLI-022.6 and AC-CLI-022.7 passing (REQ-CLI-022, AC-CLI-022.1, AC-CLI-022.2, AC-CLI-022.5, AC-CLI-022.6, AC-CLI-022.7, AC-CLI-022.8, AC-CLI-022.9, AC-CLI-022.10); verify they fail on the stubs
- [ ] 6.4 [code] Implement `models_from_env` as design D8 says (key errors first, `phase_model` for `default` and every peer, Copilot's list once, one chat model per distinct name, the pinned errors), tagged `@req REQ-HARNESS-010`, `@req REQ-HARNESS-013`, `@req REQ-HARNESS-017` (REQ-HARNESS-010, REQ-HARNESS-013, REQ-HARNESS-017); verify `specworks run lint`
- [ ] 6.5 [code] Build each peer on its own model and the router on the default one in `build_harness`, and write the warning to stderr in `run_harness` before building, tagged `@req REQ-HARNESS-002`, `@req REQ-HARNESS-015`, `@req REQ-CLI-022` (REQ-HARNESS-002, REQ-HARNESS-015, REQ-CLI-022); verify `specworks run lint` and `SPECWORKS_MODEL_API_KEY=x uv run specworks harness` in a sample `init` project exits 1 naming `models.default` and `opus`

## 7. The phase subagents' model (skill text)

- [ ] 7.1 [test] Write failing untagged tests in `tests/test_skills.py` asserting the pinned wording of design.md in `_shared/phase-subagents.md` (`specworks model <phase> --json`, and passing its `claude` value as the subagent's `model`) (REQ-CLI-028); verify they fail on the current text
- [ ] 7.2 [code] Add the `specworks model` step to `src/specworks/skills/_shared/phase-subagents.md` with the pinned wording, then run `uv run specworks skills` and commit the installed copies with it (REQ-CLI-028); verify `grep -n "specworks model <phase> --json" .claude/skills/specworks-build/SKILL.md`

## Workflow follow-up

- `docs/architecture.md`'s decision "The harness model is named, then
  defaulted" and the harness's `harness.model` mention are updated at close.
- This repository's own `.specworks/config.yml` gets no `models:` block in
  this change.
