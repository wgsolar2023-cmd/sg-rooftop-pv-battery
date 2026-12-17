"""Addendum sensitivity: replace the DOE-derived load shape with the measured Singapore
system demand shape (EMC NEMS 'Demand (MW)', 2025, half-hourly averaged to hourly, SGT).
Same case logic as run_all.run_case; only L changes. One shape for all archetypes
(the LP is homogeneous in load, so the annual level does not matter)."""
import sys, json, os, numpy as np
SIM = sys.argv[1]; OUT = sys.argv[2]
sys.path.insert(0, SIM)
import simsg as S, run_all as RA

def sg_demand_shape(year, annual_kwh):
    u = S.load_usep_raw(year)
    h = S.drop_feb29(u.groupby('ts')['Demand (MW)'].mean())
    v = h.values.astype(float); assert len(v) == S.T
    return v / v.sum() * annual_kwh

def run(c, L):
    f = S.pv_year(c['pv_year'])
    usep, eheur = S.usep_hourly(c['price_year'])
    p, e = S.tariff(c['tariff'], usep, eheur, fixed=c['fixed'], tou_disc=c['tou_disc'])
    e = np.minimum(e, p)
    Pmax = c['rho'] * L.sum() / f.sum()
    A_pv = c['cpv'] * (S.crf(c['r'], c['pv_life']) + c['pv_om'])
    A_b = c['cb'] * (S.crf(c['r'], c['b_life']) + c['b_fom'])
    o_opt = S.solve(f, L, p, e, Pmax, A_pv, A_b, dur=c['dur'], rte=c['rte'])
    o_nb = S.solve(f, L, p, e, Pmax, A_pv, A_b, dur=c['dur'], rte=c['rte'], allow_batt=False)
    eps = RA.EPS_FRAC * L.sum() / 365.0
    o_eps = S.solve(f, L, p, e, Pmax, A_pv, A_b, dur=c['dur'], rte=c['rte'], fixP=o_nb['P'], fixE=eps)
    mv = ((o_nb['obj'] - A_pv * o_nb['P']) - (o_eps['obj'] - A_pv * o_eps['P'] - A_b * eps)) / eps
    be = mv / (S.crf(c['r'], c['b_life']) + c['b_fom'])
    ok = all(S.acceptance(o)['pass'] for o in (o_opt, o_nb, o_eps))
    gen = Pmax * f
    return dict(tariff=c['tariff'], rho=c['rho'], be=float(be), roof_util=float(o_opt['P'] / Pmax),
                E_day=float(o_opt['E'] / (L.sum() / 365.0)), ok=bool(ok),
                exp_roof=float(np.maximum(gen - L, 0).sum() / gen.sum()),
                ss_roof=float(np.minimum(gen, L).sum() / L.sum()))

if __name__ == '__main__':
    L = sg_demand_shape(2025, 1e6)
    res = []
    for t in RA.TARIFFS:
        for rho in RA.RHO_SENS:
            c = dict(RA.BASE, tariff=t, rho=rho)
            r = run(c, L); res.append(r); print(json.dumps(r), flush=True)
            json.dump(res, open(OUT, 'w'), indent=1)
    f = S.pv_year(2018)
    onset = {rho: float(np.maximum(rho * L.sum() / f.sum() * f - L, 0).sum() / (rho * L.sum())) for rho in RA.RHO}
    json.dump(dict(cases=res, export_share_roof_limit=onset,
                   shape_stats=dict(load_factor=float(L.mean() / L.max()), min_over_max=float(L.min() / L.max()))),
              open(OUT, 'w'), indent=1)
    print('DONE', json.dumps(onset))
