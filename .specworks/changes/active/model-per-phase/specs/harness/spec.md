# Spec Delta: harness

## ADDED Requirements

### Requirement: REQ-HARNESS-017 Model aliases

When a peer's or the router's model (REQ-HARNESS-010) is `sonnet`, `opus` or
`haiku`, the harness SHALL use instead the model of the provider's model list
whose id holds that alias as a word (between separators such as `-`, `.` or
`/`), among the models the picker shows with their policy enabled and not a
preview: the one with the highest version, the numbers in its id compared in
order, the earlier one in the list on a tie. The model list SHALL be the
Copilot API's, asked once with the session token, before the session starts,
and only when a stored Copilot login is used and some model is an alias or
none is named. Any other model SHALL be used as it is written. An alias with
no model list (an API key in `SPECWORKS_MODEL_API_KEY`), or with no matching
model in it, SHALL fail before the session starts, naming the setting the
alias came from and the alias, with no key or token in the error.

#### Scenario: AC-HARNESS-017.1 An alias resolved

- **GIVEN** a stored login, `models: {test: sonnet}`, and a model list whose usable models are `gpt-4.1`, `claude-sonnet-4`, `claude-sonnet-4.5`, `claude-opus-4.1`
- **WHEN** the harness builds the peer `test`
- **THEN** its model is `claude-sonnet-4.5`

#### Scenario: AC-HARNESS-017.2 Only usable models

- **GIVEN** a stored login, `models: {default: opus}`, and a model list whose `claude-opus-5` is a preview and whose `claude-opus-4.1` is usable
- **WHEN** the harness builds its models
- **THEN** every peer and the router use `claude-opus-4.1`

#### Scenario: AC-HARNESS-017.3 One list for every alias

- **GIVEN** a stored login and the default config written by `init`
- **WHEN** the harness builds its session
- **THEN** the model list is asked once, the peers `test` and `code` use the resolved `sonnet`, and the others and the router the resolved `opus`

#### Scenario: AC-HARNESS-017.4 A model id used as written

- **GIVEN** a stored login and `models: {default: gpt-4.1}`
- **WHEN** the harness builds its session
- **THEN** every peer and the router use `gpt-4.1`, and no model list is asked for

#### Scenario: AC-HARNESS-017.5 No model list

- **GIVEN** `SPECWORKS_MODEL_API_KEY=sk-secret` and `models: {test: sonnet, default: gpt-4.1}`
- **WHEN** the harness builds its session
- **THEN** it fails before the session starts naming `models.test` and `sonnet`, and `sk-secret` is not in the error

#### Scenario: AC-HARNESS-017.6 No matching model

- **GIVEN** a stored login, `models: {default: haiku}`, and a model list with no usable model holding `haiku`, an answer that is not a model list, or a request that fails
- **WHEN** the harness builds its session
- **THEN** it fails before the session starts naming `models.default` and `haiku`, and no token is in the error

## MODIFIED Requirements

### Requirement: REQ-HARNESS-002 A peer is a Deep Agent

Each skill peer SHALL be a chatinho deep agent peer and SHALL run every message
it acts on as one run of a LangChain Deep Agent built with its own phase's
model (REQ-HARNESS-010) and its instructions, whose file tools work in its own workspace at `/` and
read every other workspace under `/peers/<name>/`. Its tools SHALL be
`hand_over`, `ask_<peer>` for every other skill peer, `ask_user`, a
`run_<command>` tool for each command of the session, the deep agent's file
tools, and a `ws_<operation>` tool for each workspace operation the file tools
do not cover, `ws_run` among them. Its memory SHALL be the conversation as the
backend keeps it. A run that fails SHALL end in an error reply naming the kind
of failure, never a key.

#### Scenario: AC-HARNESS-002.1 A question answered

- **GIVEN** a scripted model that answers `done`
- **WHEN** the user asks the peer `refine` a question
- **THEN** one agent run happens with the `refine` instructions, and the reply to the question is `done`

#### Scenario: AC-HARNESS-002.2 Its tools

- **WHEN** the peer `build` runs
- **THEN** its model is given `hand_over`, `ask_test`, `ask_code`, `ask_user`, `run_merge`, `run_ws`, `ws_run`, `read_file`, `write_file` and `edit_file`, and no `ask_build`

#### Scenario: AC-HARNESS-002.3 A failed run

- **GIVEN** a scripted model that raises an authentication error
- **WHEN** the peer `refine` is asked
- **THEN** the reply has status error, names the failure, and holds no key value

#### Scenario: AC-HARNESS-002.4 Each peer on its own model

- **GIVEN** a scripted model per phase, `test` on one and every other peer on another
- **WHEN** the user asks the peer `test`, then the peer `refine`
- **THEN** the run of `test` uses the first model and the run of `refine` the second

### Requirement: REQ-HARNESS-010 The model from the environment

The harness SHALL build each skill peer on the model of its phase key (its
name) as REQ-PROJ-037 gives it — `models.<peer>`, then `models.default`, then
`SPECWORKS_MODEL_MODEL`, then the deprecated `harness.model` — or, when
none names one and a stored Copilot login is used, Copilot's default chat
model (REQ-HARNESS-013), an alias resolved as REQ-HARNESS-017 says, with the
key in `SPECWORKS_MODEL_API_KEY`, or, when that key is missing or empty, the
key of a stored Copilot login (REQ-HARNESS-012), at `SPECWORKS_MODEL_BASE_URL`
when it is set, through an OpenAI-compatible API. Every peer SHALL share the
key, the base URL and the login. No model for a peer from any of these SHALL
be an error naming `models.default` and `SPECWORKS_MODEL_MODEL`. A missing or
empty key with no stored login SHALL be an error naming
`SPECWORKS_MODEL_API_KEY` and saying to run `specworks login copilot`. Both
SHALL be raised before the session starts. A key's value, and a login's
tokens, SHALL never appear in any output, error, file or message.

#### Scenario: AC-HARNESS-010.1 Read from the environment

- **GIVEN** the three variables set and no `models:` block
- **WHEN** the harness builds its models
- **THEN** every peer's model uses that name, that base URL and that key

#### Scenario: AC-HARNESS-010.2 A missing variable

- **WHEN** `SPECWORKS_MODEL_API_KEY` is set and neither `models`, `SPECWORKS_MODEL_MODEL` nor `harness.model` names a model, or `SPECWORKS_MODEL_API_KEY` is missing or empty and no login is stored
- **THEN** building fails with an error naming `models.default` and `SPECWORKS_MODEL_MODEL`, or, for the key, naming `SPECWORKS_MODEL_API_KEY` and saying to run `specworks login copilot`

#### Scenario: AC-HARNESS-010.3 The key never shown

- **GIVEN** a key `sk-secret` and a model that fails
- **WHEN** a peer runs and the conversation is written
- **THEN** `sk-secret` appears in no reply, error, log line or `chat.jsonl`

#### Scenario: AC-HARNESS-010.4 A login's tokens never shown

- **GIVEN** a stored login whose OAuth token is `gho_secret`, a session token `tid=secret`, and a model that fails
- **WHEN** a peer runs and the conversation is written
- **THEN** neither token appears in any reply, error, log line or `chat.jsonl`

#### Scenario: AC-HARNESS-010.5 The model from the config

- **GIVEN** `harness.model: gpt-4.1` in the top level's config, no `models:` block, `SPECWORKS_MODEL_MODEL` unset and `SPECWORKS_MODEL_API_KEY` set
- **WHEN** the harness builds its models
- **THEN** every peer's model is `gpt-4.1`

#### Scenario: AC-HARNESS-010.6 The variable wins over the harness model

- **GIVEN** `harness.model: gpt-4.1` in the config, no `models:` block, and `SPECWORKS_MODEL_MODEL=o3`
- **WHEN** the harness builds its models
- **THEN** every peer's model is `o3`

#### Scenario: AC-HARNESS-010.7 A model per phase

- **GIVEN** `SPECWORKS_MODEL_API_KEY` set, `SPECWORKS_MODEL_MODEL=o3` and `models: {default: gpt-4.1, review: o4-mini}`
- **WHEN** the harness builds its models
- **THEN** the peer `review` uses `o4-mini`, every other peer `gpt-4.1`, and all of them the same key and base URL

### Requirement: REQ-HARNESS-013 Copilot's default chat model

When the harness uses a stored Copilot login (REQ-HARNESS-012) and no setting
of REQ-HARNESS-010 names a model for a peer or for the router, it SHALL ask the
Copilot API, with the session token, for the models the login may use, and
SHALL use the one marked as the default chat model. When the list marks none,
it SHALL use the first model of the list that the model picker shows, whose
policy is enabled and that is not a preview, in the `versatile` category, or,
when there is none in that category, the first such model of any category. It
SHALL make that request only then, at most once, and before the session starts. When the
list cannot be read, or gives neither a default nor such a model, building the
model SHALL fail before the session starts, naming `models.default` and
`SPECWORKS_MODEL_MODEL`, and no token SHALL appear in the error.

#### Scenario: AC-HARNESS-013.1 Copilot's default used

- **GIVEN** a stored login, no model named, and a model list marking `gpt-4.1` as the default chat model among others
- **WHEN** the harness builds its models
- **THEN** every peer's model is `gpt-4.1`, and the list was asked once from the Copilot API base with the session token

#### Scenario: AC-HARNESS-013.2 No request when a model is named

- **GIVEN** a stored login and `models: {default: o3}` in the config, `harness.model: o3` with no `models:` block, or `SPECWORKS_MODEL_MODEL=o3`
- **WHEN** the harness builds its models
- **THEN** every peer's model is `o3` and no model list is asked for

#### Scenario: AC-HARNESS-013.3 No default to use

- **GIVEN** a stored login, no model named, and a model list with no default chat model and no model the picker shows with its policy enabled and not a preview, an answer that is not a model list, or a request that fails
- **WHEN** the harness builds its models
- **THEN** building fails naming `models.default` and `SPECWORKS_MODEL_MODEL`, and no token appears in the error

#### Scenario: AC-HARNESS-013.4 A versatile picker model when none is marked

- **GIVEN** a stored login, no model named, and a model list marking no default chat model, whose picker models are, in order, `haiku` (lightweight), `beta` (versatile, a preview), `blocked` (versatile, policy disabled), `hidden` (versatile, not in the picker), `sonnet` (versatile) and `gpt` (versatile)
- **WHEN** the harness builds its models
- **THEN** the model is `sonnet`

#### Scenario: AC-HARNESS-013.5 Any category when none is versatile

- **GIVEN** a stored login, no model named, and a model list marking no default chat model, whose usable picker models are, in order, `haiku` (lightweight) and `opus` (powerful)
- **WHEN** the harness builds its models
- **THEN** the model is `haiku`

#### Scenario: AC-HARNESS-013.6 Only the phases no setting names

- **GIVEN** a stored login, `models: {test: o3}`, `SPECWORKS_MODEL_MODEL` unset, and a model list marking `gpt-4.1` as the default chat model
- **WHEN** the harness builds its models
- **THEN** the peer `test` uses `o3`, every other peer and the router `gpt-4.1`

### Requirement: REQ-HARNESS-015 The router's model

The routing choice (REQ-HARNESS-014) SHALL be asked of the model of the phase
key `default` (REQ-PROJ-037: `models.default`, then `SPECWORKS_MODEL_MODEL`,
then the deprecated `harness.model`, else Copilot's default chat model,
REQ-HARNESS-013), an alias resolved as REQ-HARNESS-017 says, at the same base
URL and with the same key as the skill peers use (REQ-HARNESS-010,
REQ-HARNESS-012), with no setting of its own. With a stored
Copilot login, each routing request SHALL carry the current Copilot session
token, renewed as the peers' is, and the editor headers the peers' requests
carry. A key's value, and a login's tokens, SHALL never appear in any output,
error, log line, file or message about routing.

#### Scenario: AC-HARNESS-015.1 The peers' model and key

- **GIVEN** `SPECWORKS_MODEL_MODEL`, `SPECWORKS_MODEL_BASE_URL` and `SPECWORKS_MODEL_API_KEY` set and no `models:` block
- **WHEN** a message naming no peer is routed
- **THEN** the routing request goes to that base URL, for that model, with that key

#### Scenario: AC-HARNESS-015.2 A Copilot login

- **GIVEN** a stored Copilot login and no `SPECWORKS_MODEL_API_KEY`
- **WHEN** a message naming no peer is routed
- **THEN** the routing request goes to the Copilot API base with the session token and the editor headers

#### Scenario: AC-HARNESS-015.3 A renewed token

- **GIVEN** a stored Copilot login whose session token has expired
- **WHEN** a message naming no peer is routed
- **THEN** a new session token is exchanged first and the routing request carries it, with no login

#### Scenario: AC-HARNESS-015.4 The key never shown

- **GIVEN** a key `sk-secret` and a routing model that fails
- **WHEN** a message naming no peer is routed and the conversation is written
- **THEN** `sk-secret` appears in no reply, log line or `chat.jsonl`, and `pilot` answers

#### Scenario: AC-HARNESS-015.5 The default model, not a phase's

- **GIVEN** `SPECWORKS_MODEL_API_KEY` set and `models: {default: gpt-4.1, pilot: o3, test: o4-mini}`
- **WHEN** a message naming no peer is routed
- **THEN** the routing request is for `gpt-4.1`
