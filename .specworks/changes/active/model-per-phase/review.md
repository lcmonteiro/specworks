# Review: model-per-phase

Base: `origin/main`

## Findings

<!-- One line per drift between code, spec and design (API), from `specworks review` and from
reading the diff. `- [ ] R<n>` while open, `- [x] R<n>` once resolved. Write
"None." when there are no findings. -->

- [x] R1 **test-gap** AC-PROJ-025.1, AC-PROJ-025.4 and AC-PROJ-025.10 fail: their tests count `test:` lines in the whole config (support/config_set.py entries), and the default config now also holds `models.test: sonnet` (REQ-PROJ-009), so they find two; REQ-PROJ-025 says a command is one line under `commands:` (tests/project/test_config_set.py:39, :66, :167)
  - **Proposal**: back to test: count the `test:`/`lint:` entries inside the `commands:` block only (an entries helper scoped to a block), so the three tests check one line under `commands:` as REQ-PROJ-025 says; no code change
  - **Decision**: back to test: count entries inside the commands: block only; no code change
  - done in test: AC-PROJ-025.1, -025.4 and -025.10 count test:/lint: entries inside the commands: block only (block_entries in tests/support/config_set.py); no code change
  - confirmed in review: checked: AC-PROJ-025.1, -025.4 and -025.10 count test:/lint: inside the commands: block only (block_entries in tests/support/config_set.py); they pass, no code change
- [x] R2 **test-gap** AC-PROJ-006.8 fails: the test makes `services/billing/sub` with `init --no-link`, which now writes a top-level config with a `models:` block, so loading refuses `models` in a module's config (AC-PROJ-003.14) before it reaches the nesting check the criterion is about (tests/project/test_modules.py:224)
  - **Proposal**: back to test: remove the `models:` block from sub's config in the test setup (e.g. strip MODELS_BLOCK) so it checks only a module listed past the module that contains it; no code change
  - **Decision**: back to test: strip the models: block from the sub-project's config in the test setup; no code change
  - done in test: AC-PROJ-006.8 strips MODELS_BLOCK from the standalone sub-project's config before linking it, so the nesting check is what refuses it; no code change
  - confirmed in review: checked: AC-PROJ-006.8 strips MODELS_BLOCK from the standalone sub-project's config before linking it, so the nesting check is what refuses it; it passes, no code change
- [x] R3 **design-gap** D6's 'Found in code' paragraph (design.md: MODELS_BLOCK and `write_default_config(..., module=True)` so `module add` and `init` inside a parent write a module config with no models block) is marked 'Not yet agreed with the user'. The code follows it (src/specworks/core/config_file.py:143, src/specworks/cli/project.py:87). It leaves one consequence unstated: a project first made standalone by `init` (or `init --no-link`) now holds `models:`, so `specworks module add <it>` fails with "module '<name>': 'models' is set in the top level's config, not in a module's; remove it" until the block is deleted by hand (checked in a scratch repo); before this change the default config held no top-level-only key
  - **Proposal**: back to design only: mark D6's found-in-code paragraph as agreed (module configs written without MODELS_BLOCK; `write_default_config(root, diagram_theme=None, *, module=False)` under ## Interfaces) and add to Risks / Trade-offs that linking a project first made standalone needs its `models:` block removed, which the error says; consistent with tools/telemetry/harness, no code or test change
  - **Decision**: back to design only: mark D6 agreed, add the module parameter of write_default_config to ## Interfaces, and state in Risks / Trade-offs that module add fails on a project made standalone by init until its models: block is removed
  - done in design: D6's found-in-code paragraph marked agreed, write_default_config(..., module=False) and MODELS_BLOCK added to ## Interfaces, and the module add consequence for a standalone project stated in Risks / Trade-offs; no code change
  - confirmed in review: checked: design.md D6 marked agreed, MODELS_BLOCK and write_default_config(..., *, module=False) under ## Interfaces match src/specworks/core/config_file.py:44,143, and the module add consequence is under Risks / Trade-offs

## Changed files without tags

- `src/specworks/harness/__init__.py`: the package's exports only (`models_from_env`, `HarnessModels`, `ModelAliasError` in place of `model_from_env`), as design.md `## Interfaces` lists; the behaviour is tagged REQ-HARNESS-010/-017 in `harness/model.py`
- `tests/harness/scripted.py`: test helper (a scripted chat model per phase) for the tagged tests of AC-HARNESS-002.4 and the router's
- `tests/support/config_set.py`: test helper (`block_entries`, the entries of one top-level block) for the tagged tests of AC-PROJ-025.1, -025.4 and -025.10 (R1)
- `tests/support/models.py`: test helper (`set_blocks`, writing `models:`/`harness:` blocks) for the tagged tests of REQ-PROJ-037, REQ-HARNESS-010, -013 and -017
- `tests/test_skills.py`: untagged skill-wording test for `_shared/phase-subagents.md` (design D9; skills have no capability, as CLAUDE.md says)

## Summary

Cycle 2: the suite passes (1490 tests). R1 and R2 were carried out in the test half (the three AC-PROJ-025 tests count entries inside `commands:` only; AC-PROJ-006.8 strips the `models:` block from the standalone sub-project before linking it) and R3 in design only (D6 agreed, `MODELS_BLOCK` and `write_default_config(..., *, module=False)` under `## Interfaces`, the `module add` consequence under Risks / Trade-offs); all three checked and closed. The cycle-2 diff (one test helper, two tests, design.md text) adds no new drift, and no code changed. Every requirement has code and every criterion a test; the code follows `## Interfaces` and Decisions D1-D9. Not in scope, a candidate for a later change: when Copilot's model list cannot be read, the alias error says no model of the list matches, rather than that the list could not be read.
