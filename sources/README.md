# Sources

Included: DOE commercial reference building hourly loads (Miami, TMY3). sim/simsg.py uses LargeOffice, LargeHotel and
Stand-aloneRetail. MediumOffice and StripMall were downloaded as candidates and not used; they stay because
run_all.py hashes every doe_miami_*.csv into data_sha of the run manifest.

Not redistributed:
- BCA Building Energy Performance Data workbook (bca_bebr_data.xlsx). Download from go.gov.sg/bca-bebr-data.
  SHA-256 of the copy used (fetched 15 December 2026): 419a94e8ba1a03e96a1e13a3934508976945dd6ea75bf9a28dcab600d7dd842e
  Only the benchmark quartile bounds and median GFA values in sim/simsg.py (ARCH) come from it.
- Saved copies of SP Group, EMA, EMC, Open Electricity Market, METI and NREL web pages. Their URLs and access
  dates are listed in sim/params_sources.md and in the manuscript reference list.
