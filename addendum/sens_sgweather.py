"""Addendum sensitivity: DOE reference buildings (LargeOffice, LargeHotel, Stand-aloneRetail,
new 2004) re-simulated in EnergyPlus 24.2 with a Singapore typical-year weather file built from
the PVGIS 5.3 TMY (ERA5, 2005-2023) and the 2025 calendar (1 Jan = Wednesday, no holidays).
Hourly Electricity:Facility replaces the Miami-derived load shape; everything else as run_all.run_case."""
import sys, json, os, numpy as np, pandas as pd
from multiprocessing import Pool
SIM, LOADS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SIM); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simsg as S, run_all as RA
from sens_sgdemand import run

def load(arch):
    v = pd.read_csv(os.path.join(LOADS, f'load_sgweather_{arch}.csv'))['kWh'].values.astype(float)
    assert len(v) == S.T
    return v / v.sum() * 1e6

def one(args):
    arch, t, rho = args
    r = run(dict(RA.BASE, tariff=t, rho=rho), load(arch)); r['arch'] = arch
    return r

if __name__ == '__main__':
    jobs = [(a, t, rho) for a in ('OFF', 'HOT', 'RET') for t in RA.TARIFFS for rho in RA.RHO_SENS]
    with Pool(2) as p:
        res = p.map(one, jobs, chunksize=1)
    f = S.pv_year(2018); onset = {}
    for a in ('OFF', 'HOT', 'RET'):
        L = load(a)
        onset[a] = {rho: float(np.maximum(rho * L.sum() / f.sum() * f - L, 0).sum() / (rho * L.sum())) for rho in RA.RHO}
    json.dump(dict(cases=res, export_share_roof_limit=onset), open(OUT, 'w'), indent=1)
    print('DONE', len(res), all(r['ok'] for r in res))
