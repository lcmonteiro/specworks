# Tasks: onboard-to-pilot

## 1. Harness: the fallback peer is `pilot`

- [x] 1.1 Rename `src/specworks/harness/peers/onboard.py` to `peers/pilot.py` with `@connector("pilot") class PilotPeer(SkillPeer)`, name `PilotPeer` instead of `OnboardPeer` in `peers/__init__.py` (`PEERS`, between `InspectPeer` and `RefinePeer`, and `__all__`), and set `FALLBACK = "pilot"` in `router.py`, as in design.md Interfaces (REQ-HARNESS-014, REQ-HARNESS-015); with the skill folder of 2.1 renamed, verify `uv run specworks run lint` passes
- [ ] 1.2 [test] In `tests/harness/test_router.py`, make the fallback peer `pilot` in the tests of AC-HARNESS-014.2, AC-HARNESS-014.3 and AC-HARNESS-015.4 (`FALLBACK == "pilot"`, the scripted peer and the expected answering peer `pilot`), keep AC-HARNESS-014.1, AC-HARNESS-014.4, AC-HARNESS-014.5, AC-HARNESS-015.1, AC-HARNESS-015.2 and AC-HARNESS-015.3 as they are with their `@ac` tags, and replace the peer `onboard` with `pilot` wherever else the file names it (the module docstring, `_Peer("onboard")`); verify `uv run pytest tests/harness/test_router.py` passes with the peer renamed in 1.1 and fails when `FALLBACK` is put back to `onboard`
- [ ] 1.3 [code] Update the docstrings of `peers/pilot.py` (the peer `pilot`, the `specworks-pilot` skill, recommending and handing over the next step) and `router.py` (`pilot` answering whatever it routes to no one), keeping `@req REQ-HARNESS-014` on `HarnessRouter` (REQ-HARNESS-014, REQ-HARNESS-015); verify `grep -rn onboard src/specworks/harness --include=*.py` finds nothing and `uv run specworks run lint` passes

## 2. The `specworks-pilot` skill

- [x] 2.1 `git mv src/specworks/skills/specworks-onboard src/specworks/skills/specworks-pilot` and set `name: specworks-pilot` in its front matter, so the peer `pilot` of 1.1 has its skill (REQ-HARNESS-014); verify `uv run specworks skills` installs `.claude/skills/specworks-pilot/` and removes `.claude/skills/specworks-onboard/`
- [ ] 2.2 [test] In `tests/test_skills.py`, turn the onboard tests into pilot's (`PILOT = "specworks-pilot"`; the description phrases, the `allowed-tools` with `Skill`, the include lines, the state rows and next steps, `the CLI wins` and the wiki, the inspected line, the primer's autopilot line, `specworks-pilot` in the reading-architecture and change-picking parametrizations), and add tests for the pinned wording of design.md: the write-free line, the hand-over loop (run here, re-read `specworks context --json`, the command when no skill can run, never run an unpicked skill), the autopilot option, going on after `/specworks-done`, keeping each skill's own stops, and that no packaged skill names `specworks-onboard` (REQ-HARNESS-014); verify they fail before 2.3 for the missing pilot wording
- [ ] 2.3 [code] Rewrite `src/specworks/skills/specworks-pilot/SKILL.md` as design.md decides: the description and `allowed-tools` (adding `Skill`), the write-free phase boundary, onboard's state table, primer and Q&A kept, a hand-over step (ask, run the picked skill here, re-read the state, recommend again, the command when it cannot run a skill), `/specworks-autopilot <ref>` offered after the recommended step for a refined change, going on after `/specworks-done`, and every closing question ending with `Stop here`, with each pinned phrase verbatim; then run `uv run specworks skills` (REQ-HARNESS-014); verify the installed copy matches the source and `grep -rn specworks-onboard src/specworks/skills .claude/skills` finds nothing

## 3. Autopilot and the README name pilot

- [ ] 3.1 [test] In `tests/test_skills.py`, pin `Its interactive pair is /specworks-pilot, which asks at every stop; autopilot answers its own.` in `specworks-autopilot`, and the README quick-start line of design.md Pinned wording replacing the onboard line (REQ-HARNESS-014); verify they fail before 3.2
- [ ] 3.2 [code] Add the pinned pairing sentence to `src/specworks/skills/specworks-autopilot/SKILL.md` (its behaviour unchanged), replace the README quick-start line with pilot's, and run `uv run specworks skills` (REQ-HARNESS-014); verify the README line and the installed autopilot copy contain the pinned text

## Workflow follow-up

- The wiki's Skills page names onboard; update it outside this repo after close.
- `docs/architecture.md` and the harness living docs name `onboard`; close updates them (architecture and `design.md`) and merges the delta's REQ-HARNESS-014/015.
- `specworks next --json` (Option B of the refinement) can follow as its own change.
