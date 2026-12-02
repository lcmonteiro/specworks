# Review: onboard-to-pilot

Base: `origin/main`

## Findings

None.

Checked against the delta spec (REQ-HARNESS-014, REQ-HARNESS-015) and
design.md:

- `router.py` sets `FALLBACK = "pilot"` and keeps `@req REQ-HARNESS-014` on
  `HarnessRouter`; `peers/pilot.py` is `@connector("pilot") class
  PilotPeer(SkillPeer)`, and `peers/__init__.py` names `PilotPeer` in
  `PEERS` (between `InspectPeer` and `RefinePeer`) and `__all__`, as under
  `## Interfaces`. No harness module names `onboard`.
- `tests/harness/test_router.py`: AC-HARNESS-014.2 and 014.3 assert the
  fallback is `pilot` and that only `pilot` runs; AC-HARNESS-015.4 asserts
  the key is shown nowhere and that `pilot`'s scripted reply answers. The
  other criteria's tests are unchanged apart from the peer name.
- The `specworks-pilot` skill carries every pinned phrase of design.md
  verbatim (front matter, `allowed-tools` with `Skill`, the write-free line,
  the hand-over loop, the autopilot option, going on after
  `/specworks-done`, each skill's own stops, onboard's kept rows, include
  lines and next steps); the installed copy under `.claude/skills/` matches
  the source with the includes expanded, and `specworks-onboard` is gone
  from both. Autopilot's pairing sentence and the README quick-start line
  are as pinned.
- In the harness, pilot's closing question (recommended step, autopilot,
  `Stop here`) is answered by the preamble (REQ-HARNESS-004) by handing over
  to the recommended peer, as the design's "Harness: rename the peer
  outright" decision says.
- The full suite passes (1416 tests).

## Changed files without tags

- `src/specworks/harness/peers/pilot.py`: plumbing of REQ-HARNESS-001 and REQ-HARNESS-014, a `SkillPeer` with no body of its own, like every other peer module (`refine.py`, ...); the `@req REQ-HARNESS-001` tag is on `PEERS` in `peers/__init__.py` and `@req REQ-HARNESS-014` on `HarnessRouter`.
- `tests/test_skills.py`: the untagged skill-wording tests (the skills have no capability yet), renamed from onboard to pilot and extended with the pinned wording of design.md.
- `src/specworks/harness/peers/onboard.py` (deleted): replaced by `peers/pilot.py`.

## Summary

No drift between the code, the harness delta spec and design.md: the peer,
the router's fallback, the renamed skill, autopilot's pairing line and the
README match the agreed interfaces and pinned wording, and the suite passes.
No spec, design or code change was made in review. Out of scope, for close or
later: `docs/architecture.md` and the harness living docs still name
`onboard` (close updates them), the wiki's Skills page, and `specworks next
--json`.
