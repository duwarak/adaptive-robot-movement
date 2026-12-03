"""Classical teacher and feedback comparison; both observe the same state."""
import numpy as np
from .dynamics import nominal, LIMIT

def teacher(q,v,r):
    """Computed torque: cancel nominal dynamics and track reference acceleration."""
    qr,vr,ar=r; m,c=nominal(q,v)
    return np.clip(m@(ar+35*(qr-q)+12*(vr-v))+c,-LIMIT,LIMIT)

def pd(q,v,r):
    """Conventional feedback baseline: no access to hidden actuator gain."""
    qr,vr,_=r
    return np.clip(np.array([12.,6.])*(qr-q)+np.array([3.,1.4])*(vr-v),-LIMIT,LIMIT)
