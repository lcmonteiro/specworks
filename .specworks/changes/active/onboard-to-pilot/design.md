# Design: onboard-to-pilot

## Context

See proposal.md for the motivation. Today:

- `src/specworks/skills/specworks-onboard/SKILL.md` is read-only (allowed
  tools: the `specworks` CLI, Read, Grep, Glob): a state table from
  `specworks context --json`, a primer of the loop, and Q&A (CLI first, then
  the primer, a skill's own `SKILL.md`, the wiki).
- The harness has one peer per packaged skill (REQ-HARNESS-001), the peer's
  name being the skill's name without `specworks-` (`peer_name`). The peer
  `onboard` is `OnboardPeer` in `src/specworks/harness/peers/onboard.py`
  (`@connector("onboard")`), and `router.py` has `FALLBACK = "onboard"`
  (REQ-HARNESS-014).
- `specworks skills` / `specworks update` already remove an installed
  `specworks-*` skill that is no longer packaged (REQ-INTEG-005), so the old
  `specworks-onboard` copy goes away with no migration code.
- `tests/test_skills.py` pins onboard's wording; `tests/harness/test_router.py`
  pins the fallback peer.

Constraints from the refinement: each phase skill keeps its own work, stops
and gates; pilot asks before every hand-over; pilot writes nothing itself;
the state table stays prose in pilot's text (no `specworks next` yet).

## Goals / Non-Goals

**Goals:**
- One entry skill, `specworks-pilot`: onboard's state table, primer and Q&A,
  plus a recommend → ask → run → re-read loop over the whole flow.
- Pilot and autopilot read as a pair: pilot asks at every stop, autopilot
  answers its own.
- The harness fallback peer is `pilot` (REQ-HARNESS-014, REQ-HARNESS-015).

**Non-Goals:**
- No CLI command for the next step (`specworks next`), no change to any other
  skill's behaviour (autopilot, refine's "Compact first?" stop, done's push).
- No `onboard` alias, neither as a skill nor as a harness peer.

## Decisions

### Rename, not a new skill beside onboard

The folder `src/specworks/skills/specworks-onboard/` becomes
`src/specworks/skills/specworks-pilot/` (`git mv`, then edit), so its history
follows. The installed copy under `.claude/skills/` is refreshed with
`uv run specworks skills`, which removes `specworks-onboard` there
(REQ-INTEG-005). Alternative: keep onboard and add pilot (Option C of the
refinement), rejected: two skills with the same triggers. Serves:
REQ-HARNESS-014 (the fallback peer runs the `specworks-pilot` skill).

### Pilot runs the chosen skill in the same conversation

On the user's pick, pilot loads and follows the chosen skill with its
arguments (the agent's skill tool: `Skill` in Claude Code, `skill` in
Copilot), so the skill's own steps, stops, gates and commits apply unchanged.
When it finishes, pilot runs `specworks context --json` again and recommends
the next step from its state table. When no skill tool is available, pilot
gives the user the command to run instead. Its `allowed-tools` add `Skill`
to onboard's read-only set: pilot itself still has no Write or Edit, and the
handed-over skill runs under its own `allowed-tools`. Alternatives: run each
skill in a subagent (autopilot's way), rejected: the user must answer the
skill's stops directly, which a subagent cannot ask; only print the command
(onboard today), rejected: it is what the change removes.

### Every hand-over is a question with `Stop here`

Each recommendation ends with the shared closing question: numbered
options, exactly one `(recommended)`, and always `Stop here` last. Pilot
never runs a skill the user did not pick.

### Autopilot offered for a refined change

When a change is in `refine` with `refinement.md` done, or in `specify`,
pilot's options add `/specworks-autopilot <ref>` right after the recommended
step (`/specworks-specify <ref>` or `/specworks-build <ref>`), before
`Stop here`. Autopilot's text names pilot as its interactive pair; its
behaviour does not change.

### After done, pilot goes on

When `/specworks-done` has closed a change (it has asked about the push
itself), pilot re-reads the state and recommends again, usually
`/specworks-refine <what you want>`, with `Stop here`. Refine's
"Compact the conversation first?" stop is kept: pilot does not change the
skills it runs.

### Harness: rename the peer outright

`peers/onboard.py` becomes `peers/pilot.py` with `PilotPeer`
(`@connector("pilot")`); `PEERS` keeps alphabetical order (after
`InspectPeer`, before `RefinePeer`); `router.py` sets `FALLBACK = "pilot"`.
The peer's skill text comes from `specworks-pilot` by its name, as for every
peer. In the harness, pilot hands over by message like every peer (the
preamble, REQ-HARNESS-004), not by running the skill itself. A message to
`@onboard` is a message to an unknown peer. Serves: REQ-HARNESS-014,
REQ-HARNESS-015.

### Pinned wording

The test half asserts these in `tests/test_skills.py` (after `flat`, and
with `**` and backticks removed where the existing tests do so) and the code
half writes them, verbatim:

- Front matter of `specworks-pilot/SKILL.md`: `name: specworks-pilot`; the
  description contains `first time`, `getting started`, `"onboard"`,
  `"where am I"`, `"what next"` and `"specworks pilot"`.
- `allowed-tools: Bash(specworks:*), Bash(uv run specworks:*), Bash(uvx --from git+https://github.com/lcmonteiro/specworks specworks:*), Read, Grep, Glob, Skill`
- `Pilot itself never changes files: every write happens inside the skill it hands over to.`
- `When the user picks a skill, run it here, in this conversation, following its own steps, stops and gates.`
- `When the skill finishes, run specworks context --json again and recommend the next step from step 1.`
- `When you cannot run a skill here, give the user its command to run instead.`
- `Never run a skill the user did not pick.`
- `/specworks-autopilot <ref>: the same flow up to a passed validate, answering its own stops`
- `After /specworks-done closes a change, go on: read the state again and recommend the next step.`
- `Each skill keeps its own stops, including refine's "Compact the conversation first?".`
- Kept from onboard, unchanged: the include lines `<!-- specworks:include running-cli -->`,
  `<!-- specworks:include asking-the-user -->`,
  `<!-- specworks:include reading-architecture -->`; the two state rows
  (`| \`capabilities\` and \`changes\` are empty, and so are \`context\` and \`commands\` | set up, nothing mapped |`
  and `| \`capabilities\` and \`changes\` are empty, and \`context\` or \`commands\` is set | started, no capability yet |`);
  `A change in inspected waits for its notes before any new work.`;
  `the CLI wins`; `https://github.com/lcmonteiro/specworks/wiki`; the
  primer's autopilot line; every next step the state table names
  (`specworks init`, `specworks update`, `/specworks-start`,
  `/specworks-adopt`, `/specworks-baseline`, `/specworks-refine`,
  `/specworks-specify`, `/specworks-build`, `/specworks-done`).
- `specworks-autopilot/SKILL.md`: `Its interactive pair is /specworks-pilot, which asks at every stop; autopilot answers its own.`
- `README.md` quick start, before step 1:
  `New to specworks? Run **\`/specworks-pilot\`**: it tells you where your project stands, runs the next step when you choose it, and answers your questions.`
- No packaged skill and no file under `src/specworks/harness` (code) names
  `specworks-onboard` or the peer `onboard`.

## Interfaces

Agreed with the user

All four are renames of existing interfaces (no new signature, no new
error); existing callers of `OnboardPeer` and `FALLBACK = "onboard"` break
(**BREAKING**, as the proposal says). As stubs: the skill folder is moved
with its text unchanged apart from `name:`, `PilotPeer` replaces
`OnboardPeer` with no body of its own (a `SkillPeer` has no behaviour to
defer), and `FALLBACK` is set to `"pilot"`.

- `src/specworks/skills/specworks-pilot/SKILL.md`: the skill `specworks-pilot`
  (replaces the skill specworks-onboard, whose folder is removed).
- `src/specworks/harness/peers/pilot.py`: `@connector("pilot") class PilotPeer(SkillPeer)`
  (replaces the module peers/onboard.py and `OnboardPeer`, removed) (REQ-HARNESS-014).
- `src/specworks/harness/peers/__init__.py`: `PEERS` and `__all__` name
  `PilotPeer` instead of `OnboardPeer`.
- `src/specworks/harness/router.py`: `FALLBACK = "pilot"`; `HarnessRouter`'s
  signature is unchanged (REQ-HARNESS-014, REQ-HARNESS-015).

## Diagrams

No structural change: one peer is renamed and keeps its place and
connections. The harness block diagram's router label changes from
`onboard fallback` to `pilot fallback`.

![harness blocks (REQ-HARNESS-014)](diagrams/harness-blocks.svg)

## Risks / Trade-offs

- [a user or a chat still types `/specworks-onboard` or `@onboard`] -> the
  description of pilot carries the "onboard" trigger; the wiki's Skills page
  is updated outside this repo (noted in the proposal).
- [a skill tool that cannot load another skill mid-skill] -> pilot gives the
  command instead (pinned wording), so it degrades to onboard's behaviour.
- [the state table drifts from autopilot's phase table and the router] ->
  accepted for now; `specworks next` is a later change.

## Migration / Rollback

None in code: `specworks update` / `specworks skills` remove the old
installed `specworks-onboard` copy (REQ-INTEG-005). Rollback is reverting
the change's commits.

## Open Questions

None.
