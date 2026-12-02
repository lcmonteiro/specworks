# Proposal: onboard-to-pilot

## Why

A user who does not know where they stand has no skill that both knows the
whole flow and drives it: `/specworks-onboard` recommends the next skill but
is read-only, and `/specworks-autopilot` drives skills only from specify to
validate, unattended. Renaming onboard to `/specworks-pilot` and giving it a
recommend-and-hand-over loop makes one entry skill, paired with autopilot as
its unattended extension (Option A of the refinement, agreed with the user).

## What Changes

- **BREAKING** The skill `specworks-onboard` is renamed `specworks-pilot`
  (folder, `name`, description). Its triggers ("onboard", "where am I",
  "what next", "getting started", "specworks pilot") now select pilot.
  `specworks update` / `specworks skills` already remove the old installed
  copy (a `specworks-*` skill no longer shipped, REQ-INTEG-005), so no
  migration code is needed.
- Pilot keeps onboard's state table, primer and Q&A, and adds a hand-over
  loop: when the user picks the recommended step (or another offered one),
  pilot runs that skill in the same conversation; when the skill finishes,
  pilot re-reads `specworks context` / `status` and recommends the next step
  again, across the whole flow (start/adopt → refine → specify → build →
  done, baseline, inspect, reopen).
- Pilot asks before every hand-over (one closing question, one
  `(recommended)`, always with `stop here`) and never does a phase's work or
  writes a file itself; writes happen only inside the skills it runs.
- Once a change is refined (in `refine` with `refinement.md` done, or in
  `specify`), pilot offers `/specworks-autopilot <ref>` as the unattended
  alternative next to `/specworks-specify` / `/specworks-build`.
- Autopilot's text names pilot as its interactive pair.
- **BREAKING** (harness) The peer `onboard` becomes `pilot`: its module and
  connector are renamed, and the router's fallback peer, which answers a
  message routed to no one, is `pilot`.
- The README quick-start line points new users to `/specworks-pilot`; the
  skill wording tests follow the rename.

## Capabilities

### New Capabilities

None. The skills (`src/specworks/skills`) have no capability yet; the pilot
skill text is covered by the untagged wording tests in `tests/test_skills.py`.

### Modified Capabilities

- `harness`: REQ-HARNESS-014 (the fallback peer is `pilot`) and
  REQ-HARNESS-015 (its key scenario names the fallback `pilot`).

## Related requirements

- REQ-HARNESS-014 modified: the peer that answers an unrouted message is `pilot` instead of `onboard`.
- REQ-HARNESS-015 modified: AC-HARNESS-015.4 names the answering fallback peer, now `pilot`.
- REQ-HARNESS-001 left: peers are named after the packaged skills, so the peer `pilot` follows from the renamed skill; its text names no `onboard`.
- REQ-HARNESS-004 left: the preamble's "take the recommended next step and hand over" applies to pilot's stops as to every peer's; pilot needs no rule of its own.
- REQ-HARNESS-010, REQ-HARNESS-011, REQ-HARNESS-012, REQ-HARNESS-013 left: matched only on "copilot" (the model login), unrelated to the skill rename.
- REQ-PROJ-022, REQ-INTEG-004, REQ-INTEG-006, REQ-CLI-003, REQ-CLI-009, REQ-CLI-022, REQ-CLI-023 left: matched only on "copilot" (the AI tool or login), unrelated.
- REQ-INTEG-005 left: it already removes a `specworks-*` skill that is no longer shipped (AC-INTEG-005.6), which is how the old `specworks-onboard` copy goes away; no change needed.

## Impact

- Skills: `src/specworks/skills/specworks-onboard/` → `specworks-pilot/`
  (new text with the hand-over loop); `specworks-autopilot/SKILL.md` names
  pilot; installed copies refreshed with `uv run specworks skills`
  (`.claude/skills/`).
- Harness: `src/specworks/harness/peers/onboard.py` → `pilot.py`
  (`PilotPeer`, `@connector("pilot")`), `peers/__init__.py`, `router.py`
  (`FALLBACK = "pilot"`); `tests/harness/test_router.py`.
- `tests/test_skills.py` (onboard wording tests become pilot's, plus the
  hand-over loop and autopilot pairing), `README.md` quick-start line.
- Outside this repo: the wiki's Skills page names onboard and needs an
  update (noted, not done here).

## Assumptions

Decided here (no user available), each the recommended answer to the
refinement's open questions:

- **Refine's "Compact first?" stop on a hand-over from pilot**: kept. Each
  skill owns its stops ([hard] constraint); pilot does not change refine.
- **After `/specworks-done` closes**: pilot loops on, re-reading the state
  and recommending the next step (usually `/specworks-refine <what you
  want>`), with `stop here` always offered.
- **Harness alias for `onboard`**: none; the peer is renamed outright, and a
  message to `@onboard` is a message to an unknown peer.
- An agent can run another skill in the same conversation (Claude Code and
  Copilot both expose a skill tool); pilot falls back to telling the user the
  command when it cannot.

## Out of Scope

- A `specworks next --json` CLI command computing the state table (Option B);
  a later change.
- Changing autopilot's behaviour (it stays specify → validate, unattended);
  only its text names pilot.
- An `onboard` alias skill or harness peer.
- Updating the wiki's Skills page (outside this repo).
