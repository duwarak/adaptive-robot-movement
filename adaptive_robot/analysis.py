"""Recompute the development-branch research figures and score tables from saved trials."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .lab import ROOT,dump,new_dir,sha
from .learning import write_rows


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def groups(rows,keys,field):
    out=defaultdict(list)
    for row in rows:
        out[tuple(row[k] for k in keys)].append(float(row[field]))
    return {k:float(np.mean(v)) for k,v in out.items()}


def report(out):
    root=ROOT/"evidence"
    folder=root/"mechanics"
    inputs=[*sorted((root/"learning").glob("*/evaluation.csv")),folder/"sensor_windows.csv",folder/"factorial.csv",folder/"actuators.csv"]
    records=[r for path in inputs[:6] for r in read(path)]
    learning=groups(records,("method","condition"),"rmse_rad")
    seed_means=groups(records,("method","condition","training_seed"),"rmse_rad")
    cases=["nominal","loss50","viscous","unseen"]
    methods=["behavioral-cloning","dagger"]
    summary=[]
    for case in cases:
        for method in methods:
            vals=[seed_means[method,case,str(i)] for i in (11,23,37)]
            summary.append(dict(condition=case,method=method,mean_rmse_rad=np.mean(vals),training_seed_sd_rad=np.std(vals,ddof=1),training_seeds=3,paired_trajectories_per_seed=3))
    write_rows(out/"learning.csv",summary)
    fig,axs=plt.subplots(2,2,figsize=(12,8),layout="constrained")
    for method,marker in zip(methods,("o","s")):
        vals=[next(row for row in summary if row["condition"]==c and row["method"]==method) for c in cases]
        axs[0,0].errorbar(cases,[r["mean_rmse_rad"] for r in vals],yerr=[r["training_seed_sd_rad"] for r in vals],marker=marker,label=method,capsize=3)
    axs[0,0].set(title="E24   Held-out movement",ylabel="RMSE (rad), mean ± training-seed SD")
    sensor_rows=read(inputs[-3])
    sensor=[]
    for c in ("loss50","mimic_loss","viscous","inertia"):
        vals=[r for r in sensor_rows if r["condition"]==c]
        sensor.append(dict(condition=c,eligible_windows=len(vals),total_windows=36,coverage95=np.mean([int(r["covers"]) for r in vals]),
            sensor_gain_mean=np.mean([float(r["sensor_fit"]) for r in vals]),motion_gain_mean=np.mean([float(r["motion_fit"]) for r in vals]),
            torque_alarms=sum(int(r["sensor_weak"]) for r in vals),motion_alarms=sum(float(r["motion_fit"])<.8 for r in vals)))
    write_rows(out/"sensors.csv",sensor)
    for k in ["sensor_gain_mean","motion_gain_mean"]:
        axs[0,1].plot([r["condition"] for r in sensor],[r[k] for r in sensor],marker="o",label=k.replace("_gain_mean",""))
    axs[0,1].set(title="E25   Excited 300 ms windows",ylabel="Mean shoulder gain estimate")
    factorial=groups(read(inputs[-2]),("gain","speed","controller"),"rmse_rad")
    write_rows(out/"factorial_means.csv",[dict(gain=g,speed=s,controller=m,rmse_rad=v) for (g,s,m),v in factorial.items()])
    for mode in ("fixed","adaptive","pd","pid","robust"):
        axs[1,0].plot([1,.5,.1],[factorial[str(g),"1.7",mode] for g in (1,.5,.1)],marker=".",label=mode)
    axs[1,0].set(title="E26   Tracking at 1.7× speed",xlabel="Available shoulder gain",ylabel="RMSE (rad)",yscale="log")
    act=groups(read(inputs[-1]),("plant","speed"),"joint_rmse_rad")
    write_rows(out/"actuator_means.csv",[dict(plant=p,speed=s,rmse_rad=v) for (p,s),v in act.items()])
    for p in ("native_gain","force_ceiling","lag_speed_envelope"):
        axs[1,1].plot([1,1.7],[act[p,s] for s in ("1","1.7")],marker="o",label=p.replace("_"," "))
    axs[1,1].set(title="E27   Same PD law, different motor physics",xlabel="Reference speed multiplier",ylabel="RMSE (rad)")
    for ax in axs.flat:
        ax.legend(fontsize=8)
        ax.grid(alpha=.2)
    fig.savefig(out/"findings.png",dpi=170)
    fig.savefig(out/"findings.pdf")
    plt.close(fig)
    dump(out/"sources.json",{p.relative_to(ROOT).as_posix():sha(p) for p in inputs})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    report(new_dir(p.parse_args().out,"analysis"))
