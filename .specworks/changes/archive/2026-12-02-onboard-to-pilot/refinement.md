# Refinement: onboard-to-pilot

## Problem

A user who does not know where they stand in the specworks flow has no single
skill that both knows the whole flow and drives it. `/specworks-onboard`
recommends the next skill but is read-only, so the user must type every next
skill by hand; `/specworks-autopilot` drives skills but only from specify to
validate, unattended. The wanted base is an orchestrator that recommends the
next step and runs it, with autopilot as its unattended extension.

## Outcomes

- A user who does not know what to do runs `/specworks-pilot` and gets the
  project's state and one recommended next skill (as onboard does today).
- Choosing that step runs the skill in the same conversation; when it
  finishes, pilot recommends the next step again, across the whole flow
  (start/adopt → refine → specify → build → done, baseline, inspect, reopen).
- Once a change is refined, pilot offers `/specworks-autopilot` as the
  unattended alternative, so the pair reads as pilot (asks at every stop) and
  autopilot (answers itself).
- `/specworks-onboard` no longer exists: "onboard", "where am I", "what next"
  trigger pilot, and `specworks update` removes the old installed copy.
- In the harness, the peer that answers messages routed to no one is `pilot`.

## Context

**Observed:**
- `src/specworks/skills/specworks-onboard/SKILL.md`: read-only (allowed tools
  `specworks`, Read, Grep, Glob); a state table from `specworks context`
  (not set up, skills out of date, fresh, started, not baselined, inspection
  notes, changes in flight per phase, baseline changes, ready), a primer of
  the loop, and Q&A from the CLI first, then the wiki.
- `src/specworks/skills/specworks-autopilot/SKILL.md`: runs specify → build →
  validate in subagents, answers stops itself, logs `autopilot.md`, never
  refines, closes or pushes.
- `src/specworks/tools/skills.py` `remove_stale_skills`: a `specworks-*` skill
  no longer shipped is removed on refresh, so the rename needs no migration.
- Harness (`src/specworks/harness`): `peers/onboard.py` (`OnboardPeer`,
  `@connector("onboard")`), `router.py` `FALLBACK = "onboard"`; the harness
  living spec requires the peer `onboard` to answer unrouted messages
  (`src/specworks/harness/docs/spec.md`), tested in `tests/harness/test_router.py`.
- `tests/test_skills.py` checks onboard's wording, tools, state rows and the
  README quick-start line (`New to specworks? Run /specworks-onboard ...`).
- Other skills (refine, specify, build, done, ...) end with their own next-step
  question; refine asks "Compact the conversation first?" when the
  conversation holds earlier work.

**Assumed:**
- An agent can run another skill from within a skill in the same
  conversation (Claude Code and Copilot both expose a skill tool).
- The wiki's Skills page names onboard and will need an update outside this
  repo.

## Constraints

- [hard] Each phase skill keeps owning its work, checks and gates; pilot only
  chooses and hands over, never does a phase's work itself.
- [hard] Pilot asks before every hand-over (one closing question, one
  `(recommended)`); unattended running stays autopilot's.
- [hard] Never edit living docs by hand; skills edited only in
  `src/specworks/skills/`, refreshed with `uv run specworks skills`.
- [soft] Keep the state table in one place (pilot's text); a CLI
  `specworks next` is a later change.
- [soft] Pilot stays write-free itself: writes happen only inside the skills
  it hands over to.

## Options

### Option A: Rename onboard to pilot, skill only

Rename the skill folder and name to `specworks-pilot`, keep its state table,
primer and Q&A, and add a hand-over loop: on the user's pick, run the chosen
skill, then re-read `specworks context`/`status` and recommend again. Offer
autopilot next to specify for a refined change. Rename the harness peer and
fallback to `pilot`; update tests and the README line.

- **Pros:** smallest change that delivers the orchestrator; one entry skill;
  natural pilot/autopilot pair; no migration (stale skills are removed).
- **Cons:** the state logic stays prose in a skill (still also in autopilot's
  phase table and the harness router's prompt).
- **Effort:** S-M
- **Touches:** `harness` (modified), skills text (no capability)
- **Outcomes:** meets all.

### Option B: A plus a `specworks next --json` CLI command

Compute the state table in the CLI (workflow + cli), and have pilot,
autopilot and the harness router read it.

- **Pros:** one tested source of truth for "what next".
- **Cons:** much bigger: new workflow/cli requirements, tests and coverage;
  delays the orchestrator.
- **Effort:** L
- **Touches:** `workflow`, `cli`, `harness`, skills
- **Outcomes:** meets all, plus a scriptable next step.

### Option C: Keep onboard, add pilot beside it

- **Pros:** no rename churn, harness untouched.
- **Cons:** two skills with nearly the same state table and overlapping
  triggers ("where am I"); the user still has to know which one to call.
- **Effort:** S
- **Touches:** skills
- **Outcomes:** fails "onboard no longer exists"; muddles the single entry.

## Recommendation

Option A, agreed with the user: rename onboard to `specworks-pilot`, give it
the recommend-and-hand-over loop over the whole flow, pair it with
`specworks-autopilot` (kept as is, offered from pilot), and rename the harness
fallback peer to `pilot`. `specworks next` can follow as its own change.

## Open Questions

- When pilot hands over to refine, refine's "Compact first?" stop will fire on
  the pilot's context: should a hand-over from pilot skip it? (user)
- After `/specworks-done` closes (and offers the push), does pilot stop, or
  loop on to "refine the next thing"? (user)
- Should the harness keep `onboard` as an alias peer for old chats, or rename
  outright? (user; recommended: rename outright)

## Candidate Capabilities

- `harness`: modified - the fallback peer (and its connector) is `pilot`
  instead of `onboard`.
- Skills (`src/specworks/skills`, no capability yet): `specworks-onboard`
  renamed to `specworks-pilot` with a hand-over loop; autopilot's text names
  pilot as its interactive pair.
