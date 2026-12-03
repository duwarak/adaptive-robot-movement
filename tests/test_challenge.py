import json

import numpy as np
import pytest

from src.challenge import CONFIG, ROOT, first_sustained, forces, score, simulate, target, tip
from src.dynamics import DT, LIMIT, MuJoCo
from src.estimator import Estimator
from src.experiment import rollout
from src.learn import load_policy
from src.dynamics import nominal

CFG = json.loads(CONFIG.read_text())


def test_target_velocity_and_acceleration():
    t, scale, phase, speed = .7, .93, .25, 1.45
    left, right = [target(t + offset, scale, phase, speed) for offset in (-1e-5, 1e-5)]
    _, velocity, acceleration = target(t, scale, phase, speed)
    for order, expected in enumerate((velocity, acceleration)):
        np.testing.assert_allclose((right[order] - left[order]) / 2e-5, expected, atol=1e-8)


def test_injection_and_diagnostic_equivalence():
    u = np.array([2., -.3])
    velocity = np.array([.1, .2])
    for condition in ("loss50", "mimic_loss"):
        a, d = forces(CFG["conditions"][condition], -.001, velocity, u)
        np.testing.assert_allclose(a*u+d, u)
        a, d = forces(CFG["conditions"][condition], 0, velocity, u)
        np.testing.assert_allclose(a*u+d, [1., -.3])
    a, _ = forces(CFG["conditions"]["gradual"], .6, velocity, u)
    assert np.isclose(a[0], .75)


def test_estimator_abstains_without_excitation():
    est = Estimator(track_fit=True)
    est.update(np.zeros(2), np.zeros(2), np.ones(2), np.zeros(2))
    np.testing.assert_equal(est.gain, [1.,1.])
    assert np.isinf(est.relative_residual).all()


def test_nominal_dynamics_match_mujoco_inertia_and_bias():
    env = MuJoCo()
    rng = np.random.default_rng(42)
    for _ in range(12):
        q, v = rng.normal(size=(2,2))
        env.reset(q, v)
        dense = np.zeros((2,2))
        if int(env.mj.__version__.split(".")[0]) >= 4:
            env.mj.mj_fullM(env.model, env.data, dense)
        else:
            try:
                env.mj.mj_fullM(env.model, env.data, dense)
            except TypeError:
                env.mj.mj_fullM(env.model, dense, env.data.qM)
        mass, bias = nominal(q,v)
        np.testing.assert_allclose(mass, dense, atol=1e-12)
        np.testing.assert_allclose(bias, env.data.qfrc_bias, atol=1e-12)


def test_model_and_monitor():
    env = MuJoCo()
    assert env.model.nq == env.model.nu == 2
    np.testing.assert_allclose(env.model.actuator_ctrlrange, [[-LIMIT,LIMIT]]*2)
    np.testing.assert_allclose(tip([[0,0],[np.pi/2,0]]), [[1.05,0],[0,1.05]], atol=1e-10)
    assert first_sustained(np.array([0,1,0,1,1], bool),2) == 3
    assert first_sustained(np.ones(2,bool),3) is None
    trace = np.zeros((10,25))
    trace[:,0] = 2.4 + np.arange(10)*DT
    trace[:,1:3] = 1.
    assert score(trace,"fixed",CFG)["rmse_rad"] == pytest.approx(1.)
    trace[0,9] = LIMIT+.001
    with pytest.raises(ValueError):
        score(trace,"fixed",CFG)


@pytest.mark.parametrize("mode", ["fixed","estimate_only","adaptive","oracle","pd","teacher"])
def test_legacy_trace_parity(mode):
    policy = load_policy(ROOT / CFG["checkpoint"])
    actual = simulate(policy, mode, CFG["conditions"]["loss50"], 1, CFG)
    expected = rollout("mujoco", policy, mode, "loss50", 1)
    np.testing.assert_allclose(actual[:,:11], expected, atol=1e-11, rtol=1e-10)


def test_hidden_labels_cannot_change_non_oracle_commands():
    policy = load_policy(ROOT / CFG["checkpoint"])
    short = dict(CFG, steps=120, event_s=.1)
    for mode in ("fixed", "adaptive", "gated"):
        weak, mimic = [simulate(policy,mode,CFG["conditions"][name],101,short)
                       for name in ("loss50","mimic_loss")]
        assert np.any(weak[:,5] != mimic[:,5])
        np.testing.assert_allclose(weak[:,[1,2,7,8,9,10]],mimic[:,[1,2,7,8,9,10]],atol=1e-10)
