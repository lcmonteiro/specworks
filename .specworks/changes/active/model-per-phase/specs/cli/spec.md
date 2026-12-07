# Spec Delta: cli

## ADDED Requirements

### Requirement: REQ-CLI-028 model

`specworks model <phase>` SHALL print the model of the phase key (REQ-PROJ-037)
for the current project, read from the top level's config whatever module it
runs in: under `--json`, `{"phase", "model", "source", "claude"}`, where
`model`, `source` (`models.<phase>`, `models.default`,
`SPECWORKS_MODEL_MODEL` or `harness.model`) and `claude` (the Claude Code
alias) are `null` when there is none, plus `"warning"` with the deprecation
when REQ-PROJ-037 says it; as text, the model, or a line saying no model is
named, and the deprecation on stderr. An unknown phase key SHALL be refused
as an error naming the keys it accepts. It SHALL NOT import the harness or
its dependencies, nor ask any provider.

#### Scenario: AC-CLI-028.1 A phase's model as JSON

- **GIVEN** the default config written by `init` and `SPECWORKS_MODEL_MODEL` unset
- **WHEN** `specworks model test --json` runs
- **THEN** it prints `{"phase": "test", "model": "sonnet", "source": "models.test", "claude": "sonnet"}` and exits 0

#### Scenario: AC-CLI-028.2 A model that is not a Claude Code alias

- **GIVEN** `models: {default: gpt-4.1}`
- **WHEN** `specworks model review --json` runs
- **THEN** `model` is `gpt-4.1`, `source` is `models.default` and `claude` is `null`

#### Scenario: AC-CLI-028.3 No model named

- **GIVEN** a config with no `models:` and no `harness:` block, and `SPECWORKS_MODEL_MODEL` unset
- **WHEN** `specworks model refine --json` runs, then `specworks model refine`
- **THEN** the first prints `model`, `source` and `claude` as `null` and exits 0, and the second says no model is named and exits 0

#### Scenario: AC-CLI-028.4 An unknown phase

- **WHEN** `specworks model deploy --json` runs
- **THEN** it prints `{"error": ...}` naming the accepted keys and exits 1

#### Scenario: AC-CLI-028.5 The deprecated harness model

- **GIVEN** `harness.model: o3`, no `models:` block and `SPECWORKS_MODEL_MODEL` unset
- **WHEN** `specworks model code --json` runs, then `specworks model code`
- **THEN** the first prints `model` `o3`, `source` `harness.model` and a `warning` naming `models.default`; the second prints `o3` and the warning on stderr

#### Scenario: AC-CLI-028.6 From inside a module

- **GIVEN** a top level with `models: {default: opus}` and a module `billing`
- **WHEN** `specworks model test --json` runs inside `billing`'s folder
- **THEN** `model` is `opus` from `models.default`

#### Scenario: AC-CLI-028.7 It stays light

- **WHEN** `specworks model test` runs without the harness extra
- **THEN** it succeeds, and neither chatinho nor deepagents is imported, and no request is made

## MODIFIED Requirements

### Requirement: REQ-CLI-013 config set

`config set <key> [<value>]` SHALL set the key in the config of the current
module, or of the module `--module` names (`branch_per_change`,
`telemetry.*` and `models.*` always in the top level's config, which is the only one read for them), and print the key and the config's
path. The value SHALL come from the argument, or from the file `--file`
names (`-` reads standard input); giving both, or neither, SHALL be refused
before writing. An error SHALL leave the config unchanged.

#### Scenario: AC-CLI-013.1 Setting a command

- **WHEN** `config set commands.test "uv run pytest" --json` runs
- **THEN** it prints the key, the value and the config's path relative to the workspace root, and `specworks context` shows that test command

#### Scenario: AC-CLI-013.2 The context from a file or standard input

- **WHEN** `config set context --file notes.txt` runs, or `config set context --file -` with the text on standard input
- **THEN** the context is that text

#### Scenario: AC-CLI-013.3 Both a value and a file, or neither

- **WHEN** `config set context "text" --file notes.txt` or `config set context` runs
- **THEN** it is refused and the config is unchanged

#### Scenario: AC-CLI-013.4 In a module

- **GIVEN** module `billing`
- **WHEN** `config set commands.test "go test ./..." --module billing` runs from the top level
- **THEN** billing's config has that test command and the top level's config is unchanged

#### Scenario: AC-CLI-013.5 A refused key under --json

- **WHEN** `config set commands.unit pytest --json` runs
- **THEN** it prints `{"error": ...}`, exits 1, and the config is unchanged

#### Scenario: AC-CLI-013.6 The branch setting from inside a module

- **GIVEN** module `billing`
- **WHEN** `config set branch_per_change false --json` runs inside `billing`'s folder, or with `--module billing`
- **THEN** the top level's config has `branch_per_change: false`, billing's config is unchanged, and the output names the top level's config

#### Scenario: AC-CLI-013.7 Telemetry from inside a module

- **GIVEN** module `billing`
- **WHEN** `config set telemetry.langfuse true --json` runs inside `billing`'s folder
- **THEN** the top level's config has `telemetry.langfuse: true`, billing's config is unchanged, and the output names the top level's config

#### Scenario: AC-CLI-013.8 A phase's model from inside a module

- **GIVEN** module `billing`
- **WHEN** `config set models.test haiku --json` runs inside `billing`'s folder
- **THEN** the top level's config has `models.test: haiku`, billing's config is unchanged, and the output names the top level's config

#### Scenario: AC-CLI-013.9 The harness model refused

- **WHEN** `config set harness.model gpt-4.1 --json` runs
- **THEN** it prints `{"error": ...}` saying to set `models.default`, exits 1, and the config is unchanged

### Requirement: REQ-CLI-022 harness

`specworks harness`, with no argument or option, SHALL open the harness chat
(REQ-HARNESS-001) in the terminal for the current project, with an empty
conversation, and SHALL say nothing for the user: the user starts or continues
a change by sending a message to a peer, such as `@refine <request>`. Without the `harness` extra,
it SHALL fail saying to install `specworks[harness]`, without naming a Python version. A
model setting missing (REQ-HARNESS-010) SHALL fail before the chat opens: no
model SHALL name `models.default` and `SPECWORKS_MODEL_MODEL`, an alias that
cannot be resolved (REQ-HARNESS-017) SHALL name its setting and the alias, and a missing
key with no stored login SHALL say to run `specworks login copilot`. Every failure SHALL be `error: …` on stderr with exit 1. When a
`harness.model` is in the config, a warning naming `models.default` SHALL be
written on stderr before the chat opens. No
other command SHALL import the harness or its dependencies.

#### Scenario: AC-CLI-022.1 Without the extra

- **GIVEN** chatinho or deepagents cannot be imported
- **WHEN** `specworks harness` runs
- **THEN** it exits 1 and stderr says to install `specworks[harness]`, and names no Python version

#### Scenario: AC-CLI-022.2 No key

- **GIVEN** the extra installed, `SPECWORKS_MODEL_API_KEY` unset and no stored login
- **WHEN** `specworks harness` runs
- **THEN** it exits 1 naming `SPECWORKS_MODEL_API_KEY` and saying to run `specworks login copilot`, and no chat opens

#### Scenario: AC-CLI-022.8 No model

- **GIVEN** the extra installed, `SPECWORKS_MODEL_API_KEY` set, `SPECWORKS_MODEL_MODEL` unset and no `models:` or `harness:` block in the config
- **WHEN** `specworks harness` runs
- **THEN** it exits 1 with `error: …` on stderr naming `models.default` and `SPECWORKS_MODEL_MODEL`, and no chat opens

#### Scenario: AC-CLI-022.9 An alias that cannot be resolved

- **GIVEN** the extra installed, `SPECWORKS_MODEL_API_KEY` set and the default config written by `init`
- **WHEN** `specworks harness` runs
- **THEN** it exits 1 with `error: …` on stderr naming a `models.` setting and its alias, the key's value appears nowhere, and no chat opens

#### Scenario: AC-CLI-022.10 The deprecated harness model

- **GIVEN** the extra installed, `SPECWORKS_MODEL_API_KEY` set and `harness.model: gpt-4.1` with no `models:` block
- **WHEN** `specworks harness` builds its session
- **THEN** stderr carries a warning naming `harness.model` and `models.default`, and the peers use `gpt-4.1`

#### Scenario: AC-CLI-022.5 Other commands stay light

- **WHEN** `import specworks` and `specworks --help` run without the extra
- **THEN** they succeed, and neither chatinho nor deepagents is imported

#### Scenario: AC-CLI-022.6 The chat opens with nothing said

- **WHEN** `specworks harness` builds its session and starts it
- **THEN** the conversation is empty and no peer runs until the user sends a message, such as `@refine add x`

#### Scenario: AC-CLI-022.7 No change option

- **WHEN** `specworks harness --change add-x` runs
- **THEN** it exits with the command line's usage error naming the unknown option, and no chat opens
