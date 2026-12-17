# Rooftop PV-battery sizing for Singapore commercial buildings: the roles of roof area and export compensation

Code, redistributable inputs and results for the manuscript "Rooftop PV-battery sizing for Singapore commercial buildings: the roles of roof area and export compensation" (Gang Wang, WG Solar Pte Ltd). Package version 4,
16 December 2026.

## Contents
- sim/            model (simsg.py), case grid (run_all.py), diagnostics, tests, PVGIS inputs, archived run
                  results/20261215-212807 (cases.json, summary.csv, manifest.json, ...). See sim/README.md.
- addendum/       checks run after the archived run with unchanged model code. See addendum/README_ADDENDUM.md.
- figs/           manuscript figures.
- sources/        DOE reference-building load files; sources/README.md lists what is not redistributed.
- requirements.txt, LICENSE.txt, .zenodo.json, MANIFEST_v4.json (SHA-256 of every file in the package)

## What is not included, and why
- EMC half-hourly price files (24 CSVs). Download steps and checksums: sim/data/usep/README.md.
- The nine hourly dispatch files (hourly_*.npz) of the archived run, because they contain hourly prices derived
  from the EMC files. run_all.py writes them again once the EMC files are in place.
- The BCA workbook and saved web pages. See sources/README.md.
Without the EMC files, tests_acceptance.py, run_all.py, spike_diag.py and the addendum scripts stop at the price
loader. The archived results can still be read and checked.

## Checking the archive without re-running
    python3 addendum/canonical_sha.py sim/results/20261215-212807/cases.json /tmp/check.json
The printed digest must equal "all" in sim/results/20261215-212807/cases_canonical_sha.json, and the SHA-256 of
cases.json must equal cases_json_sha in manifest.json. The older per-case field case_sha cannot be recomputed
from cases.json: it was taken while each record still held a local output path and before dt_s was added.

## Re-running (after restoring the EMC files)
    cd sim
    python3 tests_acceptance.py
    NPROC=2 python3 run_all.py
    python3 spike_diag.py results/<run_id>/spike_diag.json
    python3 analyze.py results/<run_id>
    cd ..
    python3 addendum/sens_sgweather.py sim addendum/loads addendum/sens_sgweather.json
    python3 addendum/sens_sgdemand.py sim addendum/sens_sgdemand.json
    python3 addendum/v4_checks.py sim addendum/loads addendum/v4_checks.json
A different solver version can return a different, equally optimal dispatch, so counts of simultaneous flows
may differ while objectives agree.

## Known limits of reproducibility
- The EnergyPlus weather file (addendum/loads/SGP_PVGIS_TMY.epw), the three model files and the resulting hourly
  load CSVs are included as files. The scripts that built the weather file from the PVGIS TMY and converted the
  EnergyPlus output to CSV are not included; addendum/README_ADDENDUM.md describes the steps.
- EnergyPlus reported 44, 36 and 10 warnings and no severe errors for the office, hotel and retail runs
  (addendum/loads/*_eplusout.err).

## Licences
Code: MIT. The author's results, figures and documentation: CC BY 4.0. PVGIS data (c) European Union, reused
with attribution. DOE reference-building data are from the US Department of Energy via OpenEI. Third-party
inputs remain under their providers' terms.
