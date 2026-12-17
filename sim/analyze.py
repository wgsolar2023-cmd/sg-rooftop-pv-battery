"""analyze.py - figures, tables and key numbers from a run directory."""
import json, os, sys, glob, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import simsg as S
HERE=os.path.dirname(os.path.abspath(__file__))
rd=sys.argv[1]
src=os.path.join(rd,'cases.json') if os.path.exists(os.path.join(rd,'cases.json')) else os.path.join(rd,'progress.jsonl')
res=json.load(open(src)) if src.endswith('.json') else [json.loads(l) for l in open(src)]
rows=[]
for r in res:
    c=r['case']; o=r.get('opt',{}); nb=r.get('nobatt',{})
    rows.append(dict(group=c['group'],arch=c['arch'],rho=c['rho'],tariff=c['tariff'],py=c['price_year'],pvy=c['pv_year'],
        cpv=c['cpv'],cb=c['cb'],r=c['r'],dur=c['dur'],shape=c['shape'],pvshape=c['pvshape'],fixed=c['fixed'],tou=c['tou_disc'],rte=c['rte'],
        ok=r.get('pass'),roof_util=o.get('roof_util'),E_day=(o.get('E_kWh',0)/(r['annual_load_kWh']/365) if 'annual_load_kWh' in r else None),
        sc_nb=nb.get('self_cons'),exp_nb=(nb.get('export_kWh',0)/nb.get('pv_gen_kWh',1) if nb else None),ss_nb=nb.get('self_suff'),
        roof_util_nb=nb.get('roof_util'),be=r.get('batt_breakeven_capex_per_kWh'),mv=r.get('batt_marginal_value_per_kWh_yr'),
        badd=(r.get('batt_value_add',0)/r['annual_load_kWh']*1000 if 'annual_load_kWh' in r else None),
        save_nb=(nb.get('bill_saving',0)/nb.get('base_bill',1) if nb else None), cycles=o.get('equiv_cycles'),
        capbound=r.get('export_cap_bound'), flag1MW=r.get('pv_ac_over_1MW_flag'), Pmax=r.get('Pmax_kWp'),
        simcd=o.get('acc',{}).get('simult_cd_h'), simgx=o.get('acc',{}).get('simult_gx_h'),
        bal=max(o.get('acc',{}).get('balance_max',9),nb.get('acc',{}).get('balance_max',9)) if o else 9))
df=pd.DataFrame(rows); df.to_csv(os.path.join(rd,'summary.csv'),index=False)
out=os.path.join(HERE,'..','figs'); os.makedirs(out,exist_ok=True)
TN={'T1_REG_SCT':'T1 regulated + SCT','T2_FIX_ECIS':'T2 fixed retail + ECIS(USEP)','T3_FIX_NOEXP':'T3 fixed retail, no export pay','T4_WHS':'T4 wholesale pass-through','T5_TOU_ECIS':'T5 stylised TOU + ECIS'}
AN={'OFF':'Office','HOT':'Hotel','RET':'Retail'}
MK={'T1_REG_SCT':'o-','T2_FIX_ECIS':'s-','T3_FIX_NOEXP':'^-','T4_WHS':'D-','T5_TOU_ECIS':'v--'}
m=df[df.group=='main']
K={}
K['n_cases']=len(df); K['n_pass']=int(df.ok.sum()); K['max_balance_resid']=float(df.bal.max())
K['max_simult_cd_h']=int(df.simcd.max()); K['max_simult_gx_h']=int(df.simgx.max())
# Fig 2 roof utilisation (no battery & opt)
fig,ax=plt.subplots(1,3,figsize=(11,3.4),sharey=True)
for i,a in enumerate(['OFF','HOT','RET']):
    for t in TN:
        d=m[(m.arch==a)&(m.tariff==t)&(m.py==2025)].sort_values('rho')
        ax[i].plot(d.rho,d.roof_util,MK[t],ms=4,label=TN[t])
    ax[i].set_xscale('log'); ax[i].set_title(AN[a]); ax[i].set_xlabel(r'roof potential ratio $\rho$'); ax[i].grid(alpha=.3)
ax[0].set_ylabel('optimal PV / roof limit'); ax[0].legend(fontsize=7,loc='lower left')
plt.tight_layout(); plt.savefig(os.path.join(out,'fig2_roof_util.png'),dpi=300); plt.close()
# Fig 3 self-consumption & export share (no battery)
fig,ax=plt.subplots(1,2,figsize=(9,3.4))
for a in ['OFF','HOT','RET']:
    d=m[(m.arch==a)&(m.tariff=='T1_REG_SCT')&(m.py==2025)].sort_values('rho')
    ax[0].plot(d.rho,d.sc_nb,'o-',ms=4,label=AN[a]); ax[1].plot(d.rho,d.ss_nb,'o-',ms=4,label=AN[a])
for x in ax: x.set_xscale('log'); x.set_xlabel(r'$\rho$'); x.grid(alpha=.3)
ax[0].set_ylabel('self-consumption (PV only)'); ax[1].set_ylabel('self-sufficiency (PV only)'); ax[0].legend(fontsize=8)
plt.tight_layout(); plt.savefig(os.path.join(out,'fig3_selfcons.png'),dpi=300); plt.close()
# Fig 4 break-even battery cost
fig,ax=plt.subplots(2,3,figsize=(11,6.2),sharex=True)
for j,py in enumerate([2025,2024]):
    for i,a in enumerate(['OFF','HOT','RET']):
        for t in TN:
            d=m[(m.arch==a)&(m.tariff==t)&(m.py==py)].sort_values('rho')
            ax[j,i].plot(d.rho,d.be,MK[t],ms=4,label=TN[t])
        ax[j,i].axhline(450,color='k',lw=.8,ls=':'); ax[j,i].set_xscale('log'); ax[j,i].set_yscale('symlog',linthresh=10); ax[j,i].set_ylim(0,1500); ax[j,i].grid(alpha=.3)
        ax[j,i].set_title(f'{AN[a]}, price year {py}',fontsize=9)
        if i==0: ax[j,i].set_ylabel('break-even battery cost (S$/kWh)')
        if j==1: ax[j,i].set_xlabel(r'$\rho$')
ax[0,0].legend(fontsize=6.5,loc='upper left')
plt.tight_layout(); plt.savefig(os.path.join(out,'fig4_breakeven.png'),dpi=300); plt.close()
# Fig 5 optimal battery size at base cost
fig,ax=plt.subplots(1,3,figsize=(11,3.4),sharey=True)
for i,a in enumerate(['OFF','HOT','RET']):
    for t in TN:
        d=m[(m.arch==a)&(m.tariff==t)&(m.py==2025)].sort_values('rho')
        ax[i].plot(d.rho,d.E_day,MK[t],ms=4,label=TN[t])
    ax[i].set_xscale('log'); ax[i].set_title(AN[a]); ax[i].set_xlabel(r'$\rho$'); ax[i].grid(alpha=.3)
ax[0].set_ylabel('optimal battery\n(kWh per kWh of mean daily load)'); ax[0].legend(fontsize=7)
plt.tight_layout(); plt.savefig(os.path.join(out,'fig5_battsize.png'),dpi=300); plt.close()
# Fig 1 inputs
fig,ax=plt.subplots(1,3,figsize=(11,3.3))
f=S.pv_year(2018); ax[0].plot(np.arange(24)+.5,f.reshape(365,24).mean(0),'k-'); ax[0].set_title('PV, PVGIS-ERA5 2018 (kW/kWp)',fontsize=9)
for a in ['OFF','HOT','RET']:
    L=S.load_profile(a,2025,1.0); Lr=L.reshape(365,24)*365
    cal=pd.date_range('2025-01-01',periods=365); wk=cal.dayofweek<5
    ax[1].plot(np.arange(24)+.5,Lr[wk].mean(0)*24,'-',label=AN[a]+' weekday'); ax[1].plot(np.arange(24)+.5,Lr[~wk].mean(0)*24,':',label=AN[a]+' weekend')
ax[1].set_title('Load shape (hourly / daily mean)',fontsize=9); ax[1].legend(fontsize=6)
for py in [2024,2025]:
    u,_=S.usep_hourly(py); ax[2].plot(np.arange(24)+.5,u.reshape(365,24).mean(0)*1000,label=f'USEP {py}')
    ax[2].plot(np.arange(24)+.5,np.median(u.reshape(365,24),0)*1000,'--',label=f'median {py}')
ax[2].set_title('USEP by hour, SGT (S$/MWh)',fontsize=9); ax[2].legend(fontsize=7)
for x in ax: x.set_xlabel('hour of day (SGT)'); x.grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(out,'fig1_inputs.png'),dpi=300); plt.close()
# Fig 6 example week
hf=glob.glob(os.path.join(rd,'hourly_OFF_T4_WHS_rho0.60.npz'))
if hf:
    z=np.load(hf[0]); sl=slice(24*(31+28+31+5),24*(31+28+31+12))  # 6-12 Apr 2025 (Sun-Sat)
    fig,ax=plt.subplots(2,1,figsize=(10,5),sharex=True); h=np.arange(24*7)
    ax[0].plot(h,z['L'][sl],'k-',label='load'); ax[0].plot(h,z['f'][sl],'y-',label='PV'); ax[0].plot(h,z['g'][sl],'b-',lw=.8,label='grid import')
    ax[0].plot(h,z['x'][sl],'g-',lw=.8,label='export'); ax[0].plot(h,z['d'][sl]-z['c'][sl],'r-',lw=.8,label='battery discharge(+)/charge(-)'); ax[0].legend(fontsize=7,ncol=3); ax[0].set_ylabel('kW')
    ax[1].plot(h,z['p'][sl]*100,'b-',label='import price'); ax[1].plot(h,z['e'][sl]*100,'g--',label='export price'); ax[1].set_ylabel('S¢/kWh'); ax[1].set_xlabel('hour from 6 Apr 2025 00:00 SGT'); ax[1].legend(fontsize=7)
    for x in ax: x.grid(alpha=.3)
    plt.tight_layout(); plt.savefig(os.path.join(out,'fig6_week.png'),dpi=300); plt.close()
# Fig 7 PV-year sensitivity
py_=df[df.group=='sens_pvyear']
if len(py_):
    fig,ax=plt.subplots(1,2,figsize=(9,3.4))
    for j,rho in enumerate([0.1,0.6]):
        data=[];lab=[]
        for t in ['T1_REG_SCT','T2_FIX_ECIS','T4_WHS']:
            for a in ['OFF','HOT','RET']:
                d=py_[(py_.rho==rho)&(py_.tariff==t)&(py_.arch==a)].be.dropna(); data.append(d.values); lab.append(f'{a}\n{t[:2]}')
        ax[j].boxplot(data,tick_labels=lab); ax[j].set_title(rf'$\rho$={rho}, PV years 2005-2023',fontsize=9); ax[j].set_ylabel('break-even (S$/kWh)'); ax[j].tick_params(labelsize=6); ax[j].grid(alpha=.3)
    plt.tight_layout(); plt.savefig(os.path.join(out,'fig7_pvyear.png'),dpi=300); plt.close()
# key numbers
def g(a,t,rho,py=2025,col='be',grp='main'):
    d=df[(df.group==grp)&(df.arch==a)&(df.tariff==t)&(df.rho==rho)&(df.py==py)]
    return None if d.empty else float(d[col].iloc[0])
K['be_table']={f'{a}|{t}|{py}|{rho}':g(a,t,rho,py) for a in AN for t in TN for py in [2024,2025] for rho in sorted(m.rho.unique())}
K['roofutil_table']={f'{a}|{t}|{py}|{rho}':g(a,t,rho,py,'roof_util') for a in AN for t in TN for py in [2024,2025] for rho in sorted(m.rho.unique())}
K['E_day_table']={f'{a}|{t}|{py}|{rho}':g(a,t,rho,py,'E_day') for a in AN for t in TN for py in [2024,2025] for rho in sorted(m.rho.unique())}
K['sc_nb']={f'{a}|{rho}':g(a,'T1_REG_SCT',rho,2025,'sc_nb') for a in AN for rho in sorted(m.rho.unique())}
K['ss_nb']={f'{a}|{rho}':g(a,'T1_REG_SCT',rho,2025,'ss_nb') for a in AN for rho in sorted(m.rho.unique())}
K['cycles']={f'{a}|{t}|{rho}':g(a,t,rho,2025,'cycles') for a in AN for t in TN for rho in sorted(m.rho.unique())}
K['capbound_max']=float(df.capbound.max())
# rho threshold where PV-only export share first exceeds 5%
K['rho_export5']={a:float(m[(m.arch==a)&(m.tariff=='T1_REG_SCT')&(m.py==2025)&(m.exp_nb>0.05)].rho.min()) for a in AN}
# sensitivity summary: break-even range per group
sg=df[df.group.str.startswith('sens_')&(df.group!='sens_pvyear')]
base=m[m.py==2025].set_index(['arch','rho','tariff']).be
srow=[]
for gname,d in sg.groupby('group'):
    d=d.set_index(['arch','rho','tariff'])
    rel=(d.be-base.reindex(d.index))
    srow.append(dict(group=gname,n=len(d),pass_=int(d.ok.sum()),be_delta_min=float(rel.min()),be_delta_med=float(rel.median()),be_delta_max=float(rel.max()),
                     roofutil_min=float(d.roof_util.min())))
pd.DataFrame(srow).to_csv(os.path.join(rd,'sensitivity_summary.csv'),index=False)
K['sens']=srow
if len(py_):
    K['pvyear']={f'{a}|{t}|{rho}':[float(py_[(py_.rho==rho)&(py_.tariff==t)&(py_.arch==a)].be.min()),float(py_[(py_.rho==rho)&(py_.tariff==t)&(py_.arch==a)].be.max())] for a in AN for t in ['T1_REG_SCT','T2_FIX_ECIS','T4_WHS'] for rho in [0.1,0.6]}
json.dump(K,open(os.path.join(rd,'key_numbers.json'),'w'),indent=1)
print('cases',K['n_cases'],'pass',K['n_pass'],'maxbal',K['max_balance_resid'],'simcd',K['max_simult_cd_h'],'simgx',K['max_simult_gx_h'],'capbound',K['capbound_max'])
