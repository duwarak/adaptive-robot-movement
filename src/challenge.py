"""Run the locked two-link MuJoCo benchmark with the retained policy on CPU.

The plant owns fault parameters. Controllers see the target, noisy state and
issued commands. Ground truth enters only the oracle, the simulator and scoring.
"""
import argparse
import csv
import hashlib
import json
import platform
import subprocess
from collections import deque
from pathlib import Path
from time import perf_counter

import mujoco
import numpy as np
import torch

from .controllers import pd, teacher
from .dynamics import DT, LIMIT, MuJoCo, nominal
from .estimator import Estimator, compensate
from .learn import load_policy
from .trajectory import reference

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/locked-v1.json"
FIELDS = ("time q1 q2 target1 target2 true_a1 true_a2 estimate1 estimate2 "
          "u1 u2 v1 v2 base1 base2 predicted_v1 predicted_v2 measured_next_v1 "
          "measured_next_v2 applied1 applied2 external1 external2 gate1 gate2").split()
COL = {name: index for index, name in enumerate(FIELDS)}


def target(t, scale, phase, speed):
    """Time-scale the sinusoid and both of its derivatives consistently."""
    q, v, acc = reference(t * speed, scale, phase)
    return q, v * speed, acc * speed**2


def forces(condition, elapsed, velocity, delivered):
    """Private plant-side perturbations. Torque is measured in N m."""
    gain = np.ones(2)
    external = np.zeros(2)
    if elapsed >= 0:
        ramp = condition.get("ramp_s", 0)
        progress = min(1., elapsed / ramp) if ramp else 1.
        gain[0] += (condition.get("gain", 1.) - 1.) * progress
        external -= condition.get("damping", 0.) * velocity
        if elapsed < condition.get("pulse_s", 0.):
            external[0] += condition["pulse_Nm"]
        external[0] -= condition.get("opposing_command_fraction", 0.) * delivered[0]
    return gain, external


def simulate(policy, mode, condition, seed, cfg, *, observer=None):
    """Return the timestamped trace. Estimates in each row include its transition."""
    env = MuJoCo()
    if env.model.opt.timestep != DT or cfg["dt_s"] != DT or cfg["command_limit_Nm"] != LIMIT:
        raise ValueError("The simulator and locked budget disagree")
    mass_ratio = condition.get("mass_ratio", 1.)
    if mass_ratio != 1.:
        env.model.body_mass[1:] *= mass_ratio
        env.model.body_inertia[1:] *= mass_ratio
        mujoco.mj_setConst(env.model, env.data)
    estimating = mode in ("adaptive", "estimate_only", "gated")
    estimator = Estimator(cfg["window"], track_fit=mode == "gated",
                          min_energy=cfg["gate_min_energy"])
    speed = condition.get("speed", 1.)
    noise = condition.get("noise", 0.)
    rng = np.random.default_rng(seed)
    scale, phase = 1 + rng.uniform(-.08, .08), rng.uniform(-.2, .2)
    q, v, _ = target(0, scale, phase, speed)
    env.reset(q, v)
    obs_q, obs_v = q.copy(), v.copy()
    control = {"pd": pd, "teacher": teacher}.get(mode, policy)
    delay = condition.get("delay_steps", 0)
    history = deque([np.zeros(2) for _ in range(delay)], maxlen=delay or None)
    rows = np.empty((cfg["steps"], len(FIELDS)))
    for step in range(cfg["steps"]):
        t = step * DT
        elapsed = t - cfg["event_s"]
        ref = target(t, scale, phase, speed)
        base = np.clip(control(obs_q, obs_v, ref), -LIMIT, LIMIT)
        gate = np.zeros(2, dtype=bool)
        scale_by = np.ones(2)
        if mode == "oracle":
            scale_by, _ = forces(condition, elapsed, v, np.zeros(2))
        elif mode == "adaptive":
            scale_by = estimator.gain
        elif mode == "gated":
            gate = estimator.relative_residual <= cfg["gate_relative_residual"]
            scale_by = np.where(gate, estimator.gain, 1.)
        issued = compensate(base, scale_by)
        delivered = history[0] if delay and elapsed >= 0 else issued
        if delay:
            history.append(issued.copy())
        gain, external = forces(condition, elapsed, v, delivered)
        applied = gain * delivered
        next_q, next_v = env.step(applied, external)
        measured_q = next_q + rng.normal(0, noise, 2)
        measured_v = next_v + rng.normal(0, noise, 2)
        mass, bias = nominal(obs_q, obs_v)
        predicted_v = obs_v + DT * np.linalg.solve(mass, issued - bias)
        if estimating:
            estimator.update(obs_q, obs_v, measured_v, issued)
        rows[step] = [t, *q, *ref[0], *gain, *estimator.gain, *issued, *v, *base,
                      *predicted_v, *measured_v, *applied, *external, *gate]
        if observer is not None:
            observer(env, rows[step], mode)
        q, v, obs_q, obs_v = next_q, next_v, measured_q, measured_v
    return rows


def tip(angles):
    """Shoulder at the origin, link lengths 0.60 and 0.45 metres."""
    cumulative = np.cumsum(angles, axis=-1)
    lengths = np.array([.6, .45])
    return np.stack([np.cos(cumulative) @ lengths, np.sin(cumulative) @ lengths], axis=-1)


def first_sustained(mask, count):
    """Index of the first sample of a sustained event, or None."""
    if len(mask) < count:
        return None
    hits = np.flatnonzero(np.convolve(mask.astype(int), np.ones(count, int), "valid") == count)
    return int(hits[0]) if len(hits) else None


def score(rows, mode, cfg):
    """Independent post-run monitor; never feeds hidden signals to a controller."""
    if not np.isfinite(rows).all() or np.max(np.abs(rows[:, 9:11])) > LIMIT + 1e-7:
        raise ValueError("Nonfinite trace or command outside the registered budget")
    post = rows[rows[:, 0] >= cfg["event_s"]]
    q, target_q = post[:, 1:3], post[:, 3:5]
    error = q - target_q
    u = post[:, 9:11]
    metrics = dict(rmse_rad=np.sqrt(np.mean(error**2)), mae_rad=np.mean(np.abs(error)),
                   max_rad=np.max(np.abs(error)), endpoint_mean_m=np.linalg.norm(tip(q)-tip(target_q),axis=1).mean(),
                   saturation_fraction=np.mean(np.any(np.abs(u) >= LIMIT-1e-6,axis=1)),
                   command_step_Nm=np.abs(np.diff(u,axis=0)).mean(),
                   jerk_rms_rad_s3=np.sqrt(np.mean((np.diff(post[:,11:13],n=2,axis=0)/DT**2)**2)),
                   prediction_rmse_rad_s=np.sqrt(np.mean((post[:,15:17]-post[:,17:19])**2)),
                   gain_mae=None, healthy_alarm_fraction=None, alarm_delay_s=None,
                   missed_alarm=None, gate_open_fraction=None)
    if mode in ("adaptive","gated","estimate_only"):
        metrics["gain_mae"] = np.mean(np.abs(post[:,7:9]-post[:,5:7]))
        alarm = post[:,7] < cfg["gain_alarm_threshold"]
        affected = post[:,5] < cfg["gain_alarm_threshold"]
        metrics["healthy_alarm_fraction"] = np.mean(alarm[~affected]) if (~affected).any() else None
        if affected.any():
            start = np.flatnonzero(affected)[0]
            index = first_sustained(alarm[start:] & affected[start:], cfg["hold_steps"])
            metrics["missed_alarm"] = int(index is None)
            metrics["alarm_delay_s"] = None if index is None else (index+1)*DT
    if mode == "gated":
        metrics["gate_open_fraction"] = post[:,23:25].mean()
    return metrics


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(out, config=CONFIG):
    cfg = json.loads(config.read_text())
    checkpoint = ROOT / cfg["checkpoint"]
    if digest(checkpoint) != cfg["checkpoint_sha256"]:
        raise ValueError("Frozen checkpoint checksum mismatch")
    out.mkdir(parents=True, exist_ok=False)
    trials = out / "trials"
    trials.mkdir()
    policy = load_policy(checkpoint)
    start = perf_counter()
    records = []
    for name, condition in cfg["conditions"].items():
        traces = {}
        for mode in cfg["controllers"]:
            for seed in cfg["seeds"]:
                trace = simulate(policy, mode, condition, seed, cfg)
                records.append(dict(condition=name, controller=mode, seed=seed,
                                    **score(trace, mode, cfg)))
                traces[f"{mode}_{seed}"] = trace.astype(np.float32)
        np.savez_compressed(trials / f"{name}.npz", **traces)
    with (out / "scores.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)
    version = subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,text=True,capture_output=True)
    metadata = dict(code_commit=version.stdout.strip() or None, protocol=cfg,
                    protocol_canonical_sha256=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest(),
                    fields=FIELDS, trace_precision="float32; scores computed before rounding",
                    python=platform.python_version(), numpy=np.__version__, torch=torch.__version__,
                    mujoco=mujoco.__version__, seconds_including_io=perf_counter()-start,
                    trials=len(records))
    (out/"run.json").write_text(json.dumps(metadata,indent=2)+"\n")
    print(f"{len(records)} MuJoCo trials saved to {out}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    run(args.out)
