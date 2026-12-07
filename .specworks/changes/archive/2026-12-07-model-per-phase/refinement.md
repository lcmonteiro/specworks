# Refinement: model-per-phase

## Problem

Every phase of a change runs on one model: in Claude Code, each phase
subagent a coordinator skill starts inherits the session's model; in the
harness, all peers and the router share the one model read at start. Mechanical
work (writing tests and code) and judgement work (refining, specifying,
reviewing) therefore cost the same and cannot be tuned per project.

## Outcomes

- A project can name the model of each phase in its config, and the subagent
  (Claude Code) or peer (harness) running that phase uses it.
- A new project comes with test and code on `sonnet` and every other phase on
  `opus`, without editing anything.
- A project with no `models:` block behaves exactly as today:
  `SPECWORKS_MODEL_MODEL`, then Copilot's default.
- In the harness, `sonnet` / `opus` reach the provider as its real model ids
  (e.g. Copilot's), not as the bare alias.

## Context

**Observed:**
- `_shared/phase-subagents.md` (included by `specworks-build`,
  `specworks-autopilot`, `specworks-done`) starts each phase with a fixed
  prompt and no model; Claude Code's subagent tool takes `model: sonnet |
  opus | haiku | ...` (aliases only).
- `harness/model.py` `model_from_env`: `SPECWORKS_MODEL_MODEL`, then
  `harness.model` (`core/config.py` `HarnessConfig`, top level only), then,
  with a Copilot login, `CopilotSession.default_model()`, which already asks
  `<api base>/models`. `harness/session.py` `build_harness` passes that one
  model to every peer (`cls(model, names)`) and to the router.
- The config template new projects get is in `core/config_file.py`.
- Architecture decision "The harness model is named, then defaulted"
  (add-copilot-default-model) records today's order.

**Assumed:**
- Copilot's model list has ids containing `sonnet` / `opus` that can be told
  apart and ordered (newest first) from the list itself.
- A phase key is the skill's name without `specworks-` (`refine`, `test`,
  `code`, ...), which is also the harness peer's name.

## Constraints

- [hard] Existing setups keep working: with no `models:` block, the model is
  chosen as today.
- [hard] Defaults live in the config template, not in code; the env var is
  the fallback, never above a model the config names.
- [hard] Order for one phase: `models.<phase>` → `models.default` →
  `SPECWORKS_MODEL_MODEL` → Copilot's default.
- [hard] `harness.model` is absorbed into `models.default` (one place for
  models).
- [hard] A key's value (API key, token) is never shown.
- [soft] Claude Code can switch only subagents: a coordinator skill, or a
  skill typed by the user, runs on the conversation's model.
- [soft] A value that is not a Claude Code alias (e.g. `gpt-4.1`) is not
  passed to a Claude Code subagent, which then runs on the session's model.

## Options

### Option A: a `models:` config block plus a CLI lookup

`models:` in the top-level config (`default` plus one key per phase). A
command such as `specworks model <phase> --json` returns the phase's model by
the order above. `phase-subagents.md` calls it and passes the result as the
subagent's `model`; the harness builds each peer's model (and the router's,
from `default`) through the same lookup, resolving an alias against the
provider's model list.

- **Pros:** one tested lookup for both runtimes; per project; defaults come
  with new projects.
- **Cons:** a new config block and command; `harness.model` must migrate.
- **Effort:** M
- **Touches:** project, cli, harness, skills (phase-subagents)
- **Outcomes:** meets all four.

### Option B: skills read `config.yml` themselves

The coordinator skills read `models:` and apply the order in prose; the
harness implements it again in Python.

- **Pros:** no CLI change.
- **Cons:** the order written twice, once untested; copies drift.
- **Effort:** S
- **Touches:** project, harness, skills
- **Outcomes:** meets all four, with no guarantee the skills apply the order.

### Option C: `model:` in each SKILL.md's front matter

Claude Code reads a skill's `model` natively.

- **Pros:** no config, no command.
- **Cons:** fixed per package, not per project; the harness ignores it;
  subagents started with the fixed prompt do not use it.
- **Effort:** S
- **Touches:** skills
- **Outcomes:** fails "a project can name the model"; fails the harness one.

## Recommendation

Option A, agreed with the user: one `models:` block, one CLI lookup used by
the coordinator skills and the harness; defaults written into the config
template; `SPECWORKS_MODEL_MODEL` as the fallback; aliases resolved from the
provider's model list.

## Open Questions

- What the harness does with an alias it cannot resolve (no model list, as
  with a raw key, or no match): pass it unchanged, or refuse at start with
  the phase named (who can answer: the user, at specify).
- Whether `harness.model` is still read, with a deprecation message, or
  refused with a message pointing to `models.default` (who can answer: the
  user, at specify).

## Candidate Capabilities

- `project`: modified - the `models:` config block (validated keys and
  values), the template's defaults, the per-phase lookup order; `harness.model`
  absorbed.
- `cli`: modified - the command returning a phase's model.
- `harness`: modified - a model per peer from the lookup, the router on
  `models.default`, aliases resolved from the provider's model list.
