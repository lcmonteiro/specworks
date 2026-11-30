# Design: fix-autopilot-after-refine

## Context

Skill text only (`skip-specs`): see proposal.md. The autopilot skill's step 1
table refuses every change in `refine`, while `/specworks-refine` offers
autopilot as its option 2. `tests/test_skills.py` pins autopilot wording
verbatim, so the test half and the code half must agree on the exact phrases
below.

## Goals / Non-Goals

**Goals:**
- A change in `refine` with `refinement.md` written runs specify, the build
  and validate; one without it is refused with `/specworks-refine <ref>`.

**Non-Goals:**
- Any CLI, phase or config change; the refine skill's text.

## Decisions

### Split the `refine` row of the step 1 table in two

The table keeps one row per situation, so the refined and unrefined cases are
two rows keyed on `refinement.md` being `done` in `specworks status`. The
specify subagent moves the phase itself (`/specworks-specify` step 1), so
autopilot adds no phase command. Alternative: a note under the table; rejected
because the table is what step 1 reads to choose the run.

### Pinned wording

The test half asserts these and the code half writes them, verbatim (as
`flat(read_skill("specworks-autopilot"))` reads them):

- Step 1 table rows:
  - `` | `refine`, `refinement.md` done | specify, then the build, then validate | ``
  - `` | `refine`, no `refinement.md` | nothing: refuses, `/specworks-refine <ref>` | ``
- Boundary: `Autopilot never refines: refinement stays with the user.`
  (replaces `Autopilot never runs in refine: refinement stays with the user.`)
- Guardrail: `- Never refine, never run close, never push.`
  (replaces `- Never run in refine, never run close, never push.`)
- Description: `from its current phase (refine once refined, specify, design, implement, review or validate)`

No pinned phrase still reads `never runs in refine` or `Never run in refine`.

## Interfaces

Agreed with the user

None: skill text only (`src/specworks/skills/specworks-autopilot/SKILL.md`);
no API, data shape or CLI surface changes.

## Diagrams

No structural change.

## Risks / Trade-offs

- [risk] The table's wording drifts from what the test asserts ->
  both halves use the pinned rows above verbatim.
