"""Build the reviewer figures and a self-contained, seed-level comparison table."""
import argparse
import csv
import html
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .challenge import ROOT, first_sustained

COLORS = dict(fixed="#374151", adaptive="#007e73", gated="#a54d0b", oracle="#2468ad",
              teacher="#9460a8", pd="#a73751", estimate_only="#6a7483")
ORDER = ["fixed","adaptive","gated","oracle","pd","teacher","estimate_only"]


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(path, rows):
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def aggregate(scores):
    groups=defaultdict(list)
    for row in scores:
        groups[row["condition"],row["controller"]].append(row)
    means=[]
    for (case,mode), group in groups.items():
        entry=dict(condition=case,controller=mode,seeds=len(group))
        for metric in group[0]:
            if metric in ("condition","controller","seed"):
                continue
            vals=[float(r[metric]) for r in group if r[metric] not in ("",None)]
            entry[metric+"_mean"]=np.mean(vals) if vals else None
            entry[metric+"_sd"]=np.std(vals,ddof=1) if len(vals)>1 else None
        means.append(entry)
    return means


def add_recovery(scores,run):
    """Descriptive thresholds set after the locked run; classify uneventful trials separately."""
    for case in {r["condition"] for r in scores}:
        with np.load(run/"trials"/(case+".npz")) as recorded:
            for row in (r for r in scores if r["condition"]==case):
                a=recorded[row["controller"]+"_"+row["seed"]].astype(float)
                rms=np.sqrt(np.mean((a[:,1:3]-a[:,3:5])**2,axis=1))
                post=rms[a[:,0]>=2.4]
                outside=np.flatnonzero(post>.08)
                recovery=None
                if outside.size:
                    start=outside[0]
                    idx=first_sustained(post[start:]<=.08,40)
                    if idx is not None:
                        recovery=(start+idx)*.005
                row.update(pre_rmse_rad=float(np.sqrt(np.mean(rms[a[:,0]<2.4]**2))),
                           excursion=int(bool(outside.size)),return_after_event_s=recovery,
                           final_half_second_pass=int(np.sqrt(np.mean(rms[-100:]**2))<=.08))


def dashboard(out, scores):
    metrics=[k for k in scores[0] if k not in ("condition","seed","controller")]
    payload=json.dumps(scores,default=float).replace("</","<\\/")
    names=list(dict.fromkeys(r["condition"] for r in scores))
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MuJoCo trial explorer</title><style>body{font:16px system-ui;color:#13253b;max-width:76rem;margin:auto;padding:3vw}h1{font-size:2.4rem}select{font:inherit;padding:.4rem;margin:.2rem 1rem 1rem 0}table{border-collapse:collapse;width:100%}th,td{text-align:right;padding:.5rem;border-bottom:1px solid #ccd6dd}th:first-child,td:first-child{text-align:left}caption{text-align:left;font-weight:bold;margin:1rem 0}small{color:#465769}</style>
<h1>MuJoCo trial explorer</h1><p>Fourteen physical conditions, seven controllers, three paired evaluation seeds. Choose a metric to see each seed and the sample mean.</p>
<label>Condition <select id="c">CASES</select></label><label>Metric <select id="m">METRICS</select></label><table><caption id="cap"></caption><thead><tr><th>Controller</th><th>Seed 101</th><th>Seed 102</th><th>Seed 103</th><th>Mean</th></tr></thead><tbody id="rows"></tbody></table><p><small>Blank measurements are shown as a dash. All controllers share a single training seed. The final-half-second and return thresholds are exploratory.</small></p>
<script>const trials=PAYLOAD;const c=document.querySelector('#c'),m=document.querySelector('#m');
function draw(){const groups={};for(const r of trials.filter(r=>r.condition===c.value)){(groups[r.controller]??=[]).push(r)}
document.querySelector('#cap').textContent=c.value+' / '+m.value;const body=document.querySelector('#rows');body.replaceChildren();
for(const [key,rs] of Object.entries(groups)){const tr=body.insertRow();tr.insertCell().textContent=key;const vals=rs.sort((a,b)=>a.seed-b.seed).map(r=>r[m.value]).map(v=>v===null||v===''?null:Number(v));const valid=vals.filter(v=>v!==null);vals.push(valid.length?valid.reduce((a,b)=>a+b,0)/valid.length:null);for(const v of vals)tr.insertCell().textContent=v===null?'—':v.toPrecision(4)}}
c.onchange=m.onchange=draw;draw();</script></html>"""
    def options(values):
        return "".join("<option>"+html.escape(v)+"</option>" for v in values)
    (out/"trials.html").write_text(page.replace("CASES",options(names)).replace("METRICS",options(metrics)).replace("PAYLOAD",payload),encoding="utf-8")


def figures(run,out):
    out.mkdir(parents=True,exist_ok=True)
    scores=read(run/"scores.csv")
    add_recovery(scores,run)
    means=aggregate(scores)
    save(out/"summary.csv",means)
    save(out/"scores_with_recovery.csv",scores)
    dashboard(out,scores)
    lookup={(r["condition"],r["controller"]):r for r in means}
    def values(cases,mode,metric):
        return [lookup[c,mode][metric+"_mean"] for c in cases]
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.grid":True,"grid.alpha":.18,"figure.facecolor":"white"})
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout="constrained")
    cases=["nominal","loss30","loss50","loss70"]
    for mode in ORDER[:6]:
        axes[0,0].plot([0,30,50,70],values(cases,mode,"rmse_rad"),".-",label=mode,color=COLORS[mode])
    axes[0,0].set(title="E04  •  Fault severity",xlabel="Shoulder torque loss (%)",ylabel="Joint RMSE (rad)")
    axes[0,0].legend(ncol=2,fontsize=8)
    cases=["pulse","viscous","inertia","mimic_loss"]
    axes[0,1].bar(cases,values(cases,"adaptive","healthy_alarm_fraction"),color=COLORS["adaptive"])
    axes[0,1].set(title="E06–10  •  False shoulder alarms",ylabel="Fraction of healthy samples",ylim=(0,1.05))
    cases=["nominal","loss50","unseen","severe"]
    for mode in ["fixed","adaptive","oracle","pd"]:
        axes[1,0].plot(cases,values(cases,mode,"saturation_fraction"),".-",color=COLORS[mode],label=mode)
        axes[1,1].plot(cases,values(cases,mode,"rmse_rad"),".-",color=COLORS[mode],label=mode)
    axes[1,0].set(title="E18  •  Physical authority",ylabel="Fraction at command limit")
    axes[1,1].set(title="E17–18  •  Tracking beyond training speed",ylabel="Joint RMSE (rad, log scale)",yscale="log")
    axes[1,0].legend(fontsize=8)
    fig.suptitle("Locked MuJoCo evaluation   /   three paired trajectories",fontsize=15)
    fig.savefig(out/"conditions.png",dpi=135)
    plt.close(fig)

    with np.load(run/"trials/loss50.npz") as file:
        a,f=file["adaptive_101"],file["fixed_101"]
    fig,axes=plt.subplots(3,2,figsize=(12,9),layout="constrained")
    t=a[:,0]
    axes[0,0].plot(t,a[:,3],"k--",label="target")
    for trace,mode in ((a,"adaptive"),(f,"fixed")):
        axes[0,0].plot(t,trace[:,1],color=COLORS[mode],label=mode)
        axes[0,1].plot(t,np.sqrt(np.mean((trace[:,1:3]-trace[:,3:5])**2,axis=1)),color=COLORS[mode])
    axes[0,0].set(title="Shoulder trajectory",ylabel="Angle (rad)")
    axes[0,0].legend(fontsize=8,ncol=3)
    axes[0,1].set(title="Tracking after the fault",ylabel="Instantaneous joint RMS (rad)")
    axes[1,0].plot(t,a[:,5],"k--",label="injected")
    axes[1,0].plot(t,a[:,7],color=COLORS["adaptive"],label="estimated")
    axes[1,0].set(title="Estimated actuator effectiveness",ylabel="Torque fraction")
    axes[1,0].legend(fontsize=8)
    axes[1,1].plot(t,a[:,9],label="issued")
    axes[1,1].plot(t,a[:,19],label="applied")
    axes[1,1].axhline(6.5,ls=":",color="gray");axes[1,1].axhline(-6.5,ls=":",color="gray")
    axes[1,1].set(title="Shoulder torque and command limit",ylabel="Torque (N m)")
    axes[1,1].legend(fontsize=8)
    zoom=(t>=2.36)&(t<=2.51)
    axes[2,0].plot(t[zoom],((a[:,15]-a[:,11])/.005)[zoom],label="nominal prediction")
    axes[2,0].plot(t[zoom],((a[:,17]-a[:,11])/.005)[zoom],label="observed",ls="--")
    axes[2,0].set(title="One-step prediction at fault onset",ylabel="Shoulder acceleration (rad/s²)")
    axes[2,0].legend(fontsize=8)
    for case in ["pulse","viscous","mimic_loss"]:
        with np.load(run/"trials"/(case+".npz")) as file:
            axes[2,1].plot(t,file["adaptive_101"][:,7],label=case)
    axes[2,1].axhline(1,ls=":",color="gray")
    axes[2,1].set(title="Healthy actuators under competing causes",ylabel="Estimated shoulder gain")
    axes[2,1].legend(fontsize=8,ncol=3)
    for ax in axes.flat:
        ax.axvline(2.4,color="gray",lw=1,ls=":")
        ax.set_xlabel("Time (s)")
    fig.suptitle("E03 / E06 / E07   •   Replayed MuJoCo signals, seed 101",fontsize=15)
    fig.savefig(out/"diagnosis.png",dpi=135)
    plt.close(fig)
    learning_figure(out)


def learning_figure(out):
    """Compare retained training curves, development rollouts and matched engines."""
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    for folder, label, color in [("results_mujoco", "Perturbed labels", "#007e73"),
                                 ("results_diagnostics", "Nominal only", "#a54d0b")]:
        curve = np.loadtxt(ROOT/folder/"training_curve.csv", delimiter=",", skiprows=1)
        for j, linestyle in [(1,"--"), (2,"-")]:
            split = "train" if j == 1 else "validation"
            axes[0,0].plot(curve[:,0],curve[:,j],linestyle,color=color,label=f"{label}, {split}")
    axes[0,0].set(title="E21  •  Same teacher and training budget",xlabel="Epoch",ylabel="Torque MSE (N² m²)",yscale="log")
    axes[0,0].legend(fontsize=8)
    coverage=read(ROOT/"results_diagnostics/coverage.csv")
    cases=["nominal","loss50","unseen"]
    for i, training in enumerate(("nominal_only","perturbed")):
        mean=[np.mean([float(r["rmse_rad"]) for r in coverage if r["condition"]==c and r["training"]==training]) for c in cases]
        axes[0,1].bar(np.arange(3)+(i-.5)*.32,mean,.32,label=training)
    axes[0,1].set(xticks=np.arange(3),xticklabels=cases,yscale="log",ylabel="Joint RMSE (rad)",title="E21  •  Fixed controller, seeds 201–203")
    axes[0,1].legend(fontsize=8)
    for path,label,marker in [("results/summary_single_seed.csv","Analytic","o"),("results_mujoco_transfer/summary.csv","MuJoCo transfer","x")]:
        data=read(ROOT/path)
        points=[float(next(r["post_event_rmse_rad"] for r in data if r["scenario"]=="loss50" and r["seed"]=="1" and r["controller"]==mode)) for mode in ORDER if mode!="gated"]
        axes[1,0].plot([m for m in ORDER if m!="gated"],points,marker,markersize=8,fillstyle="none",label=label)
    axes[1,0].set(title="E15  •  Same analytic checkpoint, seed 1",ylabel="Joint RMSE (rad)")
    axes[1,0].legend(fontsize=8)
    perf=json.loads((ROOT/"results_diagnostics/profile.json").read_text())["timing"]
    for i,measure in enumerate(("mean_us","p95_us","max_us")):
        axes[1,1].bar(np.arange(3)+(i-1)*.24,[result[measure] for result in perf.values()],.24,label=measure.split("_")[0])
    axes[1,1].set(xticks=np.arange(3),xticklabels=["Policy","Estimator","Combined"],yscale="log",ylabel="Desktop CPU time (µs)",title="E16  •  1,000 timed calls, simulation excluded")
    axes[1,1].legend(fontsize=8)
    fig.suptitle("Training evidence and computation",fontsize=15)
    fig.savefig(out/"learning.png",dpi=135)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,default=ROOT/"results_locked")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    figures(args.run,args.out)
