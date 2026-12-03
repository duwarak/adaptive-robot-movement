"""Horizontal rigid-body dynamics; an independent analytic backend and MuJoCo adapter.
Why: isolate actuator loss without contact or balance confounds. The two backends
are intentionally labeled separately; matching parameters does not prove agreement.
"""
from pathlib import Path
import numpy as np
DT = 0.005
LIMIT = 6.5

def nominal(q, v):
    """Return mass matrix and Coriolis/centrifugal torque for the 2R model."""
    c = np.cos(q[1]); h = .135*np.sin(q[1])
    m = np.array([[.5475 + .27*c, .0675 + .135*c], [.0675 + .135*c, .0675]])
    # M11 constant = I1+I2+lc1²+l1²+lc2² = .5475
    return m, np.array([-h*(2*v[0]*v[1]+v[1]**2), h*v[0]**2])

class Analytic:
    def reset(self,q,v): self.q=q.copy(); self.v=v.copy()
    def step(self, torque, disturbance):
        m,c=nominal(self.q,self.v)
        self.v += DT*np.linalg.solve(m,torque+disturbance-c)
        self.q += DT*self.v
        return self.q.copy(),self.v.copy()

class MuJoCo:
    def __init__(self):
        import mujoco
        self.mj=mujoco
        self.model=mujoco.MjModel.from_xml_path(str(Path(__file__).resolve().parents[1]/'model/two_link.xml'))
        self.data=mujoco.MjData(self.model)
    def reset(self,q,v):
        self.mj.mj_resetData(self.model,self.data)
        self.data.qpos[:]=q; self.data.qvel[:]=v
        self.mj.mj_forward(self.model,self.data)
    def step(self,torque,disturbance):
        self.data.ctrl[:]=torque
        self.data.qfrc_applied[:]=disturbance
        self.mj.mj_step(self.model,self.data)
        return self.data.qpos.copy(),self.data.qvel.copy()

def make_backend(name):
    return Analytic() if name=='analytic' else MuJoCo()
