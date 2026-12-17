# Parameters and sources (verified 2026-12-15 SGT)

Note (package version 4): the saved web pages and the BCA workbook under sources/ and the EMC CSVs under data/usep/ are not redistributed; see ../README.md.

| Parameter | Value | Source | Status |
|---|---|---|---|
| PV hourly output | PVGIS 5.3 seriescalc, PVGIS-ERA5, 1.3521N 103.8198E, 1 kWp, tilt 10 deg, azimuth 0, system loss 14 %, 2005-2023; base year 2018 (1355.2 kWh/kWp, closest to the 19-year mean) | EU JRC PVGIS API v5_3; data/pvgis_hourly_sg_t10.json | fetched |
| PV long-term yield (check) | PVcalc E_y = 1370.36 kWh/kWp, H(i)_y = 1790.89 kWh/m2, total loss -23.48 % | data/pvgis_pvcalc_sg_t10.json | fetched |
| USEP half-hourly | 2024 and 2025, final prices, EMC NEMS DataSync download (value=10, tpcValue=1); annual mean 2025 = 116.58 S$/MWh (EMC Market Report 2025: 116.57), 2024 = 163.22 (EMC: 163.18) | data/usep/*.csv; sources/emc_market_report_2025.md | fetched |
| Regulated LT tariff Q4 2026 | 28.59 c/kWh before GST; components energy 22.18, network 6.10, MSS 0.23, MA/PSO 0.08 c/kWh | SP Group tariff information page | fetched |
| Export, non-contestable LT <1 MWac | prevailing LT tariff minus grid charge, monthly bill credit (modelled 28.59-6.10 = 22.49 c/kWh) | SP Group Solar PV User Guide for Non-Residential Consumers s5.1 | fetched |
| Export, contestable (ECIS) | weighted average nodal price, less market charges; modelled as hourly USEP (market charges and the WANP-USEP difference are not modelled; the sign of the difference is not established, as stated in Sec. 2 of the manuscript) | SP user guide s5.1; SP FAQ (<10 MWac); MTI PQ reply 2022 | fetched; WANP series not obtained |
| Net settlement | per trading period (half-hour), net consumption charged or net generation paid; modelled hourly, export value capped at import price in hours with USEP > retail price | SP user guide s5 | fetched |
| Purchase options | regulated tariff from SP; any licensed retailer if average monthly consumption >= 2,000 kWh; wholesale half-hourly via SP | openelectricitymarket.sg purchase options and FAQs | fetched |
| Retail fixed price | not published for business; proxy = regulated tariff 28.59 c/kWh, sensitivity 24 and 32 c/kWh | scenario | proxy, not an observed business offer (manuscript Sec. 2) |
| Retail TOU plan | bespoke (OEM FAQ); stylised hypothetical off-peak 23:00-07:00 discount 10/20/30 %, mean preserved | OEM FAQ (existence only) | hypothetical |
| Wholesale import adder | network 6.10 + MSS 0.23 + MA/PSO 0.08 c/kWh + EHEUR column of EMC data; HT network tariff structure (contracted capacity) not modelled | SP tariff page; EMC data; EMC market rules App. 6D D.25.1.13 | partial: EHEUR is an indicative estimate not used for settlement; demand and contracted-capacity charges and other settlement items are not modelled (manuscript Secs. 2 and 6.3) |
| Archetype EUI | BCA BEBR 2025 benchmark quartile bounds: office 105/135/165, hotel 188/236/291, retail 254/427/536 kWh/m2/yr (2nd/3rd quartile boundary used as typical) | BCA Building Energy Performance Data xlsx (go.gov.sg/bca-bebr-data) | fetched |
| Archetype GFA (level only) | BCA dataset medians: office 19,200, hotel 16,434, retail 14,721 m2 | same | fetched; normalised results do not depend on it |
| Hourly load shape | DOE commercial reference buildings, new 2004, Miami TMY3 (ASHRAE 1A): LargeOffice, LargeHotel, Stand-aloneRetail; Jun-Sep hour x day-of-week median, mapped to SGT calendar; sensitivity: full-year shape | OpenEI COMMERCIAL_LOAD_DATA_E_PLUS_OUTPUT; Deru et al. 2011 | fetched |
| PV capex | S$1,000/kWp base (EMA: S$1-1.4/Wp; 1,000 kWp industrial approx S$940/kWp); sensitivity S$1,400/kWp | EMA solar FAQ | fetched |
| PV O&M | 1 % of capex per year (EMA: 1-1.45 %) | EMA solar FAQ | fetched |
| PV life | 25 yr | assumption | assumption |
| Battery RTE / life / FOM | 85 % / 15 yr / 2.5 % of capex per yr | NREL ATB 2024 commercial battery storage | fetched |
| Battery installed cost | S$450/kWh base, 250 and 700 sensitivity; main metric is break-even cost (independent of this input) | scenario | assumption |
| Battery duration | 2 h base; 1 h and 4 h sensitivity | assumption | assumption |
| Discount rate | 6 % real base; 4 % and 8 % | assumption | assumption |
| Roof potential ratio rho | max annual PV yield / annual load; swept 0.02-1.5 | definition | - |
| PV packing density for archetype mapping | 0.18 kWp per m2 usable roof (module approx 0.22 kWp/m2 x coverage 0.8) | assumption | assumption |
| Excluded | GST and any tax item; demand/contracted-capacity charges; battery degradation beyond FOM; public holidays; sub-hourly netting | scope | - |
