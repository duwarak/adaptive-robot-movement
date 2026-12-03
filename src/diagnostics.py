"""Development-only ablations, timing and offline identification sensitivity."""
import argparse
import csv
import json
import tracemalloc
from pathlib import Path
from time import perf_counter, perf_counter_ns

import numpy as np

from .challenge import CONFIG, ROOT, score, simulate
from .dynamics import DT, nominal
from .estimator import Estimator, compensate
from .learn import load_policy, network, train
from .trajectory import reference


def save(path, rows):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def sensitivity(trace):
    """Replay identical fixed-policy transitions; derivative uses clean next velocity."""
    q, v, u = trace[:,1:3], trace[:,11:13], trace[:,9:11]
    inferred = []
    for i in range(len(trace)-1):
        mass, bias = nominal(q[i], v[i])
        inferred.append(mass @ ((v[i+1]-v[i])/DT) + bias)
    torque = np.asarray(inferred)
    rows = []
    for width, decay, threshold, floor in [(60,1,.15,.2),(20,1,.15,.2),(120,1,.15,.2),
                                           (60,.9,.15,.2),(60,1,1.,.2),(60,1,.15,.6)]:
        estimates = []
        gain = np.ones(2)
        for k in range(len(torque)):
            sl = slice(max(0,k+1-width),k+1)
            commands = u[sl]
            weights = decay ** np.arange(len(commands)-1,-1,-1)[:,None]
            energy = (weights * commands**2).sum(axis=0)
            excited = energy > threshold
            fitted = (weights*commands*torque[sl]).sum(axis=0) / np.maximum(energy,1e-12)
            gain[excited] = np.clip(fitted[excited],floor,1.2)
            estimates.append(gain.copy())
        post = trace[:-1,0] >= 2.4
        mae = np.abs(np.array(estimates)[post] - trace[:-1,5:7][post]).mean()
        rows.append(dict(window=width,forgetting=decay,energy_threshold=threshold,
                         gain_floor=floor,offline_gain_mae=mae))
    return rows


def profile(policy):
    q, v, _ = reference(0)
    estimator = Estimator()
    infer, fit, loop = [], [], []
    for step in range(1100):
        ref = reference(step*DT)
        a = perf_counter_ns()
        base = policy(q,v,ref)
        b = perf_counter_ns()
        u = compensate(base,estimator.gain)
        c = perf_counter_ns()
        estimator.update(q,v,v,u)
        end = perf_counter_ns()
        if step >= 100:
            infer.append((b-a)/1000)
            fit.append((end-c)/1000)
            loop.append((end-a)/1000)
    return {key:dict(mean_us=float(np.mean(vals)), p95_us=float(np.percentile(vals,95)),
                     max_us=float(np.max(vals))) for key,vals in
            (("policy",infer),("estimator",fit),("controller_and_update",loop))}


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    cfg = json.loads(CONFIG.read_text())
    start = perf_counter()
    train("mujoco", out, perturb=False)
    elapsed = perf_counter()-start
    rows, fits = [], []
    for training, checkpoint in (("perturbed",ROOT/cfg["checkpoint"]),("nominal_only",out/"policy.pt")):
        policy = load_policy(checkpoint)
        for label in ("nominal","loss50","unseen"):
            for seed in (201,202,203):
                trace = simulate(policy,"fixed",cfg["conditions"][label],seed,cfg)
                rows.append(dict(training=training,condition=label,seed=seed,
                                 rmse_rad=score(trace,"fixed",cfg)["rmse_rad"]))
                if training == "perturbed" and label == "loss50":
                    fits.extend(dict(seed=seed,**s) for s in sensitivity(trace))
    save(out/"coverage.csv",rows)
    save(out/"sensitivity.csv",fits)
    policy = load_policy(ROOT/cfg["checkpoint"])
    timing = profile(policy)
    tracemalloc.start()
    profile(policy)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    stats = dict(training_nominal_only_s=elapsed, parameters=sum(p.numel() for p in network().parameters()),
                 timing=timing, python_traced_peak_bytes_including_timing_arrays=peak,
                 setup="CPU, 100 warmup and 1000 timed calls, fixed joint state, no simulator or rendering in loop")
    (out/"profile.json").write_text(json.dumps(stats,indent=2)+"\n")
    print(stats)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    run(parser.parse_args().out)
