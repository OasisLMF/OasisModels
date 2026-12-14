# Oasis Models
Example Oasis models for use in demonstrations and testing


## Complex Model API (`ComplexModelAPI`)
An example demonstrating how to integrate a custom Ground-Up Loss (GUL) calculation into the Oasis workflow via the complex model API. Rather than using the default ktools `gulcalc`, this model delegates loss generation to an external API hook, implemented here as an earthquake peril model covering buildings and contents. It is a useful reference for model providers who need to replace the standard GUL calculation with a proprietary or API-driven approach.

## Deterministic Model (`DeterministicModel`)
This is a single event model which allows users to apply deterministic losses to a portfolio, defining the damage factors in the OED location file. It is similar to the `exposure` feature in the oasislmf package, but can be deployed as a model in it's own right to model deterministic losses which can then be passed through the Oasis financial module.

## Dynamic Footprint (`DynamicFootprint`)
A version of the PiWind model which builds its footprint at run time from the underlying hazard maps and event definitions, based on the exposures presented, rather than reading a pre-computed footprint. It also includes a confluence example, where a location lies in several hazard sections and the intensities from each section are combined.

## Paris Windstorm (`ParisWindstorm`)
This is very small, single peril model used for demonstration of how to build a simple model in Oasis.

## PiWind (`PiWind`)
This is the original test model in Oasis and is an example of a multi-peril model implementation representing ficticious events with wind and flood affecting the Town of Melton Mowbray in England.

## PiWind Absolute Damage (`PiWindAbsoluteDamage`)
This model expands upon the PiWind model with the absolute damage option. This option allows model providers to include absolute damage amounts rather than damage factors in the damage bin dictionary. If the damage factors are less than or equal to 1 in the damage bin dictionary, the factor will be applied as normal during the loss calculation, by applying the sampled damage factor to the TIV to give a simulated loss; but with absolute damage factors, where the factor is greater than 1, the TIV is not used in the calculation at all, but rather the absolute damage is applied as the loss.

## PiWind Azure (`PiWindAzure`)
The PiWind model configured to read its keys and model data from Azure Blob Storage instead of the local filesystem. It contains the minimal set of files and options needed to run against Azure; the tests use a local Azurite container.

## PiWind BI (`PiWindBI`)
A work-in-progress variant of PiWind demonstrating features useful for business interruption modelling, such as setting the damage type (relative, absolute or duration) in the damage bin dictionary.

## PiWind Complex Model (`PiWindComplexModel`)
This is a version of the PiWind model which uses the complex model integreation approach to generate ground up losses in a custoim module, which then sits in the workflow and replaces the standard ground up loss calculation from Oasis

## PiCyber (`PiCyber`)
A cyber risk model built on the Oasis framework, using annual revenue as the exposure measure. It covers a single cyber peril with a standard vulnerability and area-peril lookup structure, making it a useful starting point for modelling cyber losses within the Oasis platform.

## PiCyber Pre Analysis (`PiCyberPreAnalysis`)
A copy of the PiCyber model with exposure pre-analysis and post-analysis hooks, used to test pre-analysis on accounts-only portfolios (no location file). The pre-analysis hook scales each account's `AnnualRevenue` and writes extra files to the input directory; the post-analysis hook checks those files reached the loss run (OasisPlatform#1502).

## PiWind Dtype (`PiWindDtype`)
An integration test model for running PiWind with non-default data types (for example 8-byte integers, floats and area peril IDs, set through the `OASIS_INT`, `OASIS_FLOAT` and `OASIS_AREAPERIL_TYPE` environment variables).

## PiWind Postcode (`PiWindPostcode`)
This is a variant of the original PiWind model designed for running exposures whose locations are known at postcode level rather than by latitude and longitude. This model demonstrates the disaggregation features of Oasis.

## PiWind Post Loss Amplification (`PiWindPostLossAmplification`)
This is a version of the PiWind model with post loss amplification factors applied. Major catastrophic events can give rise to inflated and/or deflated costs depending on that specific situation. To account for this, the ground up losses produced by the GUL calculation component are multiplied by post loss amplification factors, by the component plapy.

## PiWind Pre Analysis (`PiWindPreAnalysis`)
This model builds upon the original PiWind model with a pre-analysis adjustment hook. This step allows the user to modify input files before they are processed in the analysis. This functionality is utilised by this model by implementing an external geocoder: this checks the location data before it is analysed for any addresses that are missing OED location data. If an address is found to be incomplete, it is geocoded to fill these gaps.

## PiWind S3 (`PiWindS3`)
The PiWind model configured to read its keys and model data from an S3 bucket instead of the local filesystem. It contains the minimal set of files and options needed to run against S3.

## PiWind Single Peril (`PiWindSinglePeril`)
This is a simplified variant of the original PiWind model which has single peril (wind only) and would be a good basis for a single peril model in Oasis

## PiWind Vulnerability Adjustments (`PiWindVulnerability`)
This model showcases how specific adjustments to the vulnerabilities can be introduced in `the analysis_settings.json` file. The `tests` folder contains three examples of the different ways the adjustments can be applied.

## UK Wind Model (`UKWind`)
A large-scale test model covering the whole of the UK, intended for performance and scalability testing. The model has 10,000 events covering 100,000 years of simulated wind losses. The example exposure in `tests/test_1` contains 20 million locations. Model data and exposure files are not bundled in the repository due to their size — run the `get_large_data.sh` script to pull them from S3 before running tests.


# Adding or updating a model

Every model lives in its own top-level directory and follows the same layout, so the shared
test harness (`tests/`), the platform tests and the CI workflows can find and run it without
per-model configuration. The **Model Conventions** workflow
(`.github/workflows/model-conventions.yml`) checks these rules on every push and pull request.
Run the same check locally before opening a PR:

```bash
pip install pyyaml
python scripts/check_model_conventions.py                 # all models
python scripts/check_model_conventions.py --model PiWind  # one model
```

Only files tracked by git are checked, so `git add` new files before running it.

## Model layout

```
<ModelName>/
├── README.md                      # MC001  what the model is and what it demonstrates
├── .env                           # MC002  docker compose defaults (copy from PiWind/.env)
├── docker-compose.yml             # MC002  MC008  platform stack + this model's worker
├── docker/
│   ├── oasislmf.json              # MC002  MC010  MDK config used inside the worker container
│   └── worker-container.yml       # MC002  MC009  the model worker service
├── meta_data/
│   └── model_settings.json        # MC003  model settings shown by the platform
├── keys_data/                     # MC004  lookup config and keys data
├── model_data/                    # MC004  events, footprint, vulnerability, ...
├── src/ ...                       # optional: custom lookup, pre-analysis or runner code
└── tests/
    └── test_1/                    # MC005  one directory per case: test_1, test_2, ...
        ├── oasislmf.json          # MC006  MC007  MDK config for this case
        ├── analysis_settings.json # MC006
        ├── <exposure files>       #        OED location / account / ... files
        ├── README.md              #        optional: what this case covers
        └── expected_results/
            └── output/            # MC013  expected results, compared by --check-results
```

## Rules

| ID    | Rule |
|-------|------|
| MC001 | The model has a `README.md` (exactly that name, not `readme.md`). |
| MC002 | The model has `.env`, `docker-compose.yml`, `docker/oasislmf.json` and `docker/worker-container.yml`. |
| MC003 | `meta_data/model_settings.json` exists (directory `meta_data`, not `meta-data`) and has top-level `model_settings` and `lookup_settings` keys. |
| MC004 | `keys_data/` and `model_data/` exist and each contains at least one committed file. Large data can be downloaded by a script instead (see `UKWind/get_large_data.sh`) as long as something is committed. |
| MC005 | `tests/` contains at least one test case, and every directory in `tests/` is named `test_<N>`. |
| MC006 | Each test case has a valid `oasislmf.json` and `analysis_settings.json`. |
| MC007 | Every relative path in a test's `oasislmf.json` (`*_csv`, `*_json`, `*_dir`, `*_path`, `*_module`, `*_file` keys) exists in the repo, relative to the test directory. |
| MC008 | `docker-compose.yml` includes `../tests/compose/docker-compose.platform.yml` then `docker/worker-container.yml`. |
| MC009 | `docker/worker-container.yml` defines one service, `worker-<modelname in lowercase>`, that extends `worker` from `docker-compose.platform.yml`; sets `OASIS_MODEL_ID` to the directory name and `OASIS_MODEL_SETTINGS_FILE` to `/home/worker/model/meta_data/model_settings.json`; and mounts host paths as `${OASIS_MODELS_ROOT:-../..}/<ModelName>/<path>` at `/home/worker/model/<path>` (with `docker/oasislmf.json` at `/home/worker/model/oasislmf.json`). Every mounted host path must exist. |
| MC010 | `docker/oasislmf.json` is valid JSON with a `model_data_dir`; every absolute path in it is under `/home/worker/model/` and is provided by a volume in `worker-container.yml`. |
| MC011 | The model has a section in this README whose heading includes the directory name in backticks, e.g. ``## PiWind Single Peril (`PiWindSinglePeril`)``. |
| MC012 | No OS, editor or build artefacts are committed (`.DS_Store`, `Thumbs.db`, `__pycache__/`, `*.pyc`). |
| MC013 | *(warning)* Each test case has `expected_results/output/`. Without it the test runs but its results are not checked. |
| MC014 | Every `.json` file in the model is valid JSON. |

Errors fail the workflow; warnings are reported but do not. Where a model genuinely cannot meet a
rule, add it to `KNOWN_EXCEPTIONS` in `scripts/check_model_conventions.py` with the reason. The
finding is then reported as a warning, and the script warns when an exception is no longer needed.

## Adding a new model

1. Copy the closest existing model (`PiWindSinglePeril` is a good minimal starting point) to a new
   top-level directory named in `CamelCase`.
2. Replace the model name everywhere in `docker-compose.yml` and `docker/worker-container.yml`
   (service name, `OASIS_MODEL_ID`, volume paths and comments).
3. Update `meta_data/model_settings.json`, `keys_data/` and `model_data/` with the new model's data,
   and point `docker/oasislmf.json` at the files under `/home/worker/model/`.
4. Add at least one test case in `tests/test_1/`, then generate and check its expected output:
   ```bash
   pytest tests/test_model_runs.py -k <ModelName> --update-results   # writes expected_results/
   pytest tests/test_model_runs.py -k <ModelName> --check-results
   ```
5. Add a section for the model to this README (MC011).
6. If the model cannot run in CI (external API, large data, custom binaries), add it to
   `SKIP_MODELS` in `tests/model_discovery.py` with the reason.
7. Run `python scripts/check_model_conventions.py` and fix anything it reports.

## Updating a model

- Keep the layout above; if you rename or move a file, update `docker/oasislmf.json`,
  `docker/worker-container.yml` and any test `oasislmf.json` that refers to it.
- If a change alters the model's losses, regenerate `expected_results/` for the affected tests
  (`--update-results`) and explain the change in the PR.
- If you fix a deviation listed in `KNOWN_EXCEPTIONS`, remove its entry.
