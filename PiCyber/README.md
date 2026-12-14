# PiCyber

A toy cyber risk model built on the Oasis framework. It uses annual revenue as the exposure
measure and covers a single cyber peril (`CSB`) for accounts in Great Britain.

## Lookup

The built-in lookup (`keys_data/lookup_config.json`) works from the OED account file only:

1. `AnnualRevenue` is binned into a revenue category using `keys_data/AnnualRevenueMap.csv`.
2. The revenue category and `CountryCode` are merged against `keys_data/area_peril_dict.csv`
   and `keys_data/vulnerability_dict.csv` to give the area peril and vulnerability IDs.

## Model data

`model_data/` holds the events, occurrence, footprint, vulnerability and damage bin files as
CSV, with their binary equivalents. `model_data/model_to_bin.sh` regenerates the binaries from
the CSVs.

## Tests

`tests/test_1` runs a small account-only portfolio (`account.csv`) and checks the ground up
losses against `expected_results/output`.
