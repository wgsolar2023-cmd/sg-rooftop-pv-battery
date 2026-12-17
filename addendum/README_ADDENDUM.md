# Addendum: load-shape checks (2026-12-15)

Run separately from run 20261215-212807 with unchanged simsg.py / run_all.py.

## A. Reference buildings re-simulated with Singapore weather (75 cases)
    python3 addendum/sens_sgweather.py sim addendum/loads addendum/sens_sgweather.json
- loads/SGP_PVGIS_TMY.epw: EnergyPlus weather file built from sim/data/pvgis_tmy_sg.json (PVGIS 5.3 TMY, ERA5
  2005-2023), shifted to SGT; sky cover estimated from the diffuse fraction; horizontal IR left to EnergyPlus.
- loads/{OFF,HOT,RET}_sg.idf: EnergyPlus 24.2 example files RefBldgLargeOfficeNew2004_Chicago,
  RefBldgLargeHotelNew2004_Chicago, RefBldgStand-aloneRetailNew2004_Chicago with: Singapore location; glazing
  U 6.93 W/m2K, SHGC 0.25; wall insulation 5 mm; US holidays and daylight saving removed; sizing on the hottest
  (3 May), most humid (7 Jan) and coolest (19 Jan) weather-file days; run period 2025 (1 Jan = Wednesday).
- loads/load_sgweather_*.csv: hourly Electricity:Facility (kWh), 8760 h; loads/*_eplusout.err: EnergyPlus logs.
- sens_sgweather.json / sens_sgweather_vs_base.csv: 3 archetypes x 5 structures x 5 ratios, 2025 inputs.
Result: 75/75 pass; break-even change vs base -88.6 to +29.5 S$/kWh, median 0; export-onset ratios unchanged.
Note: the base Miami profiles (Jun-Sep medians) carry the US daylight-saving one-hour offset; these do not.

## B. Measured Singapore system demand shape (25 cases)
    python3 addendum/sens_sgdemand.py sim addendum/sens_sgdemand.json
EMC NEMS 'Demand (MW)' 2025, hourly, scaled to annual load. 25/25 pass; break-even within the archetype
range in 24/25 cases (T3 at ratio 1.0 is S$1.8/kWh below).

## Corrections made to the manuscript after the run (no change to results)
- lowest aligned annual PV yield is 1302.0 kWh/kWp (2020); 1307.6 was the raw UTC-year sum including 29 Feb.
- export-cap credit reduction is nonzero in ten 2024 T4 cases (max S$312/yr, 0.02 % of baseline bill).

## C. Version 4 checks (2026-12-16)
    python3 addendum/v4_checks.py sim addendum/loads addendum/v4_checks.json
- netting: the fixed-increment solve for hotel, T2, ratio 0.02, 2024 has 402 h of simultaneous import and
  export; import and capped export prices are equal in all of them and netting leaves the objective unchanged.
  Counts over the archived run (from cases.json): joint solves 2 cases / max 2 h (charge+discharge) and
  5 cases / max 1 h (import+export); PV-only solves none; fixed-increment solves 672 cases / max 402 h (import+export).
- crossings: ratio at which roof-limit exports reach 5 % of generation (hotel, office, retail):
  base 0.258, 0.357, 0.516; Singapore-weather profiles 0.282, 0.325, 0.475; base shifted one hour later
  0.259, 0.360, 0.503.
- resolution: 1 kWh price-arbitrage LP on the T4 import price. Hourly 823.12 (2024) and 306.33 (2025) S$/kWh,
  equal to the model at ratio 0.05; half-hourly 892.61 and 333.98; without EHEUR 830.49 and 308.25;
  2024 95th-percentile clip leaves one hour at -0.270 S$/kWh, a zero floor gives 303.09 against 304.14.
- discharge_cost_stress: joint re-optimisation with an added cost per kWh discharged (0, 0.005, 0.01, 0.02 S$/kWh),
  T4 and T5, 2024 and 2025, ratios 0.05 and 0.6, three archetypes (96 cases, load normalised to 1 GWh/yr).
  2025 T4 at ratio 0.6: storage remains for hotel and office at 0.005 and for none at 0.01.
- discharge_cost_stress acceptance (v4, 16 Dec): objective recomputed including the added cost (max relative error 4.6e-14), charge/discharge power limits and signs checked; 96/96 pass, results unchanged.
- canonical_sha.py: reproducible per-case digests (see the root README).
The manuscript tally of 1551 run records corresponds to 1524 distinct parameter combinations.
