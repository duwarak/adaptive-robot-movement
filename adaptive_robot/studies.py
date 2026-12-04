"""Separate motor authority, external load, target speed and control saturation."""
import argparse
import subprocess
from pathlib import Path

import mujoco
import numpy as np

from src.challenge import score,simulate,target
from src.controllers import pd,teacher
from src.dynamics import DT,LIMIT,MuJoCo
from src.learn import load_policy
from .lab import PROTOCOL,ROOT,dump,new_dir,sha
from .learning import CONFIG,SPEC,write_rows


def pid(gains):
    kp,kd,ki=gains
    integral=np.zeros(2)
    ratio=np.array([1.,.5])
    def control(q,v,r):
        error=r[0]-q
        base=ratio*(kp*error+kd*(r[1]-v))
        proposed=integral+DT*error
        command=base+ratio*ki*proposed
        allowed=(abs(command)<=LIMIT)|(np.sign(command)*error<0)
        integral[allowed]=proposed[allowed]
        return np.clip(base+ratio*ki*integral,-LIMIT,LIMIT)
    return control


def robust(q,v,r):
    # Smooth bounded feedback on a velocity/position sliding surface.
    surface=(r[1]-v)+3*(r[0]-q)
    return np.clip(teacher(q,v,r)+np.array([.45,.20])*np.tanh(surface/.15),-LIMIT,LIMIT)


def estimate_torque(command,observed,sigma):
    energy=command@command
    if energy<PROTOCOL["gate_min_energy"]:
        return None
    gain=(command@observed)/energy
    return gain,sigma/np.sqrt(energy)


def motor_study(policy,out):
    records=[]
    sensors={}
    for seed in SPEC["test_seeds"]:
        for name in ("loss50","mimic_loss","viscous","inertia"):
            rng=np.random.default_rng(seed+20000)
            sensor=[]
            def sample(env,row,mode):
                sensor.append(env.data.actuator_force[0]+rng.normal(0,SPEC["sensor_noise_Nm"]))
            a=simulate(policy,"estimate_only",PROTOCOL["conditions"][name],seed,PROTOCOL,observer=sample)
            sensor=np.array(sensor)
            sensors[f"{name}_{seed}"]=np.column_stack((a[:,0],a[:,9],sensor,a[:,7],a[:,5],a[:,1:3]))
            n=SPEC["sensor_window_steps"]
            for start in range(round(PROTOCOL["event_s"]/DT),len(a)-n+1,n):
                part=slice(start,start+n)
                fit=estimate_torque(a[part,9],sensor[part],SPEC["sensor_noise_Nm"])
                if fit is None:
                    continue
                g,se=fit
                truth=a[start,5]
                records.append(dict(condition=name,seed=seed,t_start_s=a[start,0],truth=truth,
                    motion_fit=a[start+n-1,7],sensor_fit=g,standard_error=se,
                    lower95=g-1.96*se,upper95=g+1.96*se,covers=int(abs(g-truth)<=1.96*se),
                    sensor_weak=int(g+1.96*se<.8)))
    write_rows(out/"sensor_windows.csv",records)
    np.savez_compressed(out/"sensor_observations.npz",**sensors)


def comparisons(policy,out):
    candidates=[]
    for gains in SPEC["pid_gains"]:
        errors=[]
        for seed in SPEC["pid_tuning_seeds"]:
            for case in ("nominal","viscous"):
                a=simulate(pid(gains),"fixed",PROTOCOL["conditions"][case],seed,PROTOCOL)
                errors.append(score(a,"fixed",PROTOCOL)["rmse_rad"])
        candidates.append(dict(kp=gains[0],kd=gains[1],ki=gains[2],mean_tuning_rmse=float(np.mean(errors))))
    write_rows(out/"tuning.csv",candidates)
    best=SPEC["pid_gains"][int(np.argmin([r["mean_tuning_rmse"] for r in candidates]))]
    scores=[]
    traces={}
    for seed in SPEC["test_seeds"]:
        for gain in SPEC["gain_levels"]:
            for speed in SPEC["speed_levels"]:
                for mode in ("fixed","adaptive","oracle","pd","pid","robust"):
                    control=pid(best) if mode=="pid" else robust if mode=="robust" else policy
                    driver="fixed" if mode in ("pid","robust") else mode
                    a=simulate(control,driver,dict(gain=gain,speed=speed),seed,PROTOCOL)
                    scores.append(dict(seed=seed,gain=gain,speed=speed,controller=mode,**score(a,driver,PROTOCOL)))
                    traces[f"{seed}_{gain}_{speed}_{mode}"]=a.astype(np.float32)
    write_rows(out/"factorial.csv",scores)
    np.savez_compressed(out/"factorial.npz",**traces)


def actuator_trials(out):
    metrics=[]
    traces={}
    for seed in SPEC["test_seeds"]:
        for speed in SPEC["speed_levels"]:
            for plant in ("native_gain","force_ceiling","lag_speed_envelope"):
                env=MuJoCo()
                env.model.actuator_forcelimited[0]=1
                env.model.actuator_forcerange[0]=[-LIMIT,LIMIT]
                rng=np.random.default_rng(seed)
                scale,phase=1+rng.uniform(-.08,.08),rng.uniform(-.2,.2)
                q,v,_=target(0,scale,phase,speed)
                env.reset(q,v)
                state=0.
                rows=[]
                for j in range(PROTOCOL["steps"]):
                    t=j*DT
                    ref=target(t,scale,phase,speed)
                    command=pd(q,v,ref)
                    u=command.copy()
                    active=t>=PROTOCOL["event_s"]
                    cap=LIMIT
                    if active and plant=="native_gain":
                        env.model.actuator_gainprm[0,0]=.5
                    elif active and plant=="force_ceiling":
                        cap=.5*LIMIT
                    elif active and plant=="lag_speed_envelope":
                        cap=.5*LIMIT*max(0.,1-abs(v[0])/8)
                        state+=(1-np.exp(-DT/.04))*(command[0]-state)
                        u[0]=state
                    else:
                        state=command[0]
                    env.model.actuator_forcerange[0]=[-cap,cap]
                    q0=q.copy()
                    q,v=env.step(u,np.zeros(2))
                    rows.append([t,*q0,*ref[0],command[0],env.data.actuator_force[0],cap])
                a=np.asarray(rows)
                post=a[a[:,0]>=PROTOCOL["event_s"]]
                traces[f"{seed}_{speed}_{plant}"]=a.astype(np.float32)
                metrics.append(dict(seed=seed,speed=speed,plant=plant,joint_rmse_rad=np.sqrt(np.mean((post[:,1:3]-post[:,3:5])**2)),mean_abs_motor_torque_Nm=abs(post[:,6]).mean(),peak_requested_Nm=abs(post[:,5]).max()))
    write_rows(out/"actuators.csv",metrics)
    np.savez_compressed(out/"actuator_observations.npz",**traces)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    out=new_dir(args.out,"mechanics")
    policy=load_policy(ROOT/PROTOCOL["checkpoint"])
    motor_study(policy,out)
    comparisons(policy,out)
    actuator_trials(out)
    dump(out/"study.json",dict(code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        config_sha256=sha(CONFIG),mujoco=mujoco.__version__,checkpoint_sha256=PROTOCOL["checkpoint_sha256"],
        sensor_columns=["time_s","issued_Nm","measured_motor_Nm","motion_estimate","true_gain","q1_rad","q2_rad"],
        actuator_columns=["time_s","q1_rad","q2_rad","ref1_rad","ref2_rad","issued1_Nm","motor1_Nm","force_limit1_Nm"],
        hashes={p.name:sha(p) for p in out.iterdir()}))


if __name__=="__main__":
    main()
