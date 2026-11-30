# Review: fix-autopilot-after-refine

Base: `origin/main`

## Findings

None.

## Changed files without tags

- `tests/test_skills.py`: skill-wording tests for a `skip-specs` change; the skills have no capability yet, so there is no `@ac` to tag (CLAUDE.md, proposal "Capabilities").

## Summary

The autopilot skill (source and installed copy, which matches it once the
shared includes are expanded) carries every phrase pinned in design.md: the
two `refine` rows of the step 1 table, the Boundary, the guardrail and the
description, and no longer says `never runs in refine` / `Never run in
refine`. The Specify bullet also names the refined case and leaves moving the
phase to the specify subagent, as the Decision says. The tests assert exactly
those phrases and fail on the old text; the full suite passes (1407 passed).
Nothing changed in code, specs or design; nothing sent back.
