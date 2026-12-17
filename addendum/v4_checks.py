"""v4_checks.py - additional checks added in manuscript version 4 (2026-12-16).
Usage: python3 v4_checks.py <sim_dir> <loads_dir> <out_json>
 A  simultaneous import/export in the fixed-increment solve: netting leaves the objective unchanged
 B  joint re-optimisation with an added cost per kWh discharged (decision stress test)
 C  continuous roof-potential ratio at which roof-limit exports reach 5 % of generation
 D  1 kWh price-arbitrage LP at hourly and half-hourly resolution (T4 import price)
 E  price floor check for the percentile-clipped diagnostic
"""
import sys, json, os, itertools, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy.optimize import linprog, brentq
from scipy import sparse as sp
SIM, LOADS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SIM)
import simsg as S, run_all as RA

KB = S.crf(0.06, 15) + 0.025
A_PV = 1000.0 * (S.crf(0.06, 25) + 0.01)
ADD = S.NETWORK + S.MSS + S.MAPSO
W = 0.0   # added cost per kWh discharged, set per process

def _linprog_w(c, *a, **k):
    c = np.array(c, dtype=float); c[2 + 3 * S.T:2 + 4 * S.T] += W
    return linprog(c, *a, **k)

def inputs(arch, year, tf, rho, load=None):
    f = S.pv_year(2018)
    L = S.load_profile(arch, year, 1e6) if load is None else load
    u, eh = S.usep_hourly(year)
    p, e = S.tariff(tf, u, eh); e = np.minimum(e, p)
    return f, L, p, e, rho * L.sum() / f.sum()

# ---------- A ----------
def check_netting():
    f, L, p, e, Pmax = inputs('HOT', 2024, 'T2_FIX_ECIS', 0.02)
    L = L / 1e6 * S.ARCH['HOT']['eui'] * S.ARCH['HOT']['gfa']; Pmax = 0.02 * L.sum() / f.sum()
    nb = S.solve(f, L, p, e, Pmax, A_PV, 450 * KB, allow_batt=False)
    eps = RA.EPS_FRAC * L.sum() / 365
    oe = S.solve(f, L, p, e, Pmax, A_PV, 450 * KB, fixP=nb['P'], fixE=eps)
    scale = max(1.0, L.max()); m = (oe['g'] > 1e-4 * scale) & (oe['x'] > 1e-4 * scale)
    k = np.minimum(oe['g'], oe['x'])
    return dict(simult_gx_h=int(m.sum()), max_abs_p_minus_e_in_those_hours=float(np.abs(p[m] - e[m]).max()) if m.any() else 0.0,
                objective_change_after_netting=float(((p - e) * k).sum()), hours_e_equals_p=int(np.sum(np.abs(p - e) < 1e-12)))

# ---------- B ----------
def stress_one(a):
    global W
    arch, year, tf, rho, w = a
    f, L, p, e, Pmax = inputs(arch, year, tf, rho)
    W = 0.0; S.linprog = linprog
    nb = S.solve(f, L, p, e, Pmax, A_PV, 450 * KB, allow_batt=False)
    W = w; S.linprog = _linprog_w
    o = S.solve(f, L, p, e, Pmax, A_PV, 450 * KB)
    W = 0.0; S.linprog = linprog
    acc = S.acceptance(o)
    # independent objective check including the added discharge cost, plus power and sign checks
    scale = max(1.0, L.max())
    obj_re = o['A_pv'] * o['P'] + o['A_b'] * o['E'] + float(o['p'] @ o['g']) - float(o['e'] @ o['x']) + w * float(o['d'].sum())
    obj_err = abs(obj_re - o['obj']) / max(1.0, abs(o['obj']))
    lim = o['E'] / o['dur'] + 1e-6 * scale
    pw_ok = bool(o['c'].max() <= lim and o['d'].max() <= lim)
    nn_ok = bool(min(o['g'].min(), o['x'].min(), o['c'].min(), o['d'].min(), o['s'].min()) >= -1e-6 * scale)
    acc_ok = bool(acc['finite'] and acc['balance_max'] < 1e-6 and acc['soc_max'] < 1e-6 and acc['soc_bounds'] and acc['pv_bound']
                  and acc['export_le_pv'] and obj_err < 1e-7 and pw_ok and nn_ok)
    Lreal = S.ARCH[arch]['eui'] * S.ARCH[arch]['gfa']
    gain = nb['obj'] - o['obj']          # S$/yr per GWh annual load, includes the added cost
    E = o['E'] if o['E'] > 1e-6 else 0.0
    return dict(arch=arch, price_year=year, tariff=tf, rho=rho, add_cost=w, ok=acc_ok, obj_rel_err=obj_err, power_ok=pw_ok, nonneg_ok=nn_ok,
                E_pct_daily_load=100 * E / (1e6 / 365), net_gain_SGD_per_MWh_load=max(gain, 0.0) / 1000.0 if gain > 1e-6 else 0.0,
                E_kWh_archetype=E * Lreal / 1e6, net_gain_SGD_archetype=(gain if gain > 1e-6 else 0.0) * Lreal / 1e6,
                discharge_kWh_archetype=float(o['d'].sum()) * Lreal / 1e6, roof_full=bool(Pmax - o['P'] <= 1e-6 * Pmax))

# ---------- C ----------
def share(rho, f, L):
    return float(np.maximum(rho * L.sum() / f.sum() * f - L, 0).sum() / (rho * L.sum()))

def crossings():
    f = S.pv_year(2018); out = {}
    for a in ('HOT', 'OFF', 'RET'):
        Lb = S.load_profile(a, 2025, 1e6)
        Ls = pd.read_csv(os.path.join(LOADS, f'load_sgweather_{a}.csv'))['kWh'].values.astype(float)
        g = lambda L: brentq(lambda r: share(r, f, L) - 0.05, 0.02, 1.5, xtol=1e-7)
        out[a] = dict(base=g(Lb), sg_weather=g(Ls), base_shifted_1h_later=g(np.roll(Lb, 1)),
                      share_base_rho015=share(0.15, f, Lb))
    a = S.ARCH['RET']; out['RET']['one_storey_rho_at_full_roof'] = 0.18 * S.pv_year(2018).sum() / a['eui']
    return out

# ---------- D, E ----------
def arb(price, dt, dur=2.0, rte=0.85):
    """Annual arbitrage revenue (S$/yr) of 1 kWh usable, power 1/dur kW, cyclic SOC, price in S$/kWh per step."""
    n = len(price); eta = np.sqrt(rte); I = sp.identity(n, format='csr')
    Dm = (I - sp.eye(n, k=-1, format='csr')).tolil(); Dm[0, n - 1] = -1; Dm = Dm.tocsr()
    Aeq = sp.hstack([-eta * dt * I, (dt / eta) * I, Dm]).tocsr()
    c = np.concatenate([price * dt, -price * dt, np.zeros(n)])
    b = [(0, 1 / dur)] * (2 * n) + [(0, 1.0)] * n
    r = linprog(c, A_eq=Aeq, b_eq=np.zeros(n), bounds=b, method='highs')
    assert r.status == 0
    cc, dd = r.x[:n], r.x[n:2 * n]
    return -r.fun, int(np.sum((cc > 1e-7) & (dd > 1e-7)))

def halfhour(year):
    u = S.load_usep_raw(year)
    st = pd.to_datetime(u['Date'] + ' ' + u['Period'].str[:5], format='%d-%b-%Y %H:%M')
    d = pd.DataFrame(dict(u=u['USEP ($/MWh)'].values / 1000.0, eh=u['EHEUR ($/MWh)'].values / 1000.0), index=st).sort_index()
    d = d[~((d.index.month == 2) & (d.index.day == 29))]
    assert len(d) == 17520 and d.index.is_unique
    return d['u'].values, d['eh'].values

def resolution():
    out = {}
    for y in (2024, 2025):
        u, eh = S.usep_hourly(y); u2, eh2 = halfhour(y); r = {}
        def be(price, dt):
            rev, ov = arb(price, dt); return dict(BE=rev / KB, simult_cd_steps=ov)
        r['hourly_with_EHEUR'] = be(u + eh + ADD, 1.0)
        r['hourly_no_EHEUR'] = be(u + ADD, 1.0)
        r['halfhourly_with_EHEUR'] = be(u2 + eh2 + ADD, 0.5)
        for q in (99.0, 95.0):
            cap = float(np.percentile(u, q)); uc = np.minimum(u, cap); p = uc + eh + ADD
            r[f'hourly_clip{q:.0f}_with_EHEUR'] = dict(be(p, 1.0), min_import_price=float(p.min()), hours_negative=int((p < 0).sum()))
            r[f'hourly_clip{q:.0f}_no_EHEUR'] = be(uc + ADD, 1.0)
            r[f'hourly_clip{q:.0f}_floor0'] = be(np.maximum(p, 0.0), 1.0)
        r['min_import_price_unclipped'] = float((u + eh + ADD).min())
        out[y] = r
    return out

if __name__ == '__main__':
    res = dict(netting=check_netting(), crossings=crossings(), resolution=resolution())
    jobs = list(itertools.product(('HOT', 'OFF', 'RET'), (2024, 2025), ('T4_WHS', 'T5_TOU_ECIS'), (0.05, 0.6), (0.0, 0.005, 0.01, 0.02)))
    with Pool(2) as pool:
        res['discharge_cost_stress'] = pool.map(stress_one, jobs, chunksize=1)
    json.dump(res, open(OUT, 'w'), indent=1)
    print('DONE', len(res['discharge_cost_stress']), all(r['ok'] for r in res['discharge_cost_stress']))
