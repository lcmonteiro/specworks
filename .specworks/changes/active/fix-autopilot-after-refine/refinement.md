# Refinement: fix-autopilot-after-refine

## Problem

At the end of `/specworks-refine` the user is offered `/specworks-autopilot <ref>`
as option 2, but choosing it gets a refusal: the change is still in `refine`,
and autopilot refuses every change in that phase. The two skills disagree, so
the option refine offers can never work. Anyone who refines and then wants the
rest of the flow to run unattended hits it.

## Outcomes

- Choosing `/specworks-autopilot <ref>` at the end of a refine runs specify,
  the build and validate, stopping before close, instead of refusing.
- A change in `refine` with no `refinement.md` is still refused, with
  `/specworks-refine <ref>` recommended.

## Context

**Observed:**
- `src/specworks/skills/specworks-refine/SKILL.md` step 5 ends with
  `2. /specworks-autopilot <ref>: specify, build and validate on their own, stopping before close`.
- Refine writes only `refinement.md` and never moves the phase; the change
  stays in `refine` (`specworks new` creates it there, `core/changes.py`).
- `/specworks-specify` step 1 moves the change itself with
  `specworks phase specify --change "<ref>"`.
- `src/specworks/skills/specworks-autopilot/SKILL.md` step 1 table maps
  `refine` to "nothing: refuses"; its Boundary says "Autopilot never runs in
  refine", its guardrail "Never run in refine", and its description names the
  phases it starts from (specify, design, implement, review or validate).
- `tests/test_skills.py` checks some skill wording verbatim.

**Assumed:**
- A specify subagent started on a change in `refine` moves it to `specify`
  as its own step 1 says, so autopilot needs no phase command of its own.

## Constraints

- [hard] Autopilot never does refinement: refinement stays with the user.
- [hard] Skill text is edited in `src/specworks/skills/` only, then
  `uv run specworks skills` refreshes the installed copies, committed together.
- [soft] No CLI or phase change: the fix stays in skill text (`skip-specs`).

## Options

### Option A: Autopilot accepts a refined change

In autopilot's step 1, a change in `refine` whose `refinement.md` exists runs
specify, the build and validate (like a change in `specify`); without
`refinement.md` it refuses and recommends `/specworks-refine <ref>`. The
boundary, guardrail and description say "never refines" instead of "never
runs in refine".

- **Pros:** smallest fix; only the autopilot skill changes; keeps refinement with the user.
- **Cons:** autopilot reads one artifact's existence to decide.
- **Effort:** S
- **Touches:** none (skill text)
- **Outcomes:** meets both.

### Option B: Refine moves the phase to specify when it ends

Refine runs `specworks phase specify` after writing `refinement.md`.

- **Pros:** autopilot unchanged.
- **Cons:** the change reads `specify` before anything is specified; touches
  every flow that follows refine, not only autopilot.
- **Effort:** S
- **Touches:** none (skill text), but changes what the phase means
- **Outcomes:** meets the first; the second only by accident.

### Option C: Drop the autopilot option from refine

- **Pros:** removes the mismatch.
- **Cons:** removes the feature; the user must specify by hand first.
- **Effort:** S
- **Touches:** none (skill text)
- **Outcomes:** fails the first.

## Recommendation

Option A, agreed with the user: autopilot starts from `refine` when
`refinement.md` exists, and refuses only without it. Marked `skip-specs`.

## Open Questions

- None.

## Candidate Capabilities

- None: the skills have no capability yet; this is skill text only (`skip-specs`).
