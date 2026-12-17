"""tests_acceptance.py - data and model acceptance checks (run: python3 tests_acceptance.py)."""
import numpy as np, json, os, simsg as S
fails=[]
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ')+name, info); (None if cond else fails.append(name))
# 1 USEP annual means vs EMC NEMS Market Report 2025 (2025: 116.57; 2024: 163.18 S$/MWh)
u25,_=S.usep_hourly(2025); u24,_=S.usep_hourly(2024)
check('usep2025_mean_vs_EMC', abs(u25.mean()*1000-116.57)<0.1, f'{u25.mean()*1000:.2f}')
check('usep2024_mean_vs_EMC_within_0.2pct', abs(u24.mean()*1000-163.18)/163.18<0.002, f'{u24.mean()*1000:.2f} (Feb 29 dropped)')
# 2 PV yield vs PVcalc long-term
d=json.load(open(os.path.join(S.DATA,'pvgis_pvcalc_sg_t10.json')))['outputs']['totals']['fixed']['E_y']
ys=[S.pv_year(y).sum() for y in range(2005,2024)]
check('pv_19yr_mean_within_2pct_of_PVcalc', abs(np.mean(ys)-d)/d<0.02, f'mean {np.mean(ys):.1f} vs PVcalc {d}')
check('pv2018_close_to_mean', abs(S.pv_year(2018).sum()-np.mean(ys))<5, f'{S.pv_year(2018).sum():.1f}')
# 3 PV time alignment: daily energy centroid near local solar noon (~13:00 SGT => centroid ~ 13.0 h on hour-start grid +0.5)
f=S.pv_year(2018).reshape(365,24).mean(0); cen=(f*(np.arange(24)+0.5)).sum()/f.sum()
check('pv_centroid_12.5_13.5_SGT', 12.5<=cen<=13.5, f'{cen:.2f} h')
fe=S.pv_emc_shape(2025,1355.2).reshape(365,24).mean(0); cen2=(fe*(np.arange(24)+0.5)).sum()/fe.sum()
check('emc_solar_centroid_close_to_pvgis', abs(cen2-cen)<0.5, f'{cen2:.2f} h')
# 4 load scaling and day types
for a in S.ARCH:
    L=S.load_profile(a,2025,1e6); check(f'load_sum_{a}', abs(L.sum()-1e6)<1e-3)
Lo=S.load_profile('OFF',2025,1e6).reshape(365,24).sum(1)
check('office_weekend_low', Lo[3]/Lo[0]<0.8 and Lo[4]/Lo[0]<0.6, f'Sat/Wed = {Lo[3]/Lo[0]:.2f}, Sun/Wed = {Lo[4]/Lo[0]:.2f} (4-5 Jan vs 1 Jan 2025)')
# 5 tariff sanity
p,e=S.tariff('T1_REG_SCT',u25,u25*0); check('sct_export', abs(e[0]-0.2249)<1e-9)
p,e=S.tariff('T5_TOU_ECIS',u25,u25*0); check('tou_mean_preserved', abs(p.mean()-S.REG_TARIFF)<1e-12)
# 6 LP checks on one case + failure injection
fP=S.pv_year(2018); L=S.load_profile('OFF',2025,2.592e6); p,e=S.tariff('T4_WHS',*S.usep_hourly(2025))
o=S.solve(fP,L,p,np.minimum(e,p),0.6*L.sum()/fP.sum(),1000*(S.crf(.06,25)+.01),450*(S.crf(.06,15)+.025))
a=S.acceptance(o); check('lp_acceptance', a['pass'], json.dumps(a))
o2=dict(o); o2['g']=o['g'].copy(); o2['g'][100]+=1.0
check('inject_balance_error_detected', not S.acceptance(o2)['pass'])
o3=dict(o); o3['s']=o['s'].copy(); o3['s'][50]=o['E']*1.1+1
check('inject_soc_error_detected', not S.acceptance(o3)['pass'])
o4=dict(o); o4['obj']=o['obj']*1.01
check('inject_objective_error_detected', not S.acceptance(o4)['pass'])
# 7 homogeneity: scaling load and roof by k leaves normalised results unchanged
o5=S.solve(fP,L*3,p,np.minimum(e,p),3*0.6*L.sum()/fP.sum(),1000*(S.crf(.06,25)+.01),450*(S.crf(.06,15)+.025))
check('scale_invariance_E', abs(o5['E']/3-o['E'])<1e-3*max(1,o['E']), f"{o5['E']/3:.3f} vs {o['E']:.3f}")
print('FAILED:',fails if fails else 'none'); raise SystemExit(1 if fails else 0)
