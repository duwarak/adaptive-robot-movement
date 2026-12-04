"""Matched student-state aggregation and teacher-state behavioral cloning."""
import csv
import json
import subprocess

import numpy as np
import torch

from src.challenge import score,simulate
from src.controllers import teacher
from src.dynamics import DT,MuJoCo
from src.learn import dataset,features,load_policy,network
from src.trajectory import reference
from .lab import ROOT,PROTOCOL,dump,sha

CONFIG=ROOT/"configs/extension-v1.json"
SPEC=json.loads(CONFIG.read_text())


def write_rows(path,rows):
    with path.open("w",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def visits(net,seed,n,student):
    rng=np.random.default_rng(seed)
    x,y=[],[]
    for _ in range(n):
        scale,phase=rng.uniform(.7,1.2),rng.uniform(-.5,.5)
        env=MuJoCo()
        q,v,_=reference(0,scale,phase)
        env.reset(q,v)
        for step in range(600):
            ref=reference(step*DT,scale,phase)
            state=features(q,v,ref)
            expert=teacher(q,v,ref)
            if step%3==0:
                x.append(state)
                y.append(expert)
            with torch.no_grad():
                action=net(torch.from_numpy(state)).numpy() if student else expert
            q,v=env.step(np.clip(action,-6.5,6.5),np.zeros(2))
    return torch.tensor(np.asarray(x)),torch.tensor(np.asarray(y),dtype=torch.float32)


def train_method(method,seed,out):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    net=network()
    opt=torch.optim.Adam(net.parameters(),lr=.003)
    loss=torch.nn.MSELoss()
    x,y=dataset(SPEC["initial_teacher_trajectories"],seed,"mujoco")
    validation,labels=dataset(3,seed+10000,"mujoco")
    curve=[]
    collection=[]
    for stage in range(1+SPEC["aggregate_rounds"]):
        if stage:
            xx,yy=visits(net,seed+100*stage,SPEC["new_trajectories_per_round"],method=="dagger")
            x,y=torch.cat((x,xx)),torch.cat((y,yy))
            collection.append(dict(stage=stage,visited_by="student" if method=="dagger" else "teacher",
                examples=len(xx),expert_label="computed torque",feature_sha256=__import__("hashlib").sha256(xx.numpy().tobytes()).hexdigest()))
        for epoch in range(SPEC["epochs_per_stage"]):
            for idx in torch.randperm(len(x)).split(SPEC["batch_size"]):
                opt.zero_grad()
                value=loss(net(x[idx]),y[idx])
                value.backward()
                opt.step()
            with torch.no_grad():
                curve.append(dict(stage=stage,epoch=epoch+1,samples=len(x),train_mse_Nm2=float(loss(net(x),y)),validation_mse_Nm2=float(loss(net(validation),labels))))
    checkpoint=out/"policy.pt"
    torch.save(net.state_dict(),checkpoint)
    write_rows(out/"curve.csv",curve)
    policy=load_policy(checkpoint)
    scores=[]
    traces={}
    for name in SPEC["conditions"]:
        for s in SPEC["test_seeds"]:
            a=simulate(policy,"fixed",PROTOCOL["conditions"][name],s,PROTOCOL)
            traces[f"{name}_{s}"]=a.astype(np.float32)
            scores.append(dict(method=method,training_seed=seed,condition=name,test_seed=s,**score(a,"fixed",PROTOCOL)))
    np.savez_compressed(out/"evaluations.npz",**traces)
    write_rows(out/"evaluation.csv",scores)
    dump(out/"fit.json",dict(method=method,training_seed=seed,aggregation=collection,
        validation_trajectories=3,validation_seed=seed+10000,final_samples=len(x),
        config_sha256=sha(CONFIG),checkpoint_sha256=sha(checkpoint),backend="mujoco",
        evaluations_sha256=sha(out/"evaluations.npz"),code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()))
    print(method,seed,len(scores),"held-out trials",flush=True)
