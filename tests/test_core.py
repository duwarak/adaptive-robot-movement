import numpy as np
from src.dynamics import nominal,DT,LIMIT,Analytic
from src.estimator import Estimator,compensate

def test_mass_positive():
    for angle in np.linspace(-np.pi,np.pi,50):
        m,_=nominal([0,angle],[0,0]); assert np.linalg.eigvalsh(m).min()>0

def test_hidden_gain_estimation():
    env=Analytic(); q=np.array([.2,.5]);v=np.array([.1,.2]);env.reset(q,v);est=Estimator();u=np.array([1.,.3]);gain=np.array([.5,1.]);
    for _ in range(100):
        qn,vn=env.step(gain*u,np.zeros(2));est.update(q,v,vn,u);q,v=qn,vn
    np.testing.assert_allclose(est.gain,gain,atol=1e-8)

def test_saturation():
    assert np.all(np.abs(compensate(np.array([6.,-6.]),np.array([.3,.3])))<=LIMIT)
