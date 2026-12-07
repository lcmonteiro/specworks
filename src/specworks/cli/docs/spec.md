# cli

## Purpose

The `specworks` command line: the conventions every command follows (JSON
output, errors, paths), how a change is named on the command line, and what each
command adds on top of the capabilities it calls.

## Requirements

### Requirement: REQ-CLI-001 Output and errors

Every command an agent reads SHALL support `--json`. An expected failure SHALL
print `{"error": …}` with `--json`, or `error: …` on stderr without it, and exit
1, including a failure raised before a command runs (a broken config or change
file). With no project, the answer SHALL be `{"root": null}` with a fix, and
exit 1. Paths in the output SHALL be relative to the workspace root.

#### Scenario: AC-CLI-001.1 No project

- **WHEN** a command runs where no specworks config is found
- **THEN** it exits 1 and its JSON has `"root": null`

#### Scenario: AC-CLI-001.2 An error

- **WHEN** a change file is broken, whether a command names the change or `list`/`context` read every change
- **THEN** the command exits 1 with `{"error": …}` (`--json`) or `error: …` on stderr

#### Scenario: AC-CLI-001.3 Relative paths

- **WHEN** `init` runs, at the top level or in a module
- **THEN** it prints paths relative to the workspace root, never the absolute root

### Requirement: REQ-CLI-002 Naming a change

A change SHALL be named as `module:name` (exact) or by its bare name: the
current module's first, else the only module that has one. A bare name in
several other modules SHALL be refused, listing the qualified names. An archived
change SHALL be refused by every command but `status`, `reopen`, `trace`
without `--write`, and `finding` on its inspection.md (`finding add
--artifact inspection`, or an `I<n>` ID), which read it by name or by archive
folder; `finding` on any other check artifact of an archived change, and
`trace --write`, SHALL be refused saying where the change is archived. A path into the archive is not a change name.

#### Scenario: AC-CLI-002.1 A bare name in another module

- **WHEN** a bare name exists only in another module
- **THEN** it resolves to that module's change (`billing/tax:add-vat`)

#### Scenario: AC-CLI-002.2 The same name in several modules

- **WHEN** a bare name exists in several modules but not the current one
- **THEN** the command fails listing `billing:cleanup` and `billing/tax:cleanup`; a qualified name works

#### Scenario: AC-CLI-002.3 The current module first

- **WHEN** a bare name exists in the current module and another one
- **THEN** the current module's change is used

#### Scenario: AC-CLI-002.4 An archived change

- **WHEN** a command other than `status`, `reopen`, `trace` or `finding` names an archived change, or a name no module has
- **THEN** it fails saying where the change is archived, or that it is not found, active or archived

#### Scenario: AC-CLI-002.5 Status of an archived change

- **WHEN** `status` names an archived change by name or by archive folder
- **THEN** it shows the change as archived, with its path (and its reason if abandoned)

#### Scenario: AC-CLI-002.6 An archive path

- **WHEN** a command names `archive/<date>-<name>`
- **THEN** it is refused as not kebab-case, and the archived change is untouched

#### Scenario: AC-CLI-002.7 Reopen names an archived change

- **WHEN** `reopen` names a closed change by its name or by its archive folder `<date>-<name>`
- **THEN** that change is the one reopened

#### Scenario: AC-CLI-002.8 Trace of an archived change

- **WHEN** `trace --change <name> --json` names a closed change, then `trace --write` does
- **THEN** the first exits 0 with the change's matrix; the second is refused saying where the change is archived, and no file changes

#### Scenario: AC-CLI-002.9 Inspection notes on an archived change

- **WHEN** `finding add question "x" --proposal "back to review: y" --artifact inspection --change <name> --json` names a closed change, then the same with `--artifact review`
- **THEN** the first exits 0 and writes I1 to inspection.md in the change's archive folder; the second is refused saying where the change is archived, and no file changes

### Requirement: REQ-CLI-003 init

`specworks init` SHALL create `.specworks/config.yml`,
`.specworks/changes/active/` and `.specworks/changes/archive/`, and
install the agent skills unless `--no-skills` is given. Inside a specworks
project, it SHALL link the new project as a module (named by its full path)
unless `--no-link` is given, and SHALL refuse a folder that holds a module of
the workspace (naming it) before writing anything. It SHALL refuse a folder
that is not inside a git repository, saying to run `git init`, before writing
anything. `--diagram-theme` SHALL apply only to a new top-level config;
elsewhere it SHALL print a note saying it wasn't applied. When it installs
skills at a top level whose config saves no tools and no `--tools` is given,
it SHALL ask which tools the project uses if it runs in a terminal, offering
the detected tools as the default, and SHALL use the detected tools (`auto`)
without asking otherwise; the tools it installs SHALL be saved in the config.

#### Scenario: AC-CLI-003.1 A new project

- **GIVEN** the folder is empty and inside a git repository
- **WHEN** `init` runs there
- **THEN** it creates `.specworks/config.yml`, `.specworks/changes/active/`, `.specworks/changes/archive/` and the skills

#### Scenario: AC-CLI-003.2 Inside a project

- **WHEN** `init <path>` runs inside a project (or a module)
- **THEN** the folder is linked as a module, named `parent/child` when nested, with no skills folder of its own

#### Scenario: AC-CLI-003.3 An independent project

- **WHEN** `init --no-link` runs inside a project
- **THEN** the folder isn't linked and is a top level of its own

#### Scenario: AC-CLI-003.5 A theme that cannot apply

- **WHEN** `--diagram-theme` is given for an existing project
- **THEN** init succeeds and says `--diagram-theme not applied`

#### Scenario: AC-CLI-003.6 A folder around an existing module

- **GIVEN** module `billing` at `services/billing`
- **WHEN** `init services` runs from the top level
- **THEN** it is refused naming module `billing`, nothing is written (no config, no link), and the workspace still loads

#### Scenario: AC-CLI-003.7 Outside a git repository

- **GIVEN** a folder that is in no git repository
- **WHEN** `init` runs there
- **THEN** it fails saying to run `git init`, and writes nothing (no config, no folder, no skills)

#### Scenario: AC-CLI-003.8 No --dir option

- **WHEN** `init --dir spec` runs
- **THEN** it fails as an unknown option and writes nothing

#### Scenario: AC-CLI-003.9 Asked in a terminal

- **GIVEN** a new project with a `CLAUDE.md`, and `init` running in a terminal without `--tools`
- **WHEN** the question lists `claude` and `copilot` with `claude` as the default, and the answer is `copilot`
- **THEN** skills are installed in `.github/skills/` only and the config saves `tools: [copilot]`

#### Scenario: AC-CLI-003.10 The default answer

- **GIVEN** a new project with a `CLAUDE.md`, and `init` running in a terminal without `--tools`
- **WHEN** the answer is empty
- **THEN** skills are installed for Claude Code and the config saves `tools: [claude]`

#### Scenario: AC-CLI-003.11 No terminal

- **GIVEN** a new project that uses no supported tool
- **WHEN** `init` runs with no terminal (as from CI or an agent)
- **THEN** nothing is asked, skills are installed in `.claude/skills/` only, and the config saves `tools: [claude, copilot]`

#### Scenario: AC-CLI-003.12 tools or a saved choice

- **WHEN** `init --tools copilot` runs in a terminal, or `init` runs again in a project whose config saves tools
- **THEN** nothing is asked; the given tools are installed and saved, or the saved ones are installed

### Requirement: REQ-CLI-004 Overview commands

`context` SHALL show the workspace: root, current module, inherited context,
commands, modules (and missing ones) each with its docs folder (`docsPath`)
and whether it holds `architecture.md` (`hasArchitecture`), every capability with its docs path,
test folder (`testsPath`), prefix and delta path, the changes, the skills state (`skills`: `current`,
`outdated` with its files, or `none`), and the telemetry state (`telemetry`:
`state` `on`, `keys missing` or `off`, and the `host`; never a key). When the skills are outdated, it SHALL
also show the hint `skills out of date: run specworks update`. `list` SHALL
list the current module's active changes (every module's with `--all`,
archived ones with `--archived`), flagging an active change that also has an
archived copy. `module list` SHALL show every module with the current one
marked.

#### Scenario: AC-CLI-004.1 Context

- **WHEN** `context` runs
- **THEN** each capability shows its docs path, its test folder (`testsPath`, relative to the workspace root, whether or not it exists) and whether it has a living spec

#### Scenario: AC-CLI-004.2 All modules

- **WHEN** `list` runs with and without `--all`
- **THEN** it lists the current module's changes, or every module's

#### Scenario: AC-CLI-004.3 Archived and leftover changes

- **WHEN** `list --archived` runs, or an active change has an archived copy
- **THEN** archived changes are listed with their date and state, and the leftover copy is flagged with `alsoArchived`

#### Scenario: AC-CLI-004.4 Module tree

- **WHEN** `module list` runs
- **THEN** it lists `(top)` and every module, the current one marked

#### Scenario: AC-CLI-004.5 Skills state

- **GIVEN** installed skills where one skill file was edited
- **WHEN** `context` runs, with and without `--json`
- **THEN** the JSON has `skills` with state `outdated` and that file, and the text output shows `skills out of date: run specworks update`; with current skills, the JSON state is `current` and there is no hint

#### Scenario: AC-CLI-004.6 Each module's docs folder

- **GIVEN** a top level with `docs/architecture.md` and module `billing` at `services/billing` without one
- **WHEN** `context --json` runs
- **THEN** the `(top)` entry of `modules` has `docsPath` `docs` and `hasArchitecture` true, and `billing`'s has `docsPath` `services/billing/docs` and `hasArchitecture` false

#### Scenario: AC-CLI-004.7 Telemetry state

- **GIVEN** a config with `telemetry.langfuse: true` and keys `pk-test` and `sk-test` set in the environment
- **WHEN** `context --json` runs, then again with `SPECWORKS_LANGFUSE_SECRET_KEY` unset, then with no `telemetry` block
- **THEN** `telemetry.state` is `on`, `keys missing`, then `off`, the host is `https://cloud.langfuse.com`, and the output never holds `pk-test` or `sk-test`

### Requirement: REQ-CLI-005 Registering modules and capabilities

`module add <path>` SHALL refuse a folder that is not inside the current
project, create the module's `.specworks/config.yml` when it has none,
and link it in the config of the innermost module that contains the folder,
printing the folder's full module name. It SHALL refuse a folder that holds a
module of the workspace, naming that module, before writing anything. `capability add` SHALL refuse an ID prefix, given or derived,
already used by another capability, and SHALL register a capability in the
module `--module` names.

#### Scenario: AC-CLI-005.1 Adding a module

- **WHEN** `module add services/billing` runs
- **THEN** the parent lists it and the module has its `.specworks/config.yml` and changes folder

#### Scenario: AC-CLI-005.2 A folder with an old-style config

- **WHEN** the folder holds an old-style config (a `*.yml` with the `specworks:` line) and no `.specworks/config.yml`
- **THEN** it is refused with the old-layout error naming that file, and nothing is written

#### Scenario: AC-CLI-005.3 A folder outside the project

- **WHEN** the folder is the project itself or outside it
- **THEN** it is refused with `must be a folder inside` the project

#### Scenario: AC-CLI-005.4 A prefix in use

- **WHEN** a capability's prefix (given, or derived from its name) is already used
- **THEN** it is refused naming the capability that uses it, and the config is unchanged

#### Scenario: AC-CLI-005.5 In a module

- **WHEN** `capability add --module billing` runs
- **THEN** the capability is registered in billing's config with its own prefix and paths

#### Scenario: AC-CLI-005.6 A folder inside another module

- **GIVEN** module `billing` at `services/billing`
- **WHEN** `module add services/billing/sub` runs from the top level
- **THEN** billing's config lists `sub: sub`, the top level's config is unchanged, and the output names module `billing/sub`

#### Scenario: AC-CLI-005.7 A folder around an existing module

- **GIVEN** module `billing` at `services/billing`
- **WHEN** `module add services` runs from the top level
- **THEN** it is refused naming module `billing`, no config is written or changed, and the workspace still loads

### Requirement: REQ-CLI-006 Creating, moving and dropping changes

`new` SHALL create a change in the module nearest the working directory, or in
`--module`, and put it on its own branch: it creates and switches to the
change's branch unless `branch_per_change` or `--no-branch` says to stay
(REQ-CLI-015), and it SHALL fail without
creating the change, naming the reason, when the folder is not inside a git
repository or, when it creates the branch, the branch already exists or HEAD
is detached. `phase <phase>
--change <ref>` SHALL move a change without checking gates, and SHALL refuse
the old argument order with a hint. `abandon` SHALL archive a change without
merging, and requires a reason. `skip-specs` SHALL mark a change as having no
behaviour change, and `--off` removes the mark.

#### Scenario: AC-CLI-006.1 Where a change is created

- **WHEN** `new` runs inside a module's folder, or with `--module`
- **THEN** the change is created in that module; an unknown module is refused

#### Scenario: AC-CLI-006.2 Moving a change

- **WHEN** `phase` names a phase, or an unknown one
- **THEN** the change moves, or the command fails

#### Scenario: AC-CLI-006.3 The change comes with --change

- **WHEN** `phase` is called without `--change` or in the old order
- **THEN** it fails with the corrected command as a hint

#### Scenario: AC-CLI-006.4 Abandoning

- **WHEN** a change is abandoned with a reason
- **THEN** it is archived with its phase and reason, the living spec is untouched, and it leaves the active list; a blank reason is refused

#### Scenario: AC-CLI-006.5 No behaviour change

- **WHEN** `skip-specs` runs, then `skip-specs --off`
- **THEN** the specs artifact is skipped, then required again

#### Scenario: AC-CLI-006.6 The change's branch

- **WHEN** `new` creates a change
- **THEN** the checked-out branch is the change's branch, and the output (and `--json` as `branch`) names it

#### Scenario: AC-CLI-006.7 Staying on the current branch

- **WHEN** `new --no-branch` creates a change
- **THEN** the checked-out branch is unchanged, and `--json` has `branch` null

#### Scenario: AC-CLI-006.8 Nothing is left behind

- **WHEN** `new` runs outside a git repository, or creates the change's branch while that branch already exists or HEAD is detached
- **THEN** it fails naming the reason, and no change folder and no branch are created

#### Scenario: AC-CLI-006.9 Not on the base branch

- **WHEN** `new` runs on a branch other than the base branch
- **THEN** the output (and `--json` as `startedFrom`) names that branch; on the base branch it says nothing

### Requirement: REQ-CLI-007 close

`close` SHALL run validate first and refuse a change that doesn't pass, naming
the phases to go back to. With `--dry-run` it SHALL show the merge plan and
write nothing. When the change's module has no `architecture.md` in its docs
folder, `close` SHALL refuse before running validate, naming the missing file
and writing nothing, and `--dry-run` SHALL show the plan with that file named
as missing. `--no-run` SHALL be accepted only with `--dry-run`, because the
real close runs the project's commands before writing.

#### Scenario: AC-CLI-007.1 Dry run

- **WHEN** `close --dry-run` runs
- **THEN** it lists each capability's added, modified and removed requirements, and no file changes

#### Scenario: AC-CLI-007.2 no-run

- **WHEN** `close --no-run` runs without `--dry-run`
- **THEN** it fails and writes nothing; with `--dry-run` it is accepted

#### Scenario: AC-CLI-007.3 Validate fails

- **WHEN** the change doesn't pass validate
- **THEN** close fails with `does not pass validate` and `goBackTo`, and the change stays active

#### Scenario: AC-CLI-007.4 No architecture

- **GIVEN** a change whose module has no `docs/architecture.md`
- **WHEN** `close` runs, then `close --dry-run`
- **THEN** close fails naming `docs/architecture.md`, writes nothing and runs no command, and the change stays active; the dry run shows the merge plan and names `docs/architecture.md` as missing

### Requirement: REQ-CLI-008 diagrams

`diagrams` SHALL render the diagrams of a change (`--change`) or of a folder
inside the workspace (`--dir`), or list the themes (`--themes`) with the ones in
use and the d2 found. It requires one of these. `--check` SHALL only report the
diagrams' states and exit 1 when any is missing or stale. A relative `--dir` SHALL be
resolved from the workspace root, wherever the command runs. A folder outside
the workspace, or one that doesn't exist, SHALL be refused.

#### Scenario: AC-CLI-008.1 What to render

- **WHEN** `diagrams` runs with none of `--change`, `--dir` or `--themes`
- **THEN** it fails asking for `--change`

#### Scenario: AC-CLI-008.2 Themes

- **WHEN** `diagrams --themes` runs
- **THEN** it lists every theme with its number and whether it is dark, and the theme and dark theme in use

#### Scenario: AC-CLI-008.3 Check only

- **WHEN** `diagrams --check` runs and a diagram is stale
- **THEN** it exits 1 without rendering

#### Scenario: AC-CLI-008.4 A docs folder

- **WHEN** `diagrams --dir src/auth/docs` runs
- **THEN** that folder's diagrams are rendered and the folder is reported relative to the root

#### Scenario: AC-CLI-008.5 A folder outside the workspace

- **WHEN** `--dir` names a folder outside the workspace
- **THEN** it is refused with `is outside the workspace`

#### Scenario: AC-CLI-008.6 From a subfolder

- **GIVEN** a working directory inside a module of the workspace
- **WHEN** `diagrams --dir src/auth/docs` runs, the folder named relative to the workspace root
- **THEN** that folder's diagrams are rendered

#### Scenario: AC-CLI-008.7 A folder that doesn't exist

- **WHEN** `--dir` names a folder that doesn't exist
- **THEN** it fails with `no folder`, naming the folder relative to the root, and renders nothing

### Requirement: REQ-CLI-009 update

`update` SHALL bring the workspace's skills up to the running CLI. It refreshes
the tools saved in the config (`--tools` overrides them and is saved; with none
saved it uses the tools that have `specworks-…` skills installed, else `auto`,
as `skills` does, and saves them). It SHALL write only the files that differ or
are missing, printing `updated <path>` for each, and remove the stale ones,
printing `removed <path>`. When nothing needs a change, it SHALL write nothing
and print `skills up to date`. Run from a module, it SHALL update the workspace
root's skills.

#### Scenario: AC-CLI-009.1 Outdated skills

- **GIVEN** installed skills where one skill file was edited, another deleted, and a `specworks-propose` folder added
- **WHEN** `update` runs
- **THEN** it prints `updated` for the two files and `removed` for `specworks-propose`, and the skills state is then `current`

#### Scenario: AC-CLI-009.2 Already up to date

- **GIVEN** skills just installed
- **WHEN** `update` runs
- **THEN** it prints `skills up to date` and no installed file is rewritten

#### Scenario: AC-CLI-009.3 Keeps the installed tools

- **GIVEN** a project whose config saves no tools, with only Claude Code skills installed and a `.github/copilot-instructions.md`
- **WHEN** `update` runs
- **THEN** it refreshes the Claude Code skills, writes no Copilot skill or prompt file, and the config then saves `tools: [claude]`

#### Scenario: AC-CLI-009.4 From a module

- **WHEN** `update` runs inside a module's folder
- **THEN** the workspace root's skills are updated and the module gets no skills folder

#### Scenario: AC-CLI-009.5 Both tools, one folder

- **GIVEN** a project whose config saves `tools: [claude, copilot]` and whose skills were just installed
- **WHEN** `update` runs
- **THEN** it prints `skills up to date`, and there is no `specworks-…` skill in `.github/skills/`

### Requirement: REQ-CLI-010 merge

`specworks merge <branch> --change <ref>` SHALL merge the branch for the change
and print whether it merged and which files it resolved; with `--json` it SHALL
print `merged`, `branch` and `resolved`. A failure SHALL be an error value
(`{"error": ...}` under `--json`) with exit code 1, and a folder outside a git
repository SHALL be refused saying so.

#### Scenario: AC-CLI-010.1 A merged branch

- **WHEN** `merge <branch> --change <ref> --json` merges with `tasks.md` resolved
- **THEN** it exits 0 and prints `merged: true`, the branch and `resolved: [<path to tasks.md>]`, the path relative to the workspace root

#### Scenario: AC-CLI-010.2 A refused merge

- **WHEN** the merge is aborted on another conflict
- **THEN** it exits 1 with an error naming the conflicting files

#### Scenario: AC-CLI-010.3 Outside git

- **WHEN** the project is not in a git repository
- **THEN** it exits 1 with an error saying it needs a git repository, and nothing changes

### Requirement: REQ-CLI-011 finding

`specworks finding` SHALL write a change's findings (REQ-FLOW-016)
through `add <type> <text> --proposal <proposal> [--artifact <check artifact>]
[--suggestion <file> --lang <language>]`,
`decide <id> <decision>`, `done <id> --in <step> <text>` and
`close <id> <text>`, each with `--change` (the change's ref) and `--json`.
`add` SHALL write to the check artifact named by `--artifact` (`review` when
omitted); `decide`, `done` and `close` SHALL write to the check artifact
whose letter the ID starts with. `--suggestion` SHALL read the suggestion
from the file (`-` for standard input), `--lang` naming its fence's language
(`text` when omitted); a missing file SHALL be refused. Each SHALL print the finding as `specworks
cycle` reads it afterwards (its ID, open or done, and the step it is routed
to) and the path of the artifact it wrote, relative to the workspace root; a refusal
SHALL be an error (`{"error": …}` with exit 1 under `--json`) and change no
file.

#### Scenario: AC-CLI-011.1 The four commands

- **WHEN** `finding add`, `finding decide`, `finding done` and `finding close` run in turn on one change with `--json`
- **THEN** each exits 0 and prints the finding with its ID, state and step, and review.md's path relative to the workspace root

#### Scenario: AC-CLI-011.2 A refusal

- **WHEN** `finding decide R9 "accepted: x"` runs for a finding that does not exist, with `--json`
- **THEN** it prints `{"error": …}` naming R9, exits 1, and review.md is unchanged

#### Scenario: AC-CLI-011.3 A finding in validation.md

- **WHEN** `finding add code-gap "x" --proposal "back to code: y" --artifact validation --json`, then `finding close V1 "passes" --json` run on one change
- **THEN** both exit 0 and print V1 with validation.md's path relative to the workspace root, and review.md is not created

#### Scenario: AC-CLI-011.4 An unknown artifact

- **WHEN** `finding add code-gap "x" --proposal "back to code: y" --artifact tasks --json` runs
- **THEN** it prints `{"error": …}` naming the check artifacts, exits 1, and no file changes

#### Scenario: AC-CLI-011.5 A suggestion from a file

- **WHEN** `finding add code-gap "x" --proposal "back to code: y" --artifact inspection --suggestion fix.diff --lang diff --json` runs, then the same with a file that does not exist
- **THEN** the first exits 0 and inspection.md holds the file's text under `**Suggestion**:` in a `diff` fence; the second prints `{"error": …}` naming the file, exits 1, and no file changes

### Requirement: REQ-CLI-012 commit

`specworks commit --change <ref>` SHALL commit the change's phase
(REQ-PROJ-024), the active change of that name or, when there is none, the
newest archived one, with `--half test|code` for the half of implement and
`--message` for the text after the subject's prefix (REQ-PROJ-036),
`--trailer` (repeatable) for the trailers and `--json`. It SHALL print the
commit's short hash and subject, the files committed, and the files left out,
each relative to the workspace root; under `--json` it SHALL return them as
`commit` (null when nothing was committed), `subject`, `committed`, `leftOut`
and `alreadyDirty`. With
telemetry `on`, after committing it SHALL send the change's unsent events
(REQ-INTEG-009) and print how many were sent, or why they were not and how
many are queued, with the hint `specworks telemetry push`; under `--json` as
`telemetry` (`sent`, `queued`, `reason`), null when telemetry is not `on`. A
failure to send SHALL NOT change its exit code. A refusal
SHALL be an error (`{"error": …}` with exit 1 under `--json`).

#### Scenario: AC-CLI-012.1 A commit

- **WHEN** `commit --change add-login --trailer "Co-Authored-By: A <a@x>" --json` runs with phase files changed
- **THEN** it exits 0 and returns the commit, the committed and left-out paths relative to the workspace root, and `git log` shows the subject and trailer

#### Scenario: AC-CLI-012.2 Nothing to commit

- **WHEN** `commit --change add-login --json` runs with nothing changed since the record
- **THEN** it exits 0 with `commit` null and an empty `committed`

#### Scenario: AC-CLI-012.3 An unknown change

- **WHEN** `commit --change nope --json` runs
- **THEN** it prints `{"error": …}` naming `nope` and exits 1, when `nope` is neither an active nor an archived change

#### Scenario: AC-CLI-012.4 An archived change

- **GIVEN** a change `add-login` that close has just archived
- **WHEN** `commit --change add-login --json` runs
- **THEN** it exits 0 and returns the commit with the subject `add-login: close`

#### Scenario: AC-CLI-012.5 Events sent after the commit

- **GIVEN** telemetry `on` with a server that accepts every batch, and a change with unsent events
- **WHEN** `commit --change add-login --json` runs
- **THEN** it exits 0, the commit holds neither `events.jsonl` nor `events.sent`, and `telemetry` has `queued` 0 and `sent` counting every unsent event, the `commit` event included

#### Scenario: AC-CLI-012.6 Langfuse unreachable

- **GIVEN** telemetry `on` with a server that answers 500
- **WHEN** `commit --change add-login` runs with phase files changed
- **THEN** it exits 0, the commit is made, and the output says the events were not sent, how many are queued, and `specworks telemetry push`

#### Scenario: AC-CLI-012.7 Telemetry not on

- **GIVEN** a config with no `telemetry` block
- **WHEN** `commit --change add-login --json` runs
- **THEN** `telemetry` is null and no request is made

#### Scenario: AC-CLI-012.8 The half and a message

- **GIVEN** a change `add-login` in implement with changed files
- **WHEN** `commit --change add-login --half code --message "cycle 2" --json` runs
- **THEN** it exits 0 and `subject` is `add-login: implement (code) - cycle 2`, as `git log` shows

#### Scenario: AC-CLI-012.9 No half in implement

- **GIVEN** a change `add-login` in implement with changed files
- **WHEN** `commit --change add-login --json` runs
- **THEN** it prints `{"error": …}` naming `--half test` and `--half code`, exits 1, and no commit is made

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

### Requirement: REQ-CLI-014 Creating a capability's code folder

`capability add` with `--create` SHALL, once the capability is registered,
create its code folder (the path relative to the owning module's root) with
an empty `.gitkeep` when the folder does not exist, and say so in its output:
the `.gitkeep` path relative to the workspace root, or none when nothing was
created. A folder that exists SHALL be left unchanged. A path that exists as
a file SHALL be refused before the config is written. When `capability add`
refuses for any reason, nothing SHALL be created. Without `--create`, no
folder or file SHALL be created.

#### Scenario: AC-CLI-014.1 A missing folder created

- **WHEN** `capability add auth --path src/auth --create --json` runs and `src/auth` does not exist
- **THEN** `src/auth/.gitkeep` exists and is empty, the capability is registered, and the output names `src/auth/.gitkeep` as created

#### Scenario: AC-CLI-014.2 An existing folder left as it is

- **GIVEN** a folder `src/auth` holding a file
- **WHEN** `capability add auth --path src/auth --create --json` runs
- **THEN** the capability is registered, no `.gitkeep` is added, the folder's files are unchanged, and the output names nothing as created

#### Scenario: AC-CLI-014.3 In a module

- **GIVEN** module `billing` at `services/billing`
- **WHEN** `capability add invoices --path src/invoices --module billing --create` runs from the top level
- **THEN** `services/billing/src/invoices/.gitkeep` exists and the capability is registered in billing's config

#### Scenario: AC-CLI-014.4 A refused capability creates nothing

- **GIVEN** a capability already using the ID prefix `AUTH`
- **WHEN** `capability add auth2 --path src/auth2 --prefix AUTH --create` runs
- **THEN** it is refused, `src/auth2` does not exist, and the config is unchanged

#### Scenario: AC-CLI-014.5 A path that is a file

- **GIVEN** a file `src/auth`
- **WHEN** `capability add auth --path src/auth --create --json` runs
- **THEN** it prints `{"error": ...}` naming `src/auth`, exits 1, the file is unchanged, and the config is unchanged

#### Scenario: AC-CLI-014.6 Without --create

- **WHEN** `capability add auth --path src/auth` runs and `src/auth` does not exist
- **THEN** the capability is registered and `src/auth` still does not exist

### Requirement: REQ-CLI-015 Staying on the branch

`new` SHALL create the change's branch when the workspace's
`branch_per_change` is true and stay on the current branch when it is false;
`--branch` SHALL create it and `--no-branch` SHALL stay, whatever the
setting. When it stays, the output SHALL name the branch it stayed on (none
with a detached HEAD), and `branch` SHALL be
null.

#### Scenario: AC-CLI-015.1 The setting is false

- **GIVEN** `branch_per_change: false` and HEAD on `work`
- **WHEN** `new add-login --json` runs
- **THEN** HEAD is still on `work`, no branch `add-login` exists, and the output has `branch` null and `stayedOn` `work`

#### Scenario: AC-CLI-015.2 branch overrides false

- **GIVEN** `branch_per_change: false`
- **WHEN** `new add-login --branch` runs
- **THEN** the branch `add-login` is created and checked out

#### Scenario: AC-CLI-015.3 no-branch overrides true

- **GIVEN** no `branch_per_change` in the config
- **WHEN** `new add-login --no-branch --json` runs
- **THEN** HEAD is still on its branch, and the output has `branch` null and `stayedOn` naming it

#### Scenario: AC-CLI-015.4 No setting, no flag

- **GIVEN** no `branch_per_change` in the config
- **WHEN** `new add-login --json` runs
- **THEN** the branch `add-login` is created and checked out, and `stayedOn` is null

#### Scenario: AC-CLI-015.5 The text output

- **GIVEN** `branch_per_change: false` and HEAD on `work`
- **WHEN** `new add-login` runs
- **THEN** the output has a line `stayed on work`

#### Scenario: AC-CLI-015.6 Staying on a detached HEAD

- **GIVEN** `branch_per_change: false` and a detached HEAD
- **WHEN** `new add-login --json` runs
- **THEN** the change is created, HEAD is still detached, and the output has `branch` and `stayedOn` null

### Requirement: REQ-CLI-016 spec find

`spec find <term>...` SHALL print each living requirement REQ-SPECS-016
finds, one line per requirement with its capability ref, ID, title and the
matching line's `path:line`, the path relative to the workspace root, and
`no requirement mentions <terms>` when there is none. Under `--json` it
SHALL print `{"terms": [...], "matches": [...]}` with each match's
`capability`, `id`, `title`, `path`, `line` and `text`. For each broad term
(REQ-SPECS-016) it SHALL also print a warning naming the term, how many of
how many requirements it matched, and to try a narrower term, and under
`--json` list it in `broad` with `term`, `matches` and `of`; `broad` SHALL be
empty when no term is broad. With no term it
SHALL be refused.

#### Scenario: AC-CLI-016.1 Matches as text

- **WHEN** `spec find "config set"` runs and two requirements mention it
- **THEN** it prints two lines, each with the capability, the ID, the title and `path:line`

#### Scenario: AC-CLI-016.2 Matches as JSON

- **WHEN** `spec find --json "config set"` runs
- **THEN** it prints `terms` and `matches`, each match with `capability`, `id`, `title`, `path` relative to the workspace root, `line` and `text`

#### Scenario: AC-CLI-016.3 No match

- **WHEN** `spec find nothing-like-this` runs
- **THEN** it prints `no requirement mentions nothing-like-this` and exits 0; under `--json` `matches` is empty

#### Scenario: AC-CLI-016.4 No term

- **WHEN** `spec find --json` runs with no term
- **THEN** it prints `{"error": ...}` and exits 1

#### Scenario: AC-CLI-016.5 A broad term

- **GIVEN** a workspace where `token` is mentioned by more than half of the living requirements
- **WHEN** `spec find token` runs, then `spec find --json token`
- **THEN** it lists the matches and a warning naming `token` with its count, and exits 0; under `--json` `broad` holds `token` with `matches` and `of`, and is empty for a narrow term

### Requirement: REQ-CLI-017 Events the commands record

When telemetry is opted in (REQ-PROJ-030), each command below that acts on a
change SHALL record one event for it once it has run, whether its check passed
or failed, with `ms`, its duration in milliseconds, and only these fields:
`new` (none); `phase` (`from`, `to`); `start` (`to`, `started`); `gate`
(`gate`, `passed`, `failed`: the names of the failed checks); `run` with
`--change` (`key`, `exitCode`); `finding add|decide|done|close` (`action`,
`id`, `type`, `step`); `cycle` (`phases`, `open`: the number of open findings);
`validate` (`verdict`, `critical`, `warnings`); `commit` (`committed`: the
number of files, `made`: whether a commit was created); `close` (`merged`: the
number of capabilities); `abandon` (none). A command refused with an error
SHALL record nothing. No event SHALL hold text from a file, a finding, a reason
or a command's output.

#### Scenario: AC-CLI-017.1 A failed gate

- **GIVEN** a project with `telemetry.langfuse: true` and a change whose `gate specify` fails on one check
- **WHEN** `gate specify --change <ref>` runs
- **THEN** it exits 1 and the change's `events.jsonl` ends with a `gate` event with `gate` `specify`, `passed` false, `failed` naming that check, and `ms`

#### Scenario: AC-CLI-017.2 Each command's event

- **GIVEN** a project with `telemetry.langfuse: true`
- **WHEN** `new`, `phase`, `start`, `run test --change`, `finding add`, `cycle`, `validate`, `commit`, `close` and `abandon` run on changes
- **THEN** each adds one event of its name with exactly the fields listed for it, plus `at`, `phase` and `ms`

#### Scenario: AC-CLI-017.3 No content

- **GIVEN** a project with `telemetry.langfuse: true`
- **WHEN** `finding add code-gap "secret text" --proposal "other text"` and `abandon --reason "why text"` run
- **THEN** no line of `events.jsonl` holds `secret text`, `other text` or `why text`

#### Scenario: AC-CLI-017.4 A refused command

- **GIVEN** a project with `telemetry.langfuse: true`
- **WHEN** `phase nowhere --change <ref>` is refused
- **THEN** the change's `events.jsonl` is unchanged

#### Scenario: AC-CLI-017.5 Telemetry off

- **GIVEN** a project with no `telemetry` block
- **WHEN** `new`, `gate` and `commit` run
- **THEN** no change folder holds `events.jsonl`

### Requirement: REQ-CLI-018 telemetry push

`specworks telemetry push --change <ref>` SHALL send the change's unsent
events (REQ-INTEG-009), the active change of that name or, when there is none,
the newest archived one, and print how many were sent and how many are still
queued; under `--json` as `sent`, `queued` and `reason` (null when all were
sent). It SHALL exit 1 when events are still queued after it. With telemetry
`off` or `keys missing`, it SHALL be refused naming the reason, and send
nothing.

#### Scenario: AC-CLI-018.1 Sent

- **GIVEN** telemetry `on` with a server that accepts every batch, and a change with 3 unsent events
- **WHEN** `telemetry push --change <ref> --json` runs
- **THEN** it exits 0 with `sent` 3, `queued` 0 and `reason` null

#### Scenario: AC-CLI-018.2 Still queued

- **GIVEN** telemetry `on` with a server that answers 500, and a change with 3 unsent events
- **WHEN** `telemetry push --change <ref> --json` runs
- **THEN** it exits 1 with `sent` 0, `queued` 3 and a reason naming the status

#### Scenario: AC-CLI-018.3 Not configured

- **WHEN** `telemetry push --change <ref> --json` runs with telemetry `off`, or opted in without `SPECWORKS_LANGFUSE_SECRET_KEY`
- **THEN** it prints `{"error": …}` saying telemetry is off, or naming the missing key, exits 1, and makes no request

### Requirement: REQ-CLI-019 A change's telemetry IDs

`status --json` SHALL show, for an active or archived change, `telemetry`
with its `traceId` and `sessionId` (REQ-PROJ-031), whether or not telemetry
is opted in. For a change in a module, `sessionId` SHALL be the change's
module-qualified ref.

#### Scenario: AC-CLI-019.1 The IDs

- **GIVEN** a change `add-login`
- **WHEN** `status --change add-login --json` runs, before and after it is archived
- **THEN** both show `telemetry` with the same `traceId` and `sessionId` `add-login`

#### Scenario: AC-CLI-019.2 A change in a module

- **GIVEN** a change `cleanup` at the top level and a change `cleanup` in module `billing`, created at the same time
- **WHEN** `status --change billing:cleanup --json` and `status --change cleanup --json` run
- **THEN** the first shows `sessionId` `billing:cleanup`, the second `cleanup`, and their `traceId` values differ

### Requirement: REQ-CLI-020 reopen

`specworks reopen --change <ref> --reason "<why>" [--phase <phase>]` SHALL move
a closed change back to the active changes (REQ-PROJ-033), in the phase given
(`review` by default), recording the reason (REQ-PROJ-034), and print where the
change is and its phase; under `--json` it SHALL print the change with its
`reopened` entries. It SHALL need `--reason`. It SHALL refuse, with an error
naming why and exit 1, a change that is active, unknown or abandoned, and a
phase it cannot take. It SHALL change no branch, make no commit, and touch no
living spec: the change is committed afterwards like any phase.

#### Scenario: AC-CLI-020.1 Reopening

- **GIVEN** a closed change `add-x`
- **WHEN** `reopen --change add-x --reason "CI lint failed"` runs
- **THEN** the change is in `.specworks/changes/active/add-x` in phase `review`, the output names that path and phase, and `--json` holds the `reopened` entry with the reason

#### Scenario: AC-CLI-020.2 A phase

- **GIVEN** a closed change `add-x`
- **WHEN** `reopen --change add-x --reason "scope changed" --phase refine` runs
- **THEN** the change is in phase `refine`

#### Scenario: AC-CLI-020.3 The reason is needed

- **GIVEN** a closed change `add-x`
- **WHEN** `reopen --change add-x` runs without `--reason`, and again with `--reason "  "`
- **THEN** each fails, and the change is still archived

#### Scenario: AC-CLI-020.4 Refused

- **GIVEN** an active change, an abandoned change and a closed change
- **WHEN** `reopen` names the active one, the abandoned one, a name no change has, and the closed one with `--phase done`
- **THEN** each exits 1 with an error naming the reason (under `--json` as `{"error": ...}`), and no change moves

#### Scenario: AC-CLI-020.5 Git and the living docs untouched

- **GIVEN** a repository with a closed change on its own branch
- **WHEN** `reopen` runs
- **THEN** the checked-out branch and the commit are the same, and no living spec or requirements.md changed

#### Scenario: AC-CLI-020.6 Committed afterwards

- **GIVEN** a reopened change
- **WHEN** `commit --change <ref>` runs
- **THEN** the commit holds the files of the active folder and the removal of the archive folder, and reports nothing of them as already dirty

### Requirement: REQ-CLI-021 status shows a reopen

`status` SHALL show a change that has been reopened with its latest reason, and
`--json` SHALL carry every `reopened` entry (when, reason, phase) in the
change; a change never reopened SHALL have no `reopened` in its `--json`.

#### Scenario: AC-CLI-021.1 A reopened change

- **GIVEN** a change reopened with the reason `CI lint failed`
- **WHEN** `status --change <ref>` runs
- **THEN** its text says it was reopened and why, and `--json` holds the entry

#### Scenario: AC-CLI-021.2 Never reopened

- **GIVEN** a change never reopened
- **WHEN** `status --change <ref> --json` runs
- **THEN** the change has no `reopened`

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

### Requirement: REQ-CLI-023 login

`specworks login copilot [--local | --global] [--force] [--ghe-host <host>]
[--json]` SHALL log in to GitHub Copilot (REQ-HARNESS-011) so that the harness
needs no key (REQ-HARNESS-012). The scope SHALL be global unless `--local` is
given; `--local` and `--global` together SHALL be a usage error, and `--local`
SHALL need a project and answer as REQ-CLI-001 does when there is none. The
verification address and the one-time code SHALL go to stderr, so that stdout
holds only the result. The result SHALL be `{"provider": "copilot", "scope":
"global" | "local", "reused": true | false}` with `--json`, or one line saying
the login was made or reused, without it. A provider other than `copilot` SHALL
fail naming `copilot`. Without the `harness` extra, it SHALL fail saying to
install `specworks[harness]`. Every failure SHALL be an error as REQ-CLI-001
describes, and no token SHALL appear in any output. No other command SHALL
import what login needs.

#### Scenario: AC-CLI-023.1 A global login by default

- **GIVEN** no stored login and a device flow that is authorised
- **WHEN** `specworks login copilot --json` runs, in a folder that is not a project
- **THEN** it exits 0 with `{"provider": "copilot", "scope": "global", "reused": false}`

#### Scenario: AC-CLI-023.2 A local login

- **GIVEN** a project and a device flow that is authorised
- **WHEN** `specworks login copilot --local --json` runs
- **THEN** it exits 0 with scope `local`, and the project's folder holds no new file

#### Scenario: AC-CLI-023.3 A login that exists is reused

- **GIVEN** a stored global login that still works
- **WHEN** `specworks login copilot --json` runs
- **THEN** it exits 0 with `"reused": true`, no device flow starts, and without `--json` the line says the login was reused

#### Scenario: AC-CLI-023.4 A forced login

- **GIVEN** a stored global login that still works
- **WHEN** `specworks login copilot --force --json` runs
- **THEN** a device flow runs and the result has `"reused": false`

#### Scenario: AC-CLI-023.5 The prompt on stderr

- **WHEN** `specworks login copilot --json` runs a device flow
- **THEN** stderr holds the verification address and the code, and stdout is one JSON document that holds neither

#### Scenario: AC-CLI-023.6 Both scopes

- **WHEN** `specworks login copilot --local --global` runs
- **THEN** it exits with the command line's usage error, and no flow starts

#### Scenario: AC-CLI-023.7 Local needs a project

- **WHEN** `specworks login copilot --local --json` runs where no specworks config is found
- **THEN** it exits 1 and its JSON has `"root": null`, and no flow starts

#### Scenario: AC-CLI-023.8 Another provider

- **WHEN** `specworks login github` runs
- **THEN** it exits 1 with an error naming `copilot`

#### Scenario: AC-CLI-023.9 A flow that fails

- **GIVEN** a device flow that is denied
- **WHEN** `specworks login copilot --json` runs
- **THEN** it exits 1 with `{"error": …}`, and no token appears in the output

#### Scenario: AC-CLI-023.10 Without the extra

- **GIVEN** the harness's dependencies cannot be imported
- **WHEN** `specworks login copilot` runs
- **THEN** it exits 1 and stderr says to install `specworks[harness]`

#### Scenario: AC-CLI-023.11 Other commands stay light

- **WHEN** `import specworks` and `specworks --help` run without the extra
- **THEN** they succeed, and neither chatinho, deepagents nor what login needs is imported

### Requirement: REQ-CLI-024 validate --write

`specworks validate --write` SHALL validate the change and write its
validation.md (REQ-FLOW-019), printing the verdict as validate does and the
path of validation.md relative to the workspace root (`"path"` under
`--json`). It SHALL exit 1 on FAIL, as validate does, after writing.
Without `--write`, `specworks validate` SHALL write no file.

#### Scenario: AC-CLI-024.1 Writing on FAIL

- **WHEN** `specworks validate --write --json` runs on a change with an open `[code]` task
- **THEN** it exits 1, prints the FAIL verdict and `.specworks/changes/active/<name>/validation.md` as its path, and that file holds a finding routed to code

#### Scenario: AC-CLI-024.2 Writing on PASS

- **WHEN** `specworks validate --write` runs on a change that passes
- **THEN** it exits 0 and validation.md says `None.` under Findings

#### Scenario: AC-CLI-024.3 No write without the flag

- **WHEN** `specworks validate` runs without `--write` on a change that fails
- **THEN** it exits 1 and no validation.md is created

### Requirement: REQ-CLI-025 status shows inspection notes

`status` of a closed change with open inspection notes (REQ-FLOW-020)
SHALL show them by turn, each turn with its IDs and the skill to run:
`/specworks-reopen <ref>` for the author's, `/specworks-inspect <ref>` for the
reviewer's. `--json` SHALL carry them in the change as `inspection`, with
`author` and `reviewer` lists of `{id, step}`, each list present only when it
has a note. An active change, an abandoned change, and a closed change with
no open note, SHALL have no `inspection`.

#### Scenario: AC-CLI-025.1 Notes for the author

- **GIVEN** a closed change `xpto` whose archived inspection.md has open I1 (code-gap) and I2 (question)
- **WHEN** `status --change xpto` runs, with and without `--json`
- **THEN** the text names I1 and I2 for the author with `/specworks-reopen xpto`, and the JSON has `inspection.author` `[{id: I1, step: code}, {id: I2, step: review}]` and no `inspection.reviewer`

#### Scenario: AC-CLI-025.2 A note for the reviewer

- **GIVEN** a closed change `xpto` whose archived I1 has `done in review:` and is still open
- **WHEN** `status --change xpto --json` runs
- **THEN** `inspection.reviewer` is `[{id: I1, step: inspect}]`, there is no `inspection.author`, and the text names I1 for the reviewer with `/specworks-inspect xpto`

#### Scenario: AC-CLI-025.3 Nothing open, or an active change

- **GIVEN** a closed change whose inspection.md has only done findings, a closed change with no inspection.md, and an active change with an open I1
- **WHEN** `status --change <ref> --json` runs for each
- **THEN** none has `inspection`, and the text of none names an inspection turn

#### Scenario: AC-CLI-025.4 An abandoned change

- **GIVEN** an abandoned change `dropped` whose archived inspection.md has an open I1 (code-gap)
- **WHEN** `status --change dropped` runs, with and without `--json`
- **THEN** the JSON has no `inspection`, and the text names no inspection turn and no `/specworks-reopen`

### Requirement: REQ-CLI-026 list --archived shows inspection notes

`list --archived` SHALL give each closed change with open inspection notes
the same `inspection` as `status` (REQ-CLI-025) in `--json`, and in its text
line the number of notes for each turn that has any; other rows, abandoned
changes' included, SHALL be unchanged.

#### Scenario: AC-CLI-026.1 A row with notes

- **GIVEN** two closed changes, `xpto` with open I1 and I2 for the author and one note for the reviewer, and `other` with no inspection.md
- **WHEN** `list --archived` runs, with and without `--json`
- **THEN** `xpto`'s row has `inspection` with two author notes and one reviewer note, and its line says 2 for the author and 1 for the reviewer; `other`'s row has no `inspection` and its line is as before

#### Scenario: AC-CLI-026.2 An abandoned row

- **GIVEN** an abandoned change `dropped` whose archived inspection.md has an open I1
- **WHEN** `list --archived` runs, with and without `--json`
- **THEN** `dropped`'s row has no `inspection`, and its line has no `inspection:` suffix

### Requirement: REQ-CLI-027 context lists inspected changes

`context` SHALL show `inspected`: the closed changes of the current module
(every module with `--all`) that have open inspection notes, each as its
change row with `inspection` (REQ-CLI-025); an empty list when there is none.
An abandoned change SHALL never be listed. `changes` SHALL keep listing
active changes only. The text output SHALL list each inspected change with
the skill its notes wait for.

#### Scenario: AC-CLI-027.1 An inspected change

- **GIVEN** no active change and a closed change `xpto` with an open I1 for the author
- **WHEN** `context --json` runs
- **THEN** `changes` is empty and `inspected` holds `xpto` with its `path` in the archive and `inspection.author` `[{id: I1, step: code}]`; the text output lists `xpto` with `/specworks-reopen xpto`

#### Scenario: AC-CLI-027.2 Nothing inspected

- **GIVEN** closed changes with no open inspection note
- **WHEN** `context --json` runs
- **THEN** `inspected` is an empty list

#### Scenario: AC-CLI-027.3 Other modules

- **GIVEN** a module `billing` with a closed change `inv` that has an open I1, and the current module is the top level
- **WHEN** `context --json` runs without and with `--all`
- **THEN** `inspected` is empty without `--all`, and holds `billing:inv` with `--all`

#### Scenario: AC-CLI-027.4 An abandoned change

- **GIVEN** an abandoned change `dropped` with an open I1 for the author, and a closed change `xpto` with an open I1
- **WHEN** `context --json` runs
- **THEN** `inspected` holds `xpto` only, and the text output does not name `dropped`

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
