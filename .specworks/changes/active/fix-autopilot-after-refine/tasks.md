# Tasks: fix-autopilot-after-refine

## 1. Autopilot starts from a refined change

- [x] 1.1 [test] In `tests/test_skills.py`, change the pinned phrase `Autopilot never runs in refine: refinement stays with the user.` to `Autopilot never refines: refinement stays with the user.`, and add a test that the step 1 table of `specworks-autopilot` runs a change in `refine` with `refinement.md` written as specify, the build and validate, and refuses one without it recommending `/specworks-refine <ref>`; verify both fail before 1.2 and pass after
- [ ] 1.2 [code] In `src/specworks/skills/specworks-autopilot/SKILL.md`: split the `refine` row of the step 1 table into a refined change (`refinement.md` done: specify, then the build, then validate) and an unrefined one (refuses, `/specworks-refine <ref>`); reword the Boundary to `Autopilot never refines: refinement stays with the user.`, the guardrail to `Never refine, never run close, never push.`, and add `refine (once refined)` to the phases in the description; run `uv run specworks skills` to refresh `.claude/skills/`; verify `uv run specworks run lint` passes and the installed copy matches the source

## Workflow follow-up

- Design skipped: no API, data shape or structural change.
