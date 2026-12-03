"""Smooth two-joint target poses using sinusoids; derivatives are analytic."""
import numpy as np

def reference(t, scale=1., phase=0.):
    w=np.array([1.6,2.2]); a=scale*np.array([.65,.8]); p=np.array([phase,phase+.7]); z=w*t+p
    return a*np.sin(z), a*w*np.cos(z), -a*w*w*np.sin(z)
