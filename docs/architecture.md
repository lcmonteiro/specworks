# Architecture: specworks

## Overview

specworks is a spec-driven development CLI (Python 3.12+, typer, uv) plus the
agent skills it installs. The skills do the work that needs judgement (refine,
specify, design, test, code, review, close); the CLI gives them facts and
gates: where the project and its changes are, what a change's specs, tasks and
tags say, whether a phase may start, and how deltas fold into the living docs.
Everything is one Python package, `src/specworks`, layered so lower capabilities
never import higher ones.

## Capabilities and how they interact

- **project** (`src/specworks/core`): the base. Config, workspace and modules,
  changes and their phases, a change's telemetry event log, running the
  project's commands with result reuse, git. Uses nothing else.
- **specs** (`src/specworks/specs`): spec files, requirement IDs, tasks, the
  trace matrix, and merging deltas into living specs at close. Uses project,
  and integrations for its diagram checks.
- **integrations** (`src/specworks/tools`): rendering D2 diagrams,
  installing the packaged skills for Claude Code and Copilot, and sending a
  change's events to Langfuse. Uses project (config, event log).
- **workflow** (`src/specworks/workflow`): artifacts and instructions, phase
  gates, review drift and findings, build cycles, validate. Uses project, specs
  and integrations (diagram state).
- **cli** (`src/specworks/cli`): the command surface; resolves the workspace
  and the change, calls the capability that does the work, prints text or
  JSON, and records each change command's event. Uses all of the above.
- **harness** (`src/specworks/harness`, optional `harness` extra, Python 3.12+): runs the whole flow as a chatinho chat, one Deep Agent peer per
  skill, handing work over by message, and a message naming no peer goes to
  the peer a model picks (else `pilot`); the phase peers share the main
  checkout, `test` works in its own git worktree that only the user merges.
  Uses project (changes, `.gitignore`, each peer's model from `phase_model`), workflow (`merge_branch`) and
  integrations (`read_skill`); only cli's `harness` and `login` commands import it.
- Skills and templates (`src/specworks/skills`, `src/specworks/templates`) are
  packaged data with no capability yet; they run the CLI.

![Architecture](diagrams/architecture-blocks.svg)

## Architectural decisions

- **Layered capabilities**: project at the bottom, integrations on it, specs
  above them, workflow above, cli on top; no import goes upward.
  (baseline-project)
- **The CLI checks, the skills judge**: gates and validate check only what the
  CLI can see (specs, tasks, tags, the check artifacts' findings, git,
  commands); judgement stays in the skills. (baseline-workflow)
- **Check steps share one findings model**: every check step writes its own
  artifact (review.md `R`, validation.md `V`, inspection.md `I`), declared in
  `schema.yaml` with its letter and the gates its open findings block; the
  same `finding` commands write them, `cycle` reads them all, and the step
  that found a finding closes it. (unify-check-findings) Inspection blocks no
  gate and may be written on a closed change, the one write the CLI allows
  into the archive. (add-inspect-skill) A closed change's open notes are
  split by turn from their routing (workflow), shown by `status`, `list
  --archived` and `context` with the skill to run (cli), so a pull request is
  reviewed by pushing notes and reopening, with no GitHub API call.
  (pr-review-with-inspect)
- **Errors are values**: every expected failure is a `SpecworksError`; under
  `--json` it is `{"error": ...}` with exit 1, and every printed path is
  relative to the workspace root. (baseline-cli)
- **Living docs next to the code**: each capability's `spec.md`,
  `requirements.md` and `design.md` live in `<path>/docs/`, written only by
  `specworks close`; each module's architecture lives in its own
  `docs/architecture.md`, and close refuses a module without one.
  (baseline-specs, project-docs)
- **Skills share text**: common wording lives once in `skills/_shared/` and is
  included with `<!-- specworks:include <name> -->`; installed copies are
  refreshed with `specworks skills`. (project-docs)
- **Capabilities come from changes, not from start**: `/specworks-start`
  creates only `.specworks/`, `docs/`, `src/` and `tests/`; each change
  proposes its capabilities in its refinement, and close registers them.
  (start-without-capabilities)
- **Opt-in telemetry, sent only at commit**: with `telemetry.langfuse: true`
  the CLI appends names, IDs, counts and durations (never content) to a
  git-ignored log in the change folder (project); `commit` and `telemetry
  push` send it to Langfuse (integrations), and a failed send never fails a
  command. Keys come only from `SPECWORKS_LANGFUSE_*`. (add-langfuse-monitoring)
- **Refine starts clear and from the base branch**: before it reads anything,
  `/specworks-refine` asks to compact a conversation that already holds earlier
  work, then asks to switch to the base branch (`main`, or `master`); both can
  be answered no, and a changed working tree blocks the switch.
  (refine-on-main-and-compact)

- **Optional capabilities are imported lazily**: a capability that needs an
  extra (harness) is imported only inside the command that runs it (`harness`,
  `login`), so `import specworks` and every other command work without the
  extra, and the command says which extra to install. (add-chatinho-harness,
  add-copilot-login)
- **Logins are stored outside the project**: the Copilot OAuth token, global or
  per project, lives in the user's config dir, never in a project folder, since
  the harness agents read the checkout; a session token is never stored.
  (add-copilot-login)
- **Each phase's model is looked up in one place**: project's `phase_model`
  reads the top level's `models.<phase>`, then `models.default`, then
  `SPECWORKS_MODEL_MODEL`, then the deprecated `harness.model` (only with no
  `models:` block); cli's `model` command gives it, with its Claude Code alias,
  to the coordinator skills' phase subagents, and the harness builds each peer
  on it and the router on `default`, resolving an alias or a missing model from
  Copilot's model list; the model never lives in a login file.
  (add-copilot-default-model, model-per-phase)
- **Absolute imports only**: the package imports its own modules as
  `specworks.<...>`, never relatively; ruff's `TID252` with
  `ban-relative-imports = "all"` makes lint fail on a relative import in
  `src` or `tests`. (absolute-imports)

## Glossary

- **Capability**: a named part of the code with a path, an ID prefix and its
  own living docs.
- **Module**: a folder with its own `.specworks/config.yml`, linked from its
  parent's `modules:`; the top level is a module too.
- **Change**: one unit of work in `.specworks/changes/active/<name>/`, moving
  through the phases; archived at close.
- **Phase**: refine, specify, design, implement (test and code halves),
  review, validate, close, done.
- **Delta spec**: a change's ADDED, MODIFIED and REMOVED requirements for one
  capability, merged into its living `spec.md` at close.
- **Gate**: the checks a phase must pass before the next one starts.
- **Check artifact**: an artifact a check step writes findings to, with its
  own ID letter: review.md (`R`), validation.md (`V`), inspection.md (`I`).
- **Inspection**: a human walk through a change, open or closed, scenario by
  scenario (`/specworks-inspect`); its notes, when there are any, become `I`
  findings.
- **Turn**: whose move an open inspection note waits for: the author's (to
  work it, `/specworks-reopen`) or, once `done in review:`, the reviewer's (to
  confirm it, `/specworks-inspect`).
- **Finding**: one problem recorded in a check artifact, routed back to the
  step that fixes it and closed by the step that found it.
- **Living docs**: a capability's spec, requirements index and design, plus a
  module's architecture, describing the system as it is now.
- **Event log**: a change's git-ignored `events.jsonl` of telemetry events,
  with `events.sent` counting the lines already sent to Langfuse.
- **Trace ID**: a change's stable telemetry ID (from its module, name and
  creation time); its session ID is its ref.
- **Peer**: a participant in a harness chat: the user, or one skill as a Deep
  Agent named after it without `specworks-`.
- **Router**: what picks the peer that answers a harness message naming no
  peer: chatinho's `LLMRouter` on the `default` model, `pilot` when it picks
  none.
- **Hand-over**: a peer saying its next step to the next peer after its own
  run, so stages follow each other without nesting.
- **Workspace**: where a harness peer works: the main checkout, shared by the
  phase peers, or the `test` peer's git worktree on `peer/test`, merged back
  by the user with `/merge test`.
- **Phase model**: the model a phase (a skill's name without `specworks-`, or
  `default`) runs on, set under the top level's `models:`; `sonnet`, `opus`
  and `haiku` are Claude Code aliases.
- **Login**: a stored GitHub OAuth token for Copilot, global (every project) or
  local (one project), made by `specworks login copilot`.
