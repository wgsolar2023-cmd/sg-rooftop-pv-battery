"""spike_diag.py - how much of battery value comes from USEP price spikes (diagnostic, not a forecast)."""
import json, numpy as np, simsg as S, itertools, os, sys
out=[]
for py, arch, rho, tf, q in itertools.product([2024,2025],['OFF','HOT','RET'],[0.05,0.6],['T4_WHS','T2_FIX_ECIS'],[None,99.0,95.0]):
    u,eh=S.usep_hourly(py); cap=None
    if q is not None:
        cap=float(np.percentile(u,q)); u=np.minimum(u,cap)
    f=S.pv_year(2018); L=S.load_profile(arch,py,1e6); p,e=S.tariff(tf,u,eh); e=np.minimum(e,p)
    Pmax=rho*L.sum()/f.sum(); A_pv=1000*(S.crf(.06,25)+.01); kb=S.crf(.06,15)+.025; A_b=450*kb
    nb=S.solve(f,L,p,e,Pmax,A_pv,A_b,allow_batt=False); eps=0.0025*L.sum()/365
    oe=S.solve(f,L,p,e,Pmax,A_pv,A_b,fixP=nb['P'],fixE=eps)
    mv=((nb['obj']-A_pv*nb['P'])-(oe['obj']-A_pv*oe['P']-A_b*eps))/eps
    out.append(dict(py=py,arch=arch,rho=rho,tariff=tf,clip_pct=q,clip_value_SGD_per_MWh=None if cap is None else cap*1000,breakeven=mv/kb,
                    acc=S.acceptance(nb)['pass'] and S.acceptance(oe)['pass']))
    print(out[-1],flush=True)
json.dump(out,open(sys.argv[1],'w'),indent=1)
