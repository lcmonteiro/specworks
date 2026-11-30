# Proposal: fix-autopilot-after-refine

## Why

`/specworks-refine` ends by offering `/specworks-autopilot <ref>`, but the
change is still in `refine` (only `/specworks-specify` moves it on) and
autopilot refuses every change in `refine`, so the offered option always
fails. Option A of the refinement: autopilot accepts a refined change.

## What Changes

- `specworks-autopilot` step 1: a change in `refine` whose `refinement.md`
  is written (`done` in `specworks status`) runs specify, the build and
  validate, like a change in `specify`; its specify subagent moves the phase
  as `/specworks-specify` step 1 does. A change in `refine` without
  `refinement.md` is still refused, recommending `/specworks-refine <ref>`.
- The autopilot Boundary, guardrail and description say autopilot never
  refines (instead of never runs in refine), and the description names
  `refine` (once refined) among the phases it starts from.
- The pinned wording in `tests/test_skills.py` follows, plus a test that the
  step 1 table runs a refined change from specify and refuses an unrefined one.
- The installed copies under `.claude/skills/` are refreshed with
  `uv run specworks skills`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: skill text only, marked `specworks skip-specs` (the skills have no
capability yet).

## Related requirements

- REQ-FLOW-001 left: it states when refinement.md is `done`, which this
  change reads and does not change.
- REQ-HARNESS-004 left: it covers merging in coordinator skills, not which
  phase autopilot starts from.

## Impact

`src/specworks/skills/specworks-autopilot/SKILL.md`, its installed copy in
`.claude/skills/`, and `tests/test_skills.py`. No CLI, phase or config change.

## Out of Scope

- The refine skill: its closing option 2 stays as it is.
- Moving the phase at the end of refine (refinement option B).
- Any CLI change to phases or `specworks status`.
