# EMC half-hourly price files (not redistributed)

The 24 monthly files usep_2024_01.csv ... usep_2025_12.csv are EMC material and are not included here.
To rebuild them:
1. Open the EMC price information page, https://www.emcsg.com/marketdata/priceinformation.
2. For each month of 2024 and 2025 download the half-hourly final prices as CSV (the files used here came from
   the NEMS DataSync download with value=10, tpcValue=1). Columns used: Date, Period, Demand (MW), Solar (MW),
   USEP ($/MWh), EHEUR ($/MWh).
3. Save each file here as usep_YYYY_MM.csv.
4. Check each file against data_sha in ../../results/20261215-212807/manifest.json (SHA-256).
EMC may revise or reformat its files; a checksum mismatch means the inputs differ from those of the archived run.
