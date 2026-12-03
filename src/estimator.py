"""Causal sliding-window least squares on command/observed-motion pairs.
Why: estimate two scalar gains without training another network. An external torque
or wrong model can cause biased estimates; a residual alone does not identify faults.
"""
from collections import deque
import numpy as np
from .dynamics import nominal, DT, LIMIT

class Estimator:
    def __init__(self,window=60):
        self.samples=deque(maxlen=window); self.gain=np.ones(2)
    def update(self,q,v,v_next,command):
        m,c=nominal(q,v); inferred=m@((v_next-v)/DT)+c
        self.samples.append((command.copy(),inferred))
        U,T=map(np.array,zip(*self.samples)); energy=(U*U).sum(axis=0)
        # Keep prior in unexcited channels; clip compensation to physical bounds.
        sufficient=energy>.15
        estimate=(U*T).sum(axis=0)/np.maximum(energy,1e-12)
        self.gain[sufficient]=np.clip(estimate[sufficient],.2,1.2)
        return self.gain.copy()

def compensate(command,gain):
    return np.clip(command/np.maximum(gain,.2),-LIMIT,LIMIT)
