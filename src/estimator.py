"""Causal sliding-window least squares on command/observed-motion pairs.
Why: estimate two scalar gains without training another network. An external torque
or wrong model can cause biased estimates; a residual alone does not identify faults.
"""
from collections import deque
import numpy as np
from .dynamics import nominal, DT, LIMIT

class Estimator:
    def __init__(self,window=60, *, track_fit=False, min_energy=.15):
        self.samples=deque(maxlen=window); self.gain=np.ones(2)
        self.track_fit = track_fit
        self.min_energy = min_energy
        self.relative_residual = np.full(2, np.inf)
    def update(self,q,v,v_next,command):
        m,c=nominal(q,v); inferred=m@((v_next-v)/DT)+c
        self.samples.append((command.copy(),inferred))
        U,T=map(np.array,zip(*self.samples)); energy=(U*U).sum(axis=0)
        # Keep prior in unexcited channels; clip compensation to physical bounds.
        sufficient=energy>self.min_energy
        estimate=(U*T).sum(axis=0)/np.maximum(energy,1e-12)
        self.gain[sufficient]=np.clip(estimate[sufficient],.2,1.2)
        if self.track_fit:
            residual = T - U * self.gain
            self.relative_residual = np.linalg.norm(residual, axis=0) / np.maximum(
                np.linalg.norm(T, axis=0), 1e-9
            )
            self.relative_residual[~sufficient] = np.inf
        return self.gain.copy()

def compensate(command,gain):
    return np.clip(command/np.maximum(gain,.2),-LIMIT,LIMIT)
