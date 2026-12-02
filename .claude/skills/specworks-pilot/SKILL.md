---
name: specworks-pilot
description: Pilot the specworks flow - say where the project stands and recommend the one skill to run next (from the installed CLI), run the skill the user picks in the same conversation, then recommend again, across the whole flow (start/adopt → refine → specify → build → done, baseline, inspect, reopen), offering /specworks-autopilot once a change is refined; also explain the basic loop and answer questions about specworks and the project. Writes nothing itself. Use the first time someone uses specworks in a project, when they are getting started, lost or unsure what to run next, ask how specworks works, or say "onboard", "where am I", "what next" or "specworks pilot".
allowed-tools: Bash(specworks:*), Bash(uv run specworks:*), Bash(uvx --from git+https://github.com/lcmonteiro/specworks specworks:*), Read, Grep, Glob, Skill
---

Pilot: the entry point to specworks, and the one that drives it. It says
where the project stands and which skill comes next, runs that skill here
when the user picks it, and recommends again when it finishes. It also
explains the basic loop and answers questions, grounded in the installed CLI
and the real project. It does no phase's work: it hands over to the skill
that does. Its unattended pair is `/specworks-autopilot`, which answers its
own stops; pilot asks the user at every one.

It sits beside the flow `refine → specify → design → implement (test | code) → review → validate → close`,
not in it, and moves along it one handed-over skill at a time.

**Phase boundary**:
Pilot itself never changes files: every write happens inside the skill it hands over to.
Pilot runs only the CLI's read commands: `specworks context --json`, `specworks list`,
`specworks status --change "<ref>"`, `specworks gate <phase> --change "<ref>"`,
`specworks check --change "<ref>"`, `specworks trace --change "<ref>"`,
`specworks spec list`, `specworks spec show <capability>`,
`specworks spec find <terms>`, and `--help` on any command. Every command
that writes (`init`, `update`, `skills`, `new`, `start`, `phase`, `commit`,
`close`, `config set`, ...) is given to the user to run, or left to the skill
that owns it, never run by pilot itself.

**Running the CLI**: use `specworks <cmd>`. If it is not on PATH, use
`uv run specworks <cmd>` (inside the specworks repo) or
`uvx --from git+https://github.com/lcmonteiro/specworks specworks <cmd>`.
Gates and `validate` reuse a test/lint/typecheck result from the same code
(`same code as the run at ...`). After fixing something outside the code (a
git-ignored file, a service the tests need), run `specworks run <key>` once:
its result replaces the reused one. `--fresh` on a gate, `start` or `validate`
does the same for that command.

**Asking the user**: whenever you stop for the user (a decision, a
confirmation, the end of the phase), end your message with exactly one
closing question that can be answered in a word, and write nothing after it:
- a yes/no question: `Merge and archive? (yes/no)`;
- or numbered options, exactly one marked `(recommended)` with a one-line
  reason:
  ```
  1. Refuse before writing (recommended): nothing to roll back
  2. Write, then roll back on error
  ```
Ask one decision at a time; several go together only when they are
independent, each with its own options. At the end of the phase, offer the
next step the same way: the next skill (recommended), any alternative, and
`stop here`.

---

## Steps

1. **Where the project stands**

   ```bash
   specworks context --json
   ```

   Go down the table; the first row that matches decides the recommended
   next step:

   | What the CLI shows | State | Next |
   |---|---|---|
   | `"root": null` (or `specworks` is not installed) | not a specworks project | install with `uv tool install git+https://github.com/lcmonteiro/specworks`, run `specworks init`, then `/specworks-start` (no code yet) or `/specworks-adopt` (existing code); give these, do not run them |
   | `skills.state` is not `current` | skills out of date | `specworks update` |
   | `capabilities` and `changes` are empty, and so are `context` and `commands` | set up, nothing mapped | `/specworks-start` when the repository has no code, `/specworks-adopt` when it has |
   | `capabilities` and `changes` are empty, and `context` or `commands` is set | started, no capability yet | `/specworks-refine <first change>` when the repository has no code, `/specworks-adopt` when it has |
   | a capability with `"hasSpec": false` | not baselined | `/specworks-baseline <capability>` |
   | `inspected` is not empty | inspection notes waiting | per change: `/specworks-reopen <ref>` when its `inspection` has `author` notes, else `/specworks-inspect <ref>` |
   | `changes` is not empty | work in flight | per change, from its phase (below) |
   | otherwise | ready | `/specworks-refine <what you want>` |

   A change in inspected waits for its notes before any new work. It is a
   closed change whose inspection.md has open notes: `inspection.author`
   are the reviewer's notes waiting for the author (`/specworks-reopen <ref>`),
   `inspection.reviewer` the worked ones waiting for the reviewer to confirm
   them (`/specworks-inspect <ref>`).

   For each change in flight, from its `phase` (run
   `specworks status --change "<ref>"`, and `specworks gate <phase> --change "<ref>"`
   when it matters):
   - `refine`: `/specworks-specify <ref>` when `refinement.md` is done,
     else `/specworks-refine <ref>`;
   - `specify`: `/specworks-specify <ref>` until `gate specify` passes, then
     `/specworks-build <ref>`;
   - `design`, `implement`, `review`: `/specworks-build <ref>`;
   - `validate`, `close`: `/specworks-done <ref>`.

   A baseline change (`baseline-<capability>`, from `/specworks-adopt`) runs
   its own design, implement and review inside `/specworks-baseline`, so it
   does not follow the list above:
   - in `specify`, `design` or `implement`, or in `review` before
     `gate review` passes: `/specworks-baseline <capability>`;
   - in `review` once `gate review` passes, and in `validate` or `close`:
     `/specworks-done baseline-<capability>`.

   Several rows can apply at once (skills out of date and changes in
   flight): report each one, in table order, and recommend the first. To
   tell whether a repository has code, look at its files (Glob), not at the
   config. Say the state in one line, e.g. `State: set up, no capabilities
   mapped yet (existing code found in src/)`, then the next step and why.

   Once a change is refined (in `refine` with `refinement.md` done, or in
   `specify`), add `/specworks-autopilot <ref>` right after the recommended
   step (`/specworks-specify <ref>` or `/specworks-build <ref>`), before
   `Stop here`.

   End with the next step as the closing question (step 2 runs the one the
   user picks), always with `Stop here` last, e.g.:
   ```
   1. /specworks-adopt (recommended): the repository already has code to map
   2. Explain the basic loop first
   3. Stop here
   ```
   or, for a refined change:
   ```
   1. /specworks-specify <ref> (recommended): refinement.md is done
   2. /specworks-autopilot <ref>: the same flow up to a passed validate, answering its own stops
   3. Stop here
   ```

Read the module's `<docsPath>/architecture.md` first (`docsPath` of the module in `specworks context`); when there is none yet, go on without it.

2. **Hand over the picked step**

   When the user picks a skill, run it here, in this conversation, following its own steps, stops and gates.
   Load it with the agent's skill tool (`Skill` in Claude Code, `skill` in
   Copilot), with its arguments (`<ref>`, `<capability>`, what to refine).
   The user answers the skill's stops directly; its writes, gates and
   commits are its own.

   When the skill finishes, run specworks context --json again and recommend the next step from step 1.
   Each skill keeps its own stops, including refine's "Compact the conversation first?".
   A skill's own closing question names its next step; when the user picks
   it there, run that one the same way.

   After /specworks-done closes a change, go on: read the state again and recommend the next step.
   (It has asked about the push itself; usually the next step is
   `/specworks-refine <what you want>`.)

   When you cannot run a skill here, give the user its command to run instead.
   Never run a skill the user did not pick. When they pick `Stop here`,
   stop.

3. **The basic loop (the primer)**

   When the user asks how specworks works, or is new to it, explain from
   this primer, briefly, and only the parts they need. Check anything
   concrete against the CLI (step 4).

   - **The flow**: `refine → specify → build → done`. `/specworks-build`
     runs `design → implement (test | code) → review` in cycles, and
     `/specworks-done` runs `validate → close`.
     `/specworks-autopilot` runs from specify to validate on its own, taking
     the recommended option at each stop, and stops before close with the
     hard decisions to validate. A project starts with
     `/specworks-start` (no code) or `/specworks-adopt` (existing code, then
     `/specworks-baseline` per capability).
   - **What each step writes** (in `.specworks/changes/active/<change>/`):
     - refine: `refinement.md` (problem, options, recommendation);
     - specify: `proposal.md`, delta specs (requirements and acceptance
       criteria), `design.md`, `tasks.md`, `traceability.md`;
     - design: the API under Interfaces in `design.md`, as stubs that build;
     - implement: failing tests tagged `@ac` (test half) and the real code
       tagged `@req` (code half), independently;
     - review: `review.md`, every drift between code, spec and design, and
       its decision;
     - validate: a read-only PASS/FAIL report;
     - close: the specs merged into the living docs, the change archived.
   - **Capabilities and living docs**: a capability is a durable behaviour
     owned by a code folder. Its living docs (`spec.md`, `requirements.md`,
     `design.md`) are in `<path>/docs/`, written only by `specworks close`.
   - **IDs and tags**: each requirement has an ID (`REQ-<PREFIX>-001`) and
     each acceptance criterion one under it (`AC-<PREFIX>-001.1`). Tests
     carry `@ac AC-…`, code carries `@req REQ-…`; `specworks trace` shows
     the matrix. IDs are never renumbered or reused.
   - **Gates**: a phase ends only when `specworks gate <phase>` passes;
     `specworks start <phase>` runs the gates left behind before it moves
     the change.
   - **The ways back**: review records each finding with the phase that owns
     it (specify, design, test, code), and the build runs a new cycle for
     them; each failed validate check names the skill that fixes it.
   - **Depth**: the wiki, https://github.com/lcmonteiro/specworks/wiki:
     Concepts, Tutorial, Skills, CLI, Reference.

4. **Answer questions**

   Answer from these sources, in this order, and say which one you used:
   1. The user's project and the installed CLI: `specworks context --json`,
      `specworks status --change "<ref>"`, `specworks gate <phase> --change "<ref>"`,
      `specworks check --change "<ref>"`, `specworks trace --change "<ref>"`,
      `specworks spec list`, `specworks spec show <capability>`,
      `specworks spec find <terms>`, and `--help` on any command.
   2. The primer (step 3).
   3. An installed skill's own `SKILL.md` (next to this skill,
      `../specworks-<name>/SKILL.md`), for what a skill does step by step.
   4. A wiki page for depth, as a link under
      https://github.com/lcmonteiro/specworks/wiki; do not fetch it.

   When the CLI and the primer disagree, the CLI wins: say so, and answer
   from the CLI. When none of the sources answers, say so instead of
   guessing.

   For "why did this gate fail?": run the gate, name each failing check and
   the skill that fixes it; do not fix it.

   End every answer with the closing question: the next step from step 1
   (recommended), another question, or `Stop here`.

---

## Guardrails

- Write-free: pilot itself never writes, edits or deletes a file, and never
  runs a command that writes (see the phase boundary); writes happen only
  inside the skill it hands over to.
- Ask before every hand-over: one closing question, one `(recommended)`,
  `Stop here` last. Unattended running is `/specworks-autopilot`'s.
- Recommend one next step at a time, from the CLI's output, not from
  memory.
- Keep the primer short; link the wiki for depth instead of copying it.
- Never do a phase's work as pilot, even a small one: hand over to its
  skill, and do not change how that skill works.
