"""Behavioral cloning of a computed-torque teacher, not reinforcement learning.
Train on nominal trajectories with perturbed observation states to broaden coverage;
validation uses different full trajectories. Record initial and final losses.
"""
import hashlib,json
from pathlib import Path
import numpy as np
import torch
from torch import nn
from .dynamics import make_backend, DT
from .trajectory import reference
from .controllers import teacher

def features(q,v,r):
    qr,vr,ar=r
    return np.concatenate([q,v,qr-q,vr-v,ar]).astype(np.float32)

def dataset(n,seed,backend, *, perturb=True):
    rng=np.random.default_rng(seed); X=[]; Y=[]
    for _ in range(n):
        scale=rng.uniform(.7,1.2); phase=rng.uniform(-.5,.5)
        env=make_backend(backend); q,v,_=reference(0,scale,phase); env.reset(q,v)
        for j in range(600):
            t=j*DT; r=reference(t,scale,phase); u=teacher(q,v,r)
            if j%3==0:
                # Teacher labels perturbed states as well as the actual demonstration.
                for noise in (0.,float(perturb)):
                    qn=q+rng.normal(0,.09,2)*noise; vn=v+rng.normal(0,.22,2)*noise
                    X.append(features(qn,vn,r)); Y.append(teacher(qn,vn,r))
            q,v=env.step(u,np.zeros(2))
    return torch.tensor(np.array(X)),torch.tensor(np.array(Y),dtype=torch.float32)

def network(): return nn.Sequential(nn.Linear(10,64),nn.Tanh(),nn.Linear(64,64),nn.Tanh(),nn.Linear(64,2))

def train(backend,out,seed=11, *, perturb=True):
    torch.manual_seed(seed); torch.set_num_threads(1)
    X,Y=dataset(28,seed,backend,perturb=perturb); V,W=dataset(6,seed+1,backend)
    net=network(); opt=torch.optim.Adam(net.parameters(),lr=.003); loss=nn.MSELoss()
    with torch.no_grad(): initial=float(loss(net(V),W))
    rows=[]
    for epoch in range(120):
        for idx in torch.randperm(len(X)).split(256):
            opt.zero_grad(); l=loss(net(X[idx]),Y[idx]); l.backward(); opt.step()
        with torch.no_grad(): rows.append([epoch+1,float(loss(net(X),Y)),float(loss(net(V),W))])
    out=Path(out); out.mkdir(parents=True,exist_ok=True); path=out/'policy.pt'; torch.save(net.state_dict(),path)
    np.savetxt(out/'training_curve.csv',rows,delimiter=',',header='epoch,train_mse,val_mse',comments='')
    report={'backend':backend,'seed':seed,'training_samples':len(X),'validation_samples':len(V),'initial_validation_mse':initial,'final_validation_mse':rows[-1][2],'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    report['training_state_perturbations'] = perturb
    (out/'training.json').write_text(json.dumps(report,indent=2)); print(report)

def load_policy(path):
    torch.set_num_threads(1); net=network(); net.load_state_dict(torch.load(path,map_location='cpu',weights_only=True)); net.eval()
    def policy(q,v,r):
        with torch.no_grad(): return net(torch.from_numpy(features(q,v,r))).numpy()
    return policy
