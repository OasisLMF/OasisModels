# Agent instructions for OasisModels

Example Oasis models used for demos and for testing oasislmf / OasisPlatform. Each top-level
directory (other than `docs/`, `scripts/` and `tests/`) is one model.

## Model layout

- Every model follows the layout and rules (MC001–MC014) in the root `README.md`, section
  "Adding or updating a model". Read it before adding, renaming or restructuring a model.
- When adding a model, copy the closest existing one (`PiWindSinglePeril` is the minimal case)
  and follow the "Adding a new model" steps there, including the root README entry.
- After any change to a model directory, run the convention check and fix everything it
  reports before considering the work done:
  ```bash
  python scripts/check_model_conventions.py                  # all models
  python scripts/check_model_conventions.py --model <Model>  # one model
  ```
  It only checks files tracked by git, so `git add` new files first. CI runs the same check
  (`.github/workflows/model-conventions.yml`).
- Don't add entries to `KNOWN_EXCEPTIONS` in the checker to make it pass; fix the model. Only
  add one if the user agrees the model genuinely can't meet the rule, with the reason.

## Tests

- Local MDK runs: `pytest tests/test_model_runs.py -k <Model> --check-results`
- Regenerate expected results after a change that alters losses:
  `pytest tests/test_model_runs.py -k <Model> --update-results`, then check the diff of
  `expected_results/` and explain the change.
- Platform tests (`tests/test_platform_runs.py`, enabled with `--platform-tests`) start
  OasisPlatform docker stacks and are slow. Ask before running them, and never run
  `--platform-tests all` unless asked.
- Models that can't run in CI are listed in `SKIP_MODELS` in `tests/model_discovery.py`.

## Housekeeping

- Don't commit test run output (`*_output.tar.gz`, run log files) from `tests/test_N/`.
- Don't commit OS/editor artefacts (`.DS_Store`, `__pycache__/`, `*.pyc`).
