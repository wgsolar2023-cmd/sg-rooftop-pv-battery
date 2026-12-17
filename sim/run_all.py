"""run_all.py - case grid, break-even battery cost, sensitivities, manifest + sha256 guards."""
import json, os, sys, time, hashlib, platform, itertools, numpy as np, scipy, pandas as pd
from multiprocessing import Pool
import simsg as S

HERE = os.path.dirname(os.path.abspath(__file__))
RHO = [0.02, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.60, 0.80, 1.00, 1.50]
RHO_SENS = [0.05, 0.10, 0.30, 0.60, 1.00]
TARIFFS = ['T1_REG_SCT', 'T2_FIX_ECIS', 'T3_FIX_NOEXP', 'T4_WHS', 'T5_TOU_ECIS']
BASE = dict(pv_year=2018, price_year=2025, cpv=1000.0, pv_om=0.01, pv_life=25, cb=450.0, b_fom=0.025,
            b_life=15, r=0.06, dur=2.0, rte=0.85, fixed=S.REG_TARIFF, tou_disc=0.20, shape='weekly', pvshape='pvgis')
EPS_FRAC = 0.0025   # epsilon battery = 0.25 % of mean daily load (kWh)

def case_id(c):
    return '|'.join(f'{k}={c[k]}' for k in sorted(c))

def run_case(c):
    a = S.ARCH[c['arch']]
    Lsum = a['eui'] * a['gfa']   # level is irrelevant for normalised results (LP is homogeneous)
    f = S.pv_year(c['pv_year'])
    if c['pvshape'] == 'emc':
        f = S.pv_emc_shape(c['price_year'], f.sum())
    L = S.load_profile(c['arch'], c['price_year'], Lsum, mode=c['shape'])
    usep, eheur = S.usep_hourly(c['price_year'])
    p, e = S.tariff(c['tariff'], usep, eheur, fixed=c['fixed'], tou_disc=c['tou_disc'])
    e_raw = e.copy()
    e = np.minimum(e, p)   # net settlement per trading period: cap export value at import price (conservative)
    Pmax = c['rho'] * L.sum() / f.sum()
    A_pv = c['cpv'] * (S.crf(c['r'], c['pv_life']) + c['pv_om'])
    A_b = c['cb'] * (S.crf(c['r'], c['b_life']) + c['b_fom'])
    base_bill = float(p @ L)
    out = dict(case=c, inputs_sha=dict(f=S.sha_array(f), L=S.sha_array(L), p=S.sha_array(p), e=S.sha_array(e)),
               Pmax_kWp=Pmax, A_pv=A_pv, A_b=A_b, annual_load_kWh=float(L.sum()), pv_yield=float(f.sum()))
    o_opt = S.solve(f, L, p, e, Pmax, A_pv, A_b, dur=c['dur'], rte=c['rte'])
    o_nb = S.solve(f, L, p, e, Pmax, A_pv, A_b, dur=c['dur'], rte=c['rte'], allow_batt=False)
    eps = EPS_FRAC * L.sum() / 365.0
    o_eps = S.solve(f, L, p, e, Pmax, A_pv, A_b, dur=c['dur'], rte=c['rte'], fixP=o_nb['P'], fixE=eps)
    ops_nb = o_nb['obj'] - A_pv * o_nb['P']
    ops_eps = o_eps['obj'] - A_pv * o_eps['P'] - A_b * eps
    mv = (ops_nb - ops_eps) / eps                 # S$/kWh-yr marginal value of first battery kWh
    be = mv / (S.crf(c['r'], c['b_life']) + c['b_fom'])  # break-even installed cost S$/kWh
    out['opt'] = S.metrics(o_opt, base_bill); out['nobatt'] = S.metrics(o_nb, base_bill)
    out['opt']['acc'] = S.acceptance(o_opt); out['nobatt']['acc'] = S.acceptance(o_nb)
    out['eps_acc'] = S.acceptance(o_eps)
    out['batt_marginal_value_per_kWh_yr'] = float(mv); out['batt_breakeven_capex_per_kWh'] = float(be)
    out['batt_value_add'] = float(o_nb['obj'] - o_opt['obj'])
    out['export_cap_bound'] = float(np.maximum(e_raw - p, 0) @ o_opt['x'])   # max value lost by the cap
    out['pv_ac_over_1MW_flag'] = bool(o_opt['P'] / 1.2 >= 1000.0)   # DC/AC 1.2 assumption, licensing note only
    out['pass'] = bool(out['opt']['acc']['pass'] and out['nobatt']['acc']['pass'] and out['eps_acc']['pass'])
    body = json.dumps(out, sort_keys=True, default=float)
    out['case_sha'] = hashlib.sha256(body.encode()).hexdigest()
    if c.get('save_hourly'):
        np.savez_compressed(os.path.join(c['_dir'], 'hourly_' + c['tag'] + '.npz'), f=f*o_opt['P'], L=L, g=o_opt['g'], x=o_opt['x'],
                            c=o_opt['c'], d=o_opt['d'], s=o_opt['s'], p=p, e=e)
    return out

def build_cases(outdir):
    cases = []
    def add(group, **kw):
        c = dict(BASE); c.update(kw); c['group'] = group; c['_dir'] = outdir; cases.append(c)
    for arch, rho, tf, py in itertools.product(S.ARCH, RHO, TARIFFS, [2024, 2025]):
        add('main', arch=arch, rho=rho, tariff=tf, price_year=py)
    sens = [('pvcost_1400', dict(cpv=1400.0)), ('bcost_250', dict(cb=250.0)), ('bcost_700', dict(cb=700.0)),
            ('r_4', dict(r=0.04)), ('r_8', dict(r=0.08)), ('dur_1', dict(dur=1.0)), ('dur_4', dict(dur=4.0)),
            ('shape_seasonal', dict(shape='seasonal')), ('pvshape_emc', dict(pvshape='emc')),
            ('fixed_024', dict(fixed=0.24)), ('fixed_032', dict(fixed=0.32)), ('tou_10', dict(tou_disc=0.10)),
            ('tou_30', dict(tou_disc=0.30)), ('rte_90', dict(rte=0.90))]
    for name, kw in sens:
        for arch, rho, tf in itertools.product(S.ARCH, RHO_SENS, TARIFFS):
            if name.startswith('fixed') and tf in ('T1_REG_SCT', 'T4_WHS'): continue
            if name.startswith('tou') and tf != 'T5_TOU_ECIS': continue
            add('sens_' + name, arch=arch, rho=rho, tariff=tf, **kw)
    for y, arch, rho, tf in itertools.product(range(2005, 2024), S.ARCH, [0.10, 0.60], ['T1_REG_SCT', 'T2_FIX_ECIS', 'T4_WHS']):
        add('sens_pvyear', arch=arch, rho=rho, tariff=tf, pv_year=y)
    for arch, tf in itertools.product(S.ARCH, ['T2_FIX_ECIS', 'T4_WHS', 'T1_REG_SCT']):
        add('hourly', arch=arch, rho=0.60, tariff=tf, save_hourly=True, tag=f'{arch}_{tf}_rho0.60')
    return cases

def run_case_safe(c):
    t = time.time()
    try:
        r = run_case(c)
    except Exception as ex:
        r = dict(case=dict(c), pass_=False, error=repr(ex)); r['pass'] = False
    r['dt_s'] = round(time.time() - t, 1)
    return r

if __name__ == '__main__':
    run_id = time.strftime('%Y%m%d-%H%M%S')
    outdir = os.path.join(HERE, 'results', run_id); os.makedirs(outdir, exist_ok=True)
    only = sys.argv[1] if len(sys.argv) > 1 else None
    cases = build_cases(outdir)
    if only: cases = [c for c in cases if c['group'].startswith(only)]
    code_files = ['simsg.py', 'run_all.py']
    data_files = sorted([os.path.relpath(p, HERE) for p in __import__('glob').glob(os.path.join(HERE, 'data', '**', '*'), recursive=True) if os.path.isfile(p)])
    src_files = sorted([os.path.join('..', 'sources', f) for f in os.listdir(os.path.join(HERE, '..', 'sources')) if f.startswith('doe_miami_')])
    t0 = time.time()
    prog = os.path.join(outdir, 'progress.jsonl')
    res = []
    with Pool(int(os.environ.get('NPROC', '6'))) as pool, open(prog, 'a') as pf:
        for i, r in enumerate(pool.imap_unordered(run_case_safe, cases, chunksize=1)):
            r['case'].pop('_dir', None)
            res.append(r)
            pf.write(json.dumps(r, default=float) + '\n'); pf.flush()
            print(f"[{i+1}/{len(cases)}] {time.time()-t0:.0f}s {r['case']['group']} {r['case']['arch']} rho={r['case']['rho']} {r['case']['tariff']} pass={r.get('pass')} dt={r.get('dt_s')}", flush=True)
    res.sort(key=lambda r: case_id({k: v for k, v in r['case'].items() if k != '_dir'}))
    with open(os.path.join(outdir, 'cases.json'), 'w') as fh:
        json.dump(res, fh, default=float)
    man = dict(run_id=run_id, started_sgt=run_id, wall_s=round(time.time() - t0, 1), n_cases=len(res),
               n_pass=sum(r['pass'] for r in res), python=platform.python_version(), scipy=scipy.__version__,
               numpy=np.__version__, pandas=pd.__version__,
               code_sha={f: S.sha256_file(os.path.join(HERE, f)) for f in code_files},
               data_sha={f: S.sha256_file(os.path.join(HERE, f)) for f in data_files + src_files},
               results_sha=hashlib.sha256(''.join(r['case_sha'] for r in res).encode()).hexdigest(),
               cases_json_sha=S.sha256_file(os.path.join(outdir, 'cases.json')))
    with open(os.path.join(outdir, 'manifest.json'), 'w') as fh:
        json.dump(man, fh, indent=1)
    print(json.dumps({k: man[k] for k in ('run_id', 'wall_s', 'n_cases', 'n_pass', 'results_sha')}))
