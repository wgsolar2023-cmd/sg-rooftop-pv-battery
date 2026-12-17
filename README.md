# PV-battery sizing for Singapore commercial rooftops

An hourly linear-programming model that sizes PV and battery storage for three commercial building archetypes under five tariff structures, with a limited roof area.

逐时线性规划模型：在屋顶面积受限、五种电价结构下，为三类商业建筑确定光伏和储能容量。

## Run

```sh
pip install -r requirements.txt
cd sim
python3 tests_acceptance.py
NPROC=4 python3 run_all.py     # 1551 cases; add "hourly" for a 9-case check
```

## Check

On 17 December 2026 the acceptance tests all passed and the nine `hourly` cases gave the same battery capacities as the archived run. The full set of 1551 cases was not re-run. Both steps need the price files below.

## Contents

- `sim/` model, case grid, tests, PVGIS inputs, archived results
- `addendum/` later checks
- `figs/` figures
- `sources/` DOE reference-building loads

## Data

The EMC half-hourly price files are not redistributed, and the model does not run without them. `sim/data/usep/README.md` gives the download steps; `manifest.json` in the results folder gives the checksums. See `LICENSE-NOTES.txt` for the other inputs.

Archive of the paper: https://doi.org/10.5281/zenodo.25266274

## Licence and AI use

Code: MIT (`LICENSE`). Third-party data keep their source terms. AI tools helped write this code; see `AI_ASSISTANCE.md`.

Author: Gang Wang (WG Solar Pte Ltd, Singapore), ORCID [0009-0005-6614-9558](https://orcid.org/0009-0005-6614-9558)
