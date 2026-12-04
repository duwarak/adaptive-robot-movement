"""Specialized experiments with outputs other than a single condition rollout."""
import argparse
from pathlib import Path
import numpy as np

from .lab import PROTOCOL,ROOT,dump,new_dir
from src.challenge import simulate
from src.dynamics import MuJoCo,nominal
from src.learn import load_policy
from .learning import write_rows

SPECIAL={
    "E00":"Does the MJCF mass matrix agree with the independent planar model?",
    "E15":"Do the analytic and MuJoCo implementations agree under identical inputs?",
    "E16":"How much CPU time does the control calculation consume?",
    "E20":"Are the locked trajectories reproducible?",
    "E21":"How does demonstration coverage affect closed-loop motion?",
    "E22":"How does changing the fit window change gain error?",
    "E23":"Can a healthy loaded motor reproduce a weak motor's observations?"
}


def run(ex,out,seed=101):
    if ex=="E20":
        from src.challenge import run as benchmark
        benchmark(out)
        return
    out=new_dir(out,ex)
    policy=load_policy(ROOT/PROTOCOL["checkpoint"])
    if ex=="E00":
        import mujoco
        env=MuJoCo()
        rows=[]
        for angle in np.linspace(-np.pi,np.pi,65):
            q=np.array([.1,angle])
            env.reset(q,np.zeros(2))
            dense=np.empty((2,2))
            mujoco.mj_fullM(env.model,env.data,dense)
            analytic,_=nominal(q,np.zeros(2))
            rows.append(dict(q2_rad=angle,max_abs_difference=float(abs(analytic-dense).max()),
                min_eigenvalue=float(np.linalg.eigvalsh(dense).min())))
        write_rows(out/"mass.csv",rows)
    elif ex=="E16":
        from src.diagnostics import profile
        dump(out/"timing.json",profile(policy))
    elif ex=="E15":
        from src.experiment import rollout
        archive_policy=load_policy(ROOT/"results/policy.pt")
        traces={engine:rollout(engine,archive_policy,"adaptive","loss50",seed)
                for engine in ("analytic","mujoco")}
        np.savez_compressed(out/"paired.npz",**traces)
        dump(out/"delta.json",dict(seed=seed,max_abs_angle_difference_rad=float(abs(traces["analytic"][:,1:3]-traces["mujoco"][:,1:3]).max())))
    elif ex=="E22":
        a=simulate(policy,"fixed",PROTOCOL["conditions"]["loss50"],seed,PROTOCOL)
        from src.diagnostics import sensitivity
        write_rows(out/"sensitivity.csv",sensitivity(a))
    elif ex=="E21":
        from src.challenge import score
        records=[]
        for label,path in (("perturbed",ROOT/PROTOCOL["checkpoint"]),("nominal_only",ROOT/"results_diagnostics/policy.pt")):
            for case in ("nominal","loss50","unseen"):
                a=simulate(load_policy(path),"fixed",PROTOCOL["conditions"][case],seed,PROTOCOL)
                records.append(dict(training=label,seed=seed,case=case,rmse_rad=score(a,"fixed",PROTOCOL)["rmse_rad"]))
        write_rows(out/"coverage.csv",records)
    elif ex=="E23":
        traces={c:simulate(policy,"estimate_only",PROTOCOL["conditions"][c],seed,PROTOCOL) for c in ("loss50","mimic_loss")}
        np.savez_compressed(out/"paired.npz",**traces)
        delta=abs(traces["loss50"]-traces["mimic_loss"])
        dump(out/"equivalence.json",dict(seed=seed,max_abs_angle_difference_rad=float(delta[:,1:3].max()),
            max_abs_estimate_difference=float(delta[:,7:9].max()),max_motor_torque_difference_Nm=float(delta[:,19:21].max())))
    print(out)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("experiment",choices=SPECIAL)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--seed",type=int,default=101)
    a=p.parse_args()
    run(a.experiment,a.out,a.seed)


if __name__=="__main__":
    main()
