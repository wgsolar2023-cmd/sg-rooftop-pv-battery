"""simsg.py - Singapore commercial rooftop PV + battery sizing LP (WG SOLAR tech review, 2026-12-15).
All inputs are public; see params_sources.md. No tax items are modelled."""
import json, hashlib, glob, os, numpy as np, pandas as pd
from scipy.optimize import linprog
from scipy import sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
SRC = os.path.join(HERE, '..', 'sources')
T = 8760

# ---------------- tariff constants (S$/kWh, before GST) ----------------
# SP Group tariff information page, Q4 2026 (1 Oct-31 Dec 2026), fetched 2026-12-15
REG_TARIFF = 0.2859          # low-tension electricity tariff, w/o GST
NETWORK = 0.0610             # network costs component
MSS = 0.0023                 # market support services fee
MAPSO = 0.0008               # market admin & PSO fee
SCT_EXPORT = REG_TARIFF - NETWORK   # SP user guide: 'prevailing LT tariff minus grid charge'

# ---------------- archetypes: BCA BEBR 2025 benchmark quartile bounds (kWh/m2/yr) ---------
ARCH = {
    'OFF': dict(doe='LargeOffice', eui=135.0, eui_lo=105.0, eui_hi=165.0, gfa=19200.0),
    'HOT': dict(doe='LargeHotel', eui=236.0, eui_lo=188.0, eui_hi=291.0, gfa=16434.0),
    'RET': dict(doe='Stand-aloneRetail', eui=427.0, eui_lo=254.0, eui_hi=536.0, gfa=14721.0),
}

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def sha_array(a):
    return hashlib.sha256(np.ascontiguousarray(np.asarray(a, dtype=np.float64)).tobytes()).hexdigest()

def crf(r, n):
    return r * (1 + r) ** n / ((1 + r) ** n - 1)

def drop_feb29(idx_series):
    return idx_series[~((idx_series.index.month == 2) & (idx_series.index.day == 29))]

# ---------------- PV: PVGIS 5.3 ERA5 seriescalc, 1 kWp, 10 deg, loss 14 % ----------
def pv_year(year, path=os.path.join(DATA, 'pvgis_hourly_sg_t10.json')):
    """Hourly AC output (kW per kWp) for SGT calendar year 'year' (8760, Feb 29 dropped).
    PVGIS stamps 'YYYYMMDD:HH30' in UTC; value is taken as the mean of UTC hour HH..HH+1."""
    d = json.load(open(path))['outputs']['hourly']
    t = pd.to_datetime([r['time'][:11] for r in d], format='%Y%m%d:%H')
    s = pd.Series([r['P'] / 1000.0 for r in d], index=t + pd.Timedelta(hours=8))  # to SGT
    full = pd.date_range(f'{year}-01-01 00:00', f'{year}-12-31 23:00', freq='h')
    s = s.reindex(full).fillna(0.0)   # only 8 night hours of 2005-01-01 SGT can be missing
    s = drop_feb29(s)
    assert len(s) == T
    return s.values

def pv_emc_shape(price_year, annual_yield):
    """Coincident shape: EMC NEMS 'Solar (MW)' half-hourly, scaled to annual_yield kWh/kWp."""
    u = load_usep_raw(price_year)
    h = u.groupby('ts')['Solar (MW)'].mean()
    h = drop_feb29(h)
    v = h.values.astype(float)
    assert len(v) == T
    return v / v.sum() * annual_yield

# ---------------- prices: EMC NEMS half-hourly USEP ----------------
def load_usep_raw(year):
    fs = sorted(glob.glob(os.path.join(DATA, 'usep', f'usep_{year}_*.csv')))
    u = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    st = pd.to_datetime(u['Date'] + ' ' + u['Period'].str[:5], format='%d-%b-%Y %H:%M')
    u['ts'] = st.dt.floor('h')
    return u

def usep_hourly(year):
    """Returns (usep, eheur) in S$/kWh, 8760 SGT hours (hourly mean of two trading periods)."""
    u = load_usep_raw(year)
    g = u.groupby('ts')[['USEP ($/MWh)', 'EHEUR ($/MWh)']].mean() / 1000.0
    g = g[~((g.index.month == 2) & (g.index.day == 29))]
    assert len(g) == T, len(g)
    return g['USEP ($/MWh)'].values, g['EHEUR ($/MWh)'].values

# ---------------- loads: DOE commercial reference buildings (Miami, TMY3, 1A) -------
def doe_raw(name):
    d = pd.read_csv(os.path.join(SRC, f'doe_miami_{name}.csv'))
    v = d.iloc[:, 1].values.astype(float)   # Electricity:Facility [kW](Hourly)
    assert len(v) == T
    return v

def load_profile(arch, year, annual_kwh, mode='weekly'):
    """mode='weekly': hour-by-day-of-week median of DOE Jun-Sep days (no seasonality,
    tropical approximation), applied to the SGT calendar of 'year'.
    mode='seasonal': DOE full-year profile used as-is (day 0 = DOE day type of Jan 1).
    Scaled so that the annual sum equals annual_kwh."""
    v = doe_raw(ARCH[arch]['doe']).reshape(365, 24)
    if mode == 'seasonal':
        prof = v.reshape(-1)
    else:
        days = np.arange(151, 273)            # Jun 1 - Sep 30 of DOE year
        dow_doe = days % 7                    # DOE day 0 treated as Sunday (weekly cycle preserved)
        tab = np.zeros((7, 24))
        for k in range(7):
            tab[k] = np.median(v[days[dow_doe == k]], axis=0)
        cal = pd.date_range(f'{year}-01-01', f'{year}-12-31', freq='D')
        cal = cal[~((cal.month == 2) & (cal.day == 29))]
        dow = ((cal.dayofweek.values + 1) % 7)   # pandas Mon=0 -> Sun=0 convention
        prof = tab[dow].reshape(-1)
    return prof / prof.sum() * annual_kwh

# ---------------- tariff structures ----------------
def tariff(name, usep, eheur, fixed=REG_TARIFF, tou_disc=0.20):
    """Returns (import price p_t, export price e_t), S$/kWh."""
    one = np.ones(T)
    if name == 'T1_REG_SCT':
        return REG_TARIFF * one, SCT_EXPORT * one
    if name == 'T2_FIX_ECIS':
        return fixed * one, usep.copy()
    if name == 'T3_FIX_NOEXP':
        return fixed * one, 0.0 * one
    if name == 'T4_WHS':
        return usep + eheur + NETWORK + MSS + MAPSO, usep.copy()
    if name == 'T5_TOU_ECIS':   # stylised, hypothetical: off-peak 23:00-07:00 at (1-disc), mean preserved
        h = np.tile(np.arange(24), 365)
        off = (h >= 23) | (h < 7)
        p = np.where(off, 1 - tou_disc, 1.0)
        p = p / p.mean() * fixed
        return p, usep.copy()
    raise ValueError(name)

# ---------------- LP ----------------
def solve(f, L, p, e, Pmax, A_pv, A_b, dur=2.0, rte=0.85, fixP=None, fixE=None, allow_batt=True):
    """min A_pv*P + A_b*E + sum p*g - sum e*x
    vars: [P, E, g(T), x(T), c(T), d(T), s(T)]; E = usable energy (kWh), power = E/dur."""
    eta = np.sqrt(rte)
    n = 2 + 5 * T
    iP, iE = 0, 1
    ig, ix, ic, idd, iss = 2, 2 + T, 2 + 2 * T, 2 + 3 * T, 2 + 4 * T
    I = sp.identity(T, format='csr')
    Z = sp.csr_matrix((T, 1))
    fcol = sp.csr_matrix(f.reshape(-1, 1))
    # balance: f P + g + d - x - c = L
    Aeq1 = sp.hstack([fcol, Z, I, -I, -I, I, sp.csr_matrix((T, T))])
    # soc: s_t - s_{t-1} - eta c_t + d_t/eta = 0, cyclic
    Dm = (I - sp.eye(T, k=-1, format='csr')).tolil(); Dm[0, T - 1] = -1; Dm = Dm.tocsr()
    Aeq2 = sp.hstack([Z, Z, sp.csr_matrix((T, T)), sp.csr_matrix((T, T)), -eta * I, (1 / eta) * I, Dm])
    Aeq = sp.vstack([Aeq1, Aeq2]).tocsr(); beq = np.concatenate([L, np.zeros(T)])
    ecol = sp.csr_matrix(-np.ones((T, 1)))
    ZT = sp.csr_matrix((T, T))
    A1 = sp.hstack([Z, ecol, ZT, ZT, ZT, ZT, I])                 # s - E <= 0
    A2 = sp.hstack([Z, ecol / dur, ZT, ZT, I, ZT, ZT])          # c - E/dur <= 0
    A3 = sp.hstack([Z, ecol / dur, ZT, ZT, ZT, I, ZT])          # d - E/dur <= 0
    A4 = sp.hstack([-fcol, Z, ZT, I, ZT, ZT, ZT])               # x - f P <= 0
    Aub = sp.vstack([A1, A2, A3, A4]).tocsr(); bub = np.zeros(4 * T)
    c = np.zeros(n); c[iP] = A_pv; c[iE] = A_b
    c[ig:ig + T] = p; c[ix:ix + T] = -e
    bounds = [(0, Pmax), (0, None)] + [(0, None)] * (5 * T)
    if fixP is not None: bounds[0] = (fixP, fixP)
    if fixE is not None: bounds[1] = (fixE, fixE)
    if not allow_batt: bounds[1] = (0, 0)
    res = linprog(c, A_ub=Aub, b_ub=bub, A_eq=Aeq, b_eq=beq, bounds=bounds, method='highs',
                  options=dict(presolve=True, time_limit=float(os.environ.get('LP_TIME_LIMIT', '300')), primal_feasibility_tolerance=1e-9, dual_feasibility_tolerance=1e-9))
    if res.status != 0:
        raise RuntimeError(f'LP status {res.status}: {res.message}')
    z = res.x
    o = dict(status=int(res.status), obj=float(res.fun), P=float(z[iP]), E=float(z[iE]),
             g=z[ig:ig + T], x=z[ix:ix + T], c=z[ic:ic + T], d=z[idd:idd + T], s=z[iss:iss + T],
             f=f, L=L, p=p, e=e, Pmax=Pmax, A_pv=A_pv, A_b=A_b, dur=dur, rte=rte)
    return o

def acceptance(o, tol=1e-6):
    """Hard checks on a solved case; returns dict of booleans and residuals."""
    f, L, P, E = o['f'], o['L'], o['P'], o['E']
    g, x, c, d, s = o['g'], o['x'], o['c'], o['d'], o['s']
    eta = np.sqrt(o['rte']); scale = max(1.0, L.max())
    bal = f * P + g + d - x - c - L
    soc = s - np.roll(s, 1) - eta * c + d / eta
    obj_re = o['A_pv'] * P + o['A_b'] * E + float(o['p'] @ g) - float(o['e'] @ x)
    chk = dict(
        finite=bool(all(np.all(np.isfinite(a)) for a in (g, x, c, d, s))),
        balance_max=float(np.abs(bal).max() / scale),
        soc_max=float(np.abs(soc).max() / scale),
        soc_bounds=bool(s.min() >= -tol * scale and s.max() <= E + tol * scale),
        pv_bound=bool(P <= o['Pmax'] * (1 + 1e-9) + 1e-9),
        export_le_pv=bool(np.all(x <= f * P + tol * scale)),
        simult_cd_h=int(np.sum((c > 1e-4 * scale) & (d > 1e-4 * scale))),
        simult_gx_h=int(np.sum((g > 1e-4 * scale) & (x > 1e-4 * scale))),
        obj_rel_err=float(abs(obj_re - o['obj']) / max(1.0, abs(o['obj']))),
    )
    chk['pass'] = bool(chk['finite'] and chk['balance_max'] < 1e-6 and chk['soc_max'] < 1e-6 and chk['soc_bounds']
                       and chk['pv_bound'] and chk['export_le_pv'] and chk['obj_rel_err'] < 1e-7)
    return chk

def metrics(o, base_bill):
    f, L, P, E = o['f'], o['L'], o['P'], o['E']
    gen = f * P; x = o['x']; d = o['d']; c = o['c']; g = o['g']
    pv_used = gen.sum() - x.sum()
    bill = float(o['p'] @ g - o['e'] @ x)
    m = dict(P_kWp=P, E_kWh=E, roof_util=(P / o['Pmax'] if o['Pmax'] > 0 else 0.0),
             roof_binding=bool(o['Pmax'] - P <= 1e-6 * max(1, o['Pmax'])),
             pv_gen_kWh=float(gen.sum()), export_kWh=float(x.sum()),
             self_cons=float(pv_used / gen.sum()) if gen.sum() > 0 else None,
             self_suff=float((L.sum() - g.sum() + c.sum() - d.sum() + d.sum()) / L.sum()) if False else float(1 - g.sum() / L.sum()),
             grid_import_kWh=float(g.sum()), batt_throughput_kWh=float(d.sum()),
             equiv_cycles=float(d.sum() / E) if E > 1e-6 else 0.0,
             energy_bill=bill, base_bill=base_bill, bill_saving=base_bill - bill,
             net_annual_benefit=base_bill - o['obj'], annualised_capex=o['A_pv'] * P + o['A_b'] * E)
    return m
