# Proposal: model-per-phase

## Why

Every phase of a change runs on one model: the phase subagents of a
coordinator skill inherit Claude Code's session model, and every harness peer
and the router share the one model read at start. Mechanical work (tests,
code) and judgement work (refine, specify, review) cost the same and cannot be
tuned per project.

## What Changes

- A top-level `models:` config block: `default` plus one key per phase, the
  phase being a packaged skill's name without `specworks-` (`refine`, `test`,
  `code`, ..., the harness peer names). Values are non-empty model names; any
  other key, or the block in a module's config, is refused.
- One lookup gives a phase's model, in this order: `models.<phase>`, then
  `models.default`, then `SPECWORKS_MODEL_MODEL`, then the deprecated
  `harness.model` (only with no `models:` block), then none (the runtime's own
  default: Claude Code's session model, Copilot's default in the harness).
- `specworks init` writes `models:` with `default: opus`, `test: sonnet` and
  `code: sonnet`.
- `specworks config set models.<key> <model>` sets or clears a model.
  **BREAKING**: `config set harness.model` is refused, saying to set
  `models.default`.
- `specworks model <phase> [--json]` prints the phase's model, the setting it
  came from, and the Claude Code alias to start a subagent with (`sonnet`,
  `opus` or `haiku`, or none for any other model).
- The coordinators' shared phase-subagent text runs `specworks model <phase>`
  and starts each phase subagent with that alias (skill text, no capability).
- The harness builds each peer on its own phase's model and the router on the
  `default` lookup; an alias (`sonnet`, `opus`, `haiku`) is resolved to the
  newest matching id of the provider's model list.
- A `harness.model` still read prints a deprecation warning
  (`harness` start, `model`).

### Decisions (open questions of the refinement)

The refinement's two open questions, answered with the recommended option
(`autopilot.md` D1 and D2); the delta specs follow them.

- **An alias the harness cannot resolve** (a raw key has no model list, or no
  id matches): refused before the chat opens, naming the setting and the
  alias, rather than passed unchanged to fail on the first
  request.
- **`harness.model`**: still read, in its old place after
  `SPECWORKS_MODEL_MODEL` and only when there is no `models:` block, with a
  deprecation warning, rather than refused at load. Refusing it
  would break today's setups, against the refinement's hard constraint.

### Assumptions

- The phase keys are every packaged skill's name without `specworks-`; core
  keeps that list as a constant checked against the packaged skills by a test
  (as `TOOL_IDS` is), since core imports neither tools nor the harness.
- Claude Code aliases are exactly `sonnet`, `opus` and `haiku`, matched
  as written (lowercase).
- An alias is resolved among the model list's usable entries (in the picker,
  policy enabled, not a preview, as for Copilot's default) whose id holds the
  alias as a word; the highest version (the id's numbers compared in order)
  wins, the earlier entry on a tie.
- `models:` is read only from the top level's config, like `telemetry` and
  `harness`; `specworks model` and `config set models.*` act on it from inside
  a module.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `project`: the `models:` block's checks (REQ-PROJ-003), the default config's
  models (REQ-PROJ-009), the phase model lookup (REQ-PROJ-037), setting a
  model (REQ-PROJ-038, REQ-PROJ-025); setting `harness.model` removed
  (REQ-PROJ-035).
- `cli`: `config set` for `models.*` (REQ-CLI-013), the `model` command
  (REQ-CLI-028), the harness's model errors and warning (REQ-CLI-022).
- `harness`: a model per peer (REQ-HARNESS-002, REQ-HARNESS-010), Copilot's
  default only when no setting names one (REQ-HARNESS-013), the router on the
  default lookup (REQ-HARNESS-015), aliases resolved (REQ-HARNESS-017).

## Related requirements

- REQ-PROJ-003 modified: adds the `models:` checks.
- REQ-PROJ-009 modified: the default config's models.
- REQ-PROJ-025 modified: points to REQ-PROJ-038 instead of REQ-PROJ-035.
- REQ-PROJ-035 modified: removed; setting `harness.model` is refused (REQ-PROJ-038).
- REQ-CLI-013 modified: `models.*` always in the top level's config.
- REQ-CLI-022 modified: the no-model error names `models.default`, and the deprecation warning.
- REQ-HARNESS-002 modified: a peer's agent is built on its phase's model.
- REQ-HARNESS-010 modified: the lookup order.
- REQ-HARNESS-012 left: the key and login are unchanged; only the model name changes.
- REQ-HARNESS-013 modified: asked only when no setting names a model for the peer.
- REQ-HARNESS-014 left: routing itself is unchanged; its model is REQ-HARNESS-015.
- REQ-HARNESS-015 modified: the router's model is the `default` lookup.
- REQ-HARNESS-016 left: peer descriptions do not involve the model.
- REQ-HARNESS-007 left: merging a workspace does not involve the model.
- REQ-HARNESS-008 left: staying in the workspace does not involve the model.
- REQ-PROJ-002 left: the config file's shape checks are unchanged.
- REQ-PROJ-026 left: the branch setting is unchanged.
- REQ-PROJ-029 left: the docs folder is unchanged.
- REQ-PROJ-030 left: the event log is unchanged.
- REQ-PROJ-032 left: telemetry settings are unchanged.
- REQ-PROJ-017 left: the git repository at init is unchanged.
- REQ-PROJ-021 left: the old config layout is unchanged.
- REQ-INTEG-004 left: choosing AI tools is unchanged.
- REQ-INTEG-005 left: installing skills is unchanged (the skill text changes, not how it installs).
- REQ-INTEG-006 left: skills state is unchanged.
- REQ-INTEG-008 left: Langfuse settings are unchanged.
- REQ-CLI-001 left: output and errors follow it unchanged.
- REQ-CLI-003 left: `init` writes the default config of REQ-PROJ-009.
- REQ-CLI-016 left: `spec find` is unrelated.

## Impact

- `core/config.py` (the `models:` block, the phase keys, the lookup),
  `core/config_file.py` (template, `config set`), `cli/project.py` (or a
  sibling: the `model` command), `harness/model.py`, `harness/copilot.py`
  (the model list), `harness/session.py` (a model per peer, the router).
- `skills/_shared/phase-subagents.md` and the installed copies
  (`.claude/skills/`), refreshed with `specworks skills`.
- This repository's own `.specworks/config.yml` is not changed by the change.
- No new dependency.

## Out of Scope

- Switching the model of a coordinator skill, or a skill typed by the user,
  in Claude Code: they run on the conversation's model (only subagents can
  be switched).
- Passing a model that is not a Claude Code alias (e.g. `gpt-4.1`) to a Claude
  Code subagent: it runs on the session's model.
- Resolving aliases from a model list of a provider other than Copilot (a raw
  key's `/models`).
- A model per module: `models:` is top level only.
- Migrating `harness.model` in existing configs automatically.
