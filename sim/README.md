# Simulation package: Singapore commercial rooftop PV + battery sizing (WG SOLAR tech review, 2026-12-15 SGT)

Reproduce (Python 3.13, numpy, pandas, scipy>=1.11 with HiGHS, matplotlib, openpyxl):

    python3 tests_acceptance.py            # data + model acceptance tests (17 checks incl. failure injection)
    NPROC=7 python3 run_all.py             # 1551 cases -> results/<run_id>/cases.json, progress.jsonl, manifest.json
    python3 spike_diag.py results/<run_id>/spike_diag.json
    python3 analyze.py results/<run_id>    # figs/ (one level up), summary.csv, key_numbers.json, sensitivity_summary.csv

Files
- simsg.py: data loaders (PVGIS, EMC USEP, DOE load shapes), tariff structures T1-T5, LP model, acceptance checks, metrics.
- run_all.py: case grid, break-even battery cost, sensitivities, sha256 per case (case_sha), manifest with code/data sha256.
- params_sources.md: every parameter with its source and status (fetched / assumption / proxy or partial, with the limitation stated).
- data/: PVGIS 5.3 responses (hourly 2005-2023, PVcalc, TMY). The EMC half-hourly CSVs are not included in package v4; see data/usep/README.md.
- ../sources/: DOE reference-building hourly loads (Miami TMY3). The BCA workbook and saved pages are not included in package v4; see ../sources/README.md.
- results/20261215-212807/: the run used in the paper (1551/1551 cases pass), addendum_manifest.json (files produced after the run), cases_canonical_sha.json, and ../../MANIFEST_v4.json at the package root. The nine hourly_*.npz files are omitted on purpose because they contain EMC-derived hourly prices.

Scope notes: no GST or other tax items; no demand charges; hourly netting; archetypes only, no real building.
