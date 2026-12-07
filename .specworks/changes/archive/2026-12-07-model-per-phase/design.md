# Design: model-per-phase

## Context

See `proposal.md` for why. Today the model is read in one place,
`harness/model.py` `model_from_env`: `SPECWORKS_MODEL_MODEL`, then the top
level's `harness.model` (`core/config.py` `HarnessConfig`), then, with a
Copilot login, `CopilotSession.default_model()`, which asks
`<api base>/models` and picks from the answer in the same function.
`harness/session.py` `build_harness(ws, model)` gives that one model to every
peer (`cls(model, names)`) and to the router (`router_endpoint(model)`).
`config set` writes the top level's `telemetry.*` and `harness.*`
(`cli/project.py`), and `core/config_file.py` holds the default config and
`SETTABLE_KEYS`.

Constraints that shape the approach:

- core imports neither tools nor the harness, so the lookup lives in core and
  the phase keys are a constant there, checked against `packaged_skills()` by a
  test (as `TOOL_IDS` is checked against `TOOLS`).
- `specworks model` must not import the harness (REQ-CLI-028), so the order of
  REQ-PROJ-037 is computed by core alone; the harness adds only what needs a
  provider (Copilot's default and alias resolution).
- The coordinator skills can pass Claude Code only an alias (`sonnet`, `opus`,
  `haiku`), so the command gives that alias ready to use.

## Goals / Non-Goals

**Goals:**
- One function gives a phase's model, its source and its Claude Code alias,
  used by the `model` command and by the harness (REQ-PROJ-037).
- The harness asks Copilot's model list at most once, and only when an alias
  or a missing model needs it (REQ-HARNESS-013, REQ-HARNESS-017).
- Every model error is raised before the chat opens.

**Non-Goals:**
- Resolving aliases from any list other than Copilot's.
- Changing how the key, the base URL or the login are read (REQ-HARNESS-012).
- Rewriting an existing `harness:` block (no automatic migration).

## Decisions

### D1 The lookup is a new core module, `core/models.py`

`phase_model(config, phase, env)` takes the top level's `Config` (the caller
passes `ws.top.config`, so a module asks the top level, AC-PROJ-037.8) and
returns a `PhaseModel`. It needs no file I/O of its own and no provider, so
the `model` command stays light and the harness reuses it as is. The env
variable's name moves to core (`MODEL_ENV`), and `harness/model.py` keeps
`MODEL_NAME` as that same constant, so nothing names it twice.

Alternatives: the lookup inside `config.py` (466 lines already, and the
`Config` loader is not where an environment is read); the lookup in the
harness (the `model` command would import the harness, against REQ-CLI-028).
Serves: REQ-PROJ-037, REQ-CLI-028, REQ-HARNESS-010, REQ-HARNESS-015.

### D2 The phase keys are a constant in core, checked by a test

`PHASE_KEYS` in `core/config.py` lists the 17 packaged skills without
`specworks-`, alphabetically; `MODEL_KEYS = ("default", *PHASE_KEYS)` is what
the loader, `config set` and the lookup accept and what their errors name, in
that order. A test compares `PHASE_KEYS` with `packaged_skills()` (and with
the harness's `PEERS` names) so adding a skill without its key fails the
suite (AC-PROJ-037.9). Serves: REQ-PROJ-003, REQ-PROJ-037, REQ-PROJ-038.

### D3 The `models:` block is a plain mapping on `Config`

`load_models(raw, present)` returns `dict[str, str] | None` (None when the key
is absent), refusing a non-mapping (naming `models` and the accepted keys), an
unknown key (naming `models` and the accepted keys) and a value that is not a
non-empty string (naming `models.<key>`); values are stripped. A module's
config with `models` is refused as `tools`, `telemetry` and `harness` are.
`Config.models` holds it. `models: {}` loads as an empty block, which counts as
"a `models:` block" for the deprecation rule. Serves: REQ-PROJ-003.

### D4 The deprecated `harness.model` stays exactly where it was

The order is `models.<phase>` → `models.default` → `SPECWORKS_MODEL_MODEL`
(stripped, empty means unset) → `harness.model` only when `Config.models is
None` → none. Whenever `Config.harness` is not None, the `PhaseModel` carries
the warning, whether it was used or ignored (AC-PROJ-037.5, .6). This keeps
every setup without a `models:` block on its old order (autopilot.md D2).
Serves: REQ-PROJ-037, REQ-HARNESS-010.

### D5 Clearing a model removes its line

A `models:` entry may not be empty (D3), so `config set models.<key> ""`
removes the key's line with `_remove_block_entry` (as clearing `harness.model`
did), and the `models:` line too once it holds nothing else. Setting writes
with `_set_block_line`, which already quotes a value that would not load back
as written (AC-PROJ-038.4). `harness.model` is refused before anything is read
or written, ahead of the unknown-key check, so its message says what to do
instead. The tags of REQ-PROJ-035 in `config_file.py` move to REQ-PROJ-038.
Serves: REQ-PROJ-038, REQ-PROJ-025, REQ-CLI-013.

### D6 The default config names the models in a commented block

`DEFAULT_CONFIG` gets a `models:` block after `commands:`, with a comment
that says what a phase key is, the order of REQ-PROJ-037, and that `sonnet`,
`opus` and `haiku` are Claude Code aliases the harness resolves from Copilot's
model list. The defaults live in the template only; code has no default model
(the refinement's hard constraint). Serves: REQ-PROJ-009.

Found in code (implement, code half): `module add` and `init` inside a parent
project write the same default config for the module, and a module's config
with `models` is refused (AC-PROJ-003.14), so `module add` failed. The block is
kept apart as `MODELS_BLOCK`, and `write_default_config(root, theme, *,
module=False)` leaves it out of a module's config (`ensure_module_config`
passes `module=True`). Agreed with the user in review (R3): a module's config
is written without the block, as it is without `tools`, `telemetry` and
`harness`, rather than letting `models:` into a module's config.

### D7 Copilot's list is read once and picked from by pure functions

`CopilotSession.default_model()` is split: `CopilotSession.models()` makes the
one request and returns the list's well-formed entries, or None for any
failure or unexpected answer; `default_model_of(entries)` keeps today's rule
(REQ-HARNESS-013), and `resolve_alias(alias, entries)` picks among the usable
entries (`_usable`) whose lower-cased id holds the alias between non
alphanumeric characters, the highest tuple of the id's integers winning, the
earlier entry on a tie. Keeping the selection pure makes the scenarios of
REQ-HARNESS-013 and REQ-HARNESS-017 testable without HTTP, and one `models()`
call serves every alias and the default (AC-HARNESS-017.3).
Serves: REQ-HARNESS-013, REQ-HARNESS-017.

### D8 The harness builds one chat model per distinct model name

`models_from_env(names, env=None, *, root, store, client)` replaces
`model_from_env`. It reads the key and the login as today (key errors first),
runs `phase_model` for `default` and every peer name on the top level's
config, then:

1. any key with no model and no login → `ModelSettingsError` naming
   `models.default` and `SPECWORKS_MODEL_MODEL` (AC-CLI-022.8);
2. any alias with no login (an API key) → `ModelAliasError(setting, alias)`
   for the first one, `default` first then the peers in order (AC-HARNESS-017.5);
3. with a login and an alias or a missing model, `session.models()` once;
   a missing model becomes `default_model_of(entries)` (else
   `ModelSettingsError`), an alias `resolve_alias` (else `ModelAliasError`);
4. one `ChatOpenAI` per distinct resolved name, all on the same key or session
   token, base URL and headers.

It returns `HarnessModels(default, peers, warning)`. `build_harness(ws, model,
*, models=None, frontend=None)` keeps its positional `model` (the router's, and
any peer `models` does not name), so the existing tests that pass one model
still build a session. `run_harness` writes `warning` to stderr before
building, then passes both. Serves: REQ-HARNESS-002, REQ-HARNESS-010,
REQ-HARNESS-013, REQ-HARNESS-015, REQ-HARNESS-017, REQ-CLI-022.

Alternative: build the peers' models lazily per message (would fail mid-chat,
against "before the session starts").

### D9 The skills ask the CLI, then pass the alias

`_shared/phase-subagents.md` tells the coordinator to run
`specworks model <phase> --json` before starting each phase subagent and to
pass its `claude` value as the subagent tool's `model`, leaving the parameter
out when `claude` is null (the subagent then runs on the session's model).
The fixed prompt itself does not change. Skill text: untagged tests in
`tests/test_skills.py` assert the pinned wording.

### Pinned wording

- `core/models.py` `HARNESS_MODEL_DEPRECATED`:
  `harness.model is deprecated: set models.default instead (specworks config set models.default <model>)`
- `config_file.py`, `config set harness.model`:
  `harness.model can no longer be set: set models.default instead (specworks config set models.default <model>)`
- `ModelSettingsError` for no model:
  `no model: set models.default in the config or SPECWORKS_MODEL_MODEL`
- `ModelAliasError` with no model list:
  `<setting> is the alias <alias>, which needs a stored Copilot login to resolve (specworks login copilot); set a model id instead`
- `ModelAliasError` with no match:
  `<setting> is the alias <alias>, and no usable model of the Copilot model list matches it; set a model id instead`
- `specworks model` text with no model: `no model is named for <phase>`
- `_shared/phase-subagents.md`: `specworks model <phase> --json` and
  `pass its \`claude\` value as the subagent's \`model\``

## Interfaces

Agreed with the user

- `src/specworks/core/config.py`: `PHASE_KEYS: tuple[str, ...]`,
  `MODEL_KEYS: tuple[str, ...]`, `load_models(raw: object, present: bool) -> dict[str, str] | None`,
  `Config.models: dict[str, str] | None` (REQ-PROJ-003)
- `src/specworks/core/models.py`: `MODEL_ENV = "SPECWORKS_MODEL_MODEL"`,
  `CLAUDE_ALIASES = ("sonnet", "opus", "haiku")`, `HARNESS_MODEL_DEPRECATED: str`,
  `claude_alias(model: str | None) -> str | None`,
  `@dataclass(frozen=True) PhaseModel(phase: str, model: str | None, source: str | None, claude: str | None, warning: str | None)`,
  `phase_model(config: Config, phase: str, env: Mapping[str, str] | None = None) -> PhaseModel`
  (raises `ConfigError` naming `MODEL_KEYS` for an unknown phase) (REQ-PROJ-037)
- `src/specworks/core/config_file.py`: `SETTABLE_KEYS` gains `models.<key>`
  for every `MODEL_KEYS` and loses `harness.model`; `set_config_value(root, key, value)`
  unchanged in signature; `DEFAULT_CONFIG` gains the `models:` block
  (REQ-PROJ-009, REQ-PROJ-025, REQ-PROJ-038)
- `src/specworks/core/config_file.py`: `MODELS_BLOCK: str` (the `models:` block of
  `DEFAULT_CONFIG`); `write_default_config(root: Path, diagram_theme: str | None = None, *, module: bool = False) -> Path`
  gains `module`, which leaves `MODELS_BLOCK` out of a module's config; existing
  callers keep the top level's config (REQ-PROJ-009, REQ-PROJ-003)
- `src/specworks/cli/project.py`: `specworks model <phase> [--json]` →
  `{"phase", "model", "source", "claude"}` plus `"warning"` when set; text:
  the model or `no model is named for <phase>`, the warning on stderr;
  `config set` writes `models.*` to the top level (REQ-CLI-028, REQ-CLI-013)
- `src/specworks/harness/copilot.py`: `CopilotSession.models() -> list[dict[str, Any]] | None`,
  `default_model_of(entries: Sequence[dict[str, Any]]) -> str | None`,
  `resolve_alias(alias: str, entries: Sequence[dict[str, Any]]) -> str | None`;
  `CopilotSession.default_model()` kept as `default_model_of(self.models() or [])`
  (REQ-HARNESS-013, REQ-HARNESS-017)
- `src/specworks/harness/model.py`: `MODEL_NAME = MODEL_ENV`,
  `ModelSettingsError(variable)` (message for `MODEL_NAME` as pinned),
  `ModelAliasError(setting: str, alias: str, *, listed: bool)` (a `ModelSettingsError`),
  `@dataclass HarnessModels(default: BaseChatModel, peers: dict[str, BaseChatModel], warning: str | None)`,
  `models_from_env(names: Sequence[str], env: Mapping[str, str] | None = None, *, root: Path | None = None, store: LoginStore | None = None, client: httpx.Client | None = None) -> HarnessModels`;
  `model_from_env` removed (REQ-HARNESS-010, REQ-HARNESS-013, REQ-HARNESS-017)
- `src/specworks/harness/__init__.py`: `__all__` drops `model_from_env` and
  exports `models_from_env`, `HarnessModels` and `ModelAliasError` beside
  `ModelSettingsError`, `build_harness` and `run_harness` (REQ-HARNESS-010)
- `src/specworks/harness/session.py`: `build_harness(ws, model, *, models: Mapping[str, BaseChatModel] | None = None, frontend=None)`;
  `run_harness(ws)` writes the warning to stderr, then builds with
  `models_from_env([cls.name for cls in PEERS], root=ws.root)` (REQ-HARNESS-002,
  REQ-HARNESS-015, REQ-CLI-022)
- `src/specworks/skills/_shared/phase-subagents.md`: the `specworks model`
  step (skill text, no capability)

## Diagrams

`project` gains `models.py`, and the harness's `model.py` now gets each
peer's model from it and Copilot's list from `copilot.py`; `cli` gains a
command in `project.py` on dependencies it already has (no structural change).

![project after the change (REQ-PROJ-037, REQ-PROJ-038)](diagrams/project-blocks.svg)

![harness after the change (REQ-HARNESS-010, REQ-HARNESS-017)](diagrams/harness-blocks.svg)

## Risks / Trade-offs

- [The default config names aliases, so a raw API key with that config
  refuses to start (AC-CLI-022.9)] -> the error names the setting and says to
  set a model id; recorded as a hard decision in `autopilot.md` D1/D3.
- [Copilot's model ids change shape] -> matching is by word and version, not
  by an exact id, and a miss fails at start naming the alias, never mid-chat.
- [A project first made standalone by `init` (or `init --no-link`) holds the
  `models:` block, so `specworks module add <it>` refuses it ("'models' is set
  in the top level's config, not in a module's; remove it") until the block is
  deleted by hand; before this change the default config held no top-level-only
  key] -> the error names the key and says to remove it; accepted in review
  (R3, autopilot.md D5) over dropping the block on `module add` or allowing
  `models:` in a module's config.
- [`PHASE_KEYS` drifts from the skills] -> the test of AC-PROJ-037.9 fails.
- [Tests that call `model_from_env` or `set_config_value(..., "harness.model")`]
  -> the test half rewrites them to the new API; REQ-PROJ-035's tests are
  removed with the requirement.

## Migration / Rollback

Existing configs keep working (D4). To move: `specworks config set
models.default <model>`, then delete the `harness:` block by hand
(REQ-PROJ-035's Migration). Rollback is reverting the change; a `models:`
block left in a config would then be refused as an unknown key.

## Open Questions

None.
