# Autopilot: model-per-phase

Started in refine on 2026-12-07.

## D1 specify: an alias the harness cannot resolve (raw key with no model list, or no id matches)

- **Options**: 1. Refuse before the chat opens, naming the setting and the alias (recommended) / 2. Pass the alias unchanged to the provider
- **Chosen**: 1. Refuse before the chat opens, naming the setting and the alias
- **Why**: the recommended option; it fails at start, not on the first request
- **Hard**: yes - settles behaviour, and the refinement discussion leaned the other way for a raw key with no model list (pass it unchanged)
- **Undo**: back to specify: change AC-HARNESS-017.5/.6 and AC-CLI-022.9 to pass the alias unchanged

## D2 specify: what happens to `harness.model`

- **Options**: 1. Still read it when there is no `models:` block, after `SPECWORKS_MODEL_MODEL`, with a deprecation warning (recommended) / 2. Refuse it when the config loads, pointing to `models.default`
- **Chosen**: 1. Still read it, deprecated, only with no `models:` block
- **Why**: the recommended option; existing setups keep working exactly as today
- **Hard**: no

## D3 specify: are these the right requirements and acceptance criteria?

- **Options**: yes / no
- **Chosen**: yes
- **Why**: a yes/no question that continues the flow
- **Hard**: yes - settles product intent; with D1, a raw API key and the config `init` writes, the harness refuses to start until the aliases are replaced by real ids (AC-CLI-022.9), and `config set harness.model` is refused (BREAKING)
- **Undo**: back to specify: edit the delta specs in specs/{project,cli,harness}/spec.md

## D4 design: create this API as stubs?

- **Options**: yes / no
- **Chosen**: yes (design.md `## Interfaces`: Agreed with the user)
- **Why**: a yes/no question that agrees to the API
- **Hard**: yes - settles the API; BREAKING: `config set harness.model` refused, `model_from_env` removed from the harness package (replaced by `models_from_env`)
- **Undo**: back to design: change `## Interfaces` in design.md and the stubs
