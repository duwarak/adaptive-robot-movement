"""Matched condition evaluation. True gain is withheld except for oracle and scoring."""
import argparse,csv
from pathlib import Path
import numpy as np
from .dynamics import DT,LIMIT,make_backend
from .trajectory import reference
from .controllers import teacher,pd
from .learn import train,load_policy
from .estimator import Estimator,compensate

def rollout(backend,policy,mode,scenario,seed=1):
    env=make_backend(backend); est=Estimator(); rng=np.random.default_rng(seed)
    scale=1.+rng.uniform(-.08,.08); phase=rng.uniform(-.2,.2)
    q,v,_=reference(0,scale,phase); env.reset(q,v); rows=[]
    obsq=q.copy(); obsv=v.copy(); noise=.001 if scenario=='noise50' else 0.
    for j in range(1200):
        t=j*DT; r=reference(t,scale,phase); a=np.ones(2); d=np.zeros(2)
        if t>=2.4:
            if scenario in ('loss50','loss30','loss70','noise50'): a[0]={'loss50':.5,'loss30':.7,'loss70':.3,'noise50':.5}[scenario]
            if scenario=='push' and t<2.8: d[0]=-.6
            if scenario=='damping': d=-.45*v
        base=(teacher(obsq,obsv,r) if mode=='teacher' else pd(obsq,obsv,r) if mode=='pd' else policy(obsq,obsv,r))
        base=np.clip(base,-LIMIT,LIMIT)
        u=compensate(base,est.gain if mode=='adaptive' else a if mode=='oracle' else np.ones(2))
        # Only harness applies the hidden effectiveness. Command is pre-fault, post-clipping.
        qn,vn=env.step(a*u,d)
        no_q=qn+rng.normal(0,noise,2); no_v=vn+rng.normal(0,noise,2)
        if mode in ('adaptive','estimate_only'): est.update(obsq,obsv,no_v,u)
        rows.append([t,*q,*r[0],*a,*est.gain,*u])
        q,v=qn,vn; obsq,obsv=no_q,no_v
    return np.array(rows)

def evaluate(backend,out):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    out=Path(out); policy=load_policy(out/'policy.pt'); trials=out/'trials'; trials.mkdir(exist_ok=True)
    modes=['teacher','pd','fixed','estimate_only','adaptive','oracle']; scenarios=['nominal','loss30','loss50','loss70','push','damping','noise50']; summary=[]; traces={}
    for scenario in scenarios:
        for mode in modes:
            for seed in range(1,6):
                arr=rollout(backend,policy,mode,scenario,seed); post=arr[:,0]>=2.4
                error=arr[:,1:3]-arr[:,3:5]; rmse=np.sqrt(np.mean(error[post]**2)); sat=np.mean(np.any(np.abs(arr[post,9:11])>=LIMIT-1e-6,axis=1))
                mae=np.mean(np.abs(arr[post,7:9]-arr[post,5:7])) if mode in ('adaptive','estimate_only') else float('nan')
                summary.append([backend,scenario,mode,seed,rmse,sat,mae]);
                if seed==1:
                    np.savetxt(trials/f'{scenario}_{mode}.csv',arr,delimiter=',',header='time,q1,q2,target1,target2,true_a1,true_a2,estimate1,estimate2,u1,u2',comments='')
                    if scenario=='loss50': traces[mode]=arr
    with (out/'summary.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['backend','scenario','controller','seed','post_event_rmse_rad','saturated_fraction','gain_mae']);w.writerows(summary)
    with (out/'aggregates.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['backend','scenario','controller','mean_rmse_rad','sample_sd_rad']);
        for s in scenarios:
            for m in modes:
                vals=[r[4] for r in summary if r[1]==s and r[2]==m];w.writerow([backend,s,m,np.mean(vals),np.std(vals,ddof=1)])
    fig,ax=plt.subplots(figsize=(9,4)); arr=traces['fixed'];ax.plot(arr[:,0],arr[:,3],'k--',label='target')
    for m in ('fixed','adaptive','oracle','pd'): ax.plot(traces[m][:,0],traces[m][:,1],label=m)
    ax.axvline(2.4,color='grey',ls=':');ax.set(xlabel='Time (s)',ylabel='Joint 1 angle (rad)',title=f'{backend}: 50% actuator loss');ax.legend();fig.tight_layout();fig.savefig(out/'tracking.png');plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4)); arr=traces['adaptive'];ax.plot(arr[:,0],arr[:,5],label='true gain');ax.plot(arr[:,0],arr[:,7],label='estimated gain');ax.set(xlabel='Time (s)',ylabel='Effectiveness',title=f'{backend}: hidden actuator estimation');ax.legend();fig.tight_layout();fig.savefig(out/'gain.png');plt.close(fig)
    print('Evaluation written to',out)

def main():
    p=argparse.ArgumentParser();p.add_argument('task',choices=['train','evaluate','all']);p.add_argument('--backend',choices=['analytic','mujoco'],default='mujoco');p.add_argument('--out');a=p.parse_args();out=a.out or ('results' if a.backend=='analytic' else 'results_mujoco')
    if a.task in ('train','all'): train(a.backend,out)
    if a.task in ('evaluate','all'): evaluate(a.backend,out)
if __name__=='__main__': main()
