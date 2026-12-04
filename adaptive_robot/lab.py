"""Fresh and recorded experiments share the frozen physical model and scoring code."""
import csv
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import mujoco
import numpy as np

from src.challenge import CONFIG, FIELDS, ROOT, score, simulate
from src.learn import load_policy

CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text())
PROTOCOL = json.loads(CONFIG.read_text())
MODES = PROTOCOL["controllers"]
DEFAULT_MODES = ["fixed", "adaptive", "gated", "pd", "oracle"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def new_dir(path, label):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = Path(path) if path else ROOT / "runs" / f"{label}-{stamp}"
    dest.mkdir(parents=True, exist_ok=False)
    return dest.resolve()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False, default=str)+"\n",encoding="utf-8")


def condition_for(experiment, gain=None):
    if gain is not None and not 0 <= gain <= 1:
        raise ValueError("Remaining effectiveness must be in [0, 1]")
    condition = dict(PROTOCOL["conditions"][CATALOG[experiment]["condition"]])
    if gain is not None:
        condition["gain"] = gain
    return condition


def fresh(experiment, modes, seed, gain=None, observer=None):
    checkpoint = ROOT / PROTOCOL["checkpoint"]
    if sha(checkpoint) != PROTOCOL["checkpoint_sha256"]:
        raise ValueError("Checkpoint differs from the frozen model")
    policy = load_policy(checkpoint)
    condition = condition_for(experiment, gain)
    return {m:simulate(policy,m,condition,seed,PROTOCOL,observer=observer) for m in modes}


def archived(experiment, modes, seed, source=None):
    case = CATALOG[experiment]["condition"]
    if source:
        folder = Path(source)
        meta = json.loads((folder/"run.json").read_text())
        if meta["experiment"] != experiment or meta["seed"] != seed:
            raise ValueError("The selected experiment or seed differs from the run manifest")
        archive = folder/"traces.npz"
        if sha(archive) != meta["trace_sha256"]:
            raise ValueError("Recorded observations differ from their manifest")
        keys = modes
    else:
        archive = ROOT/"results_locked"/"trials"/(case+".npz")
        keys = [f"{m}_{seed}" for m in modes]
    with np.load(archive,allow_pickle=False) as data:
        if any(k not in data for k in keys):
            raise ValueError(f"Missing selected trace in {archive}. Use --fresh or choose a recorded seed/controller.")
        return {mode:data[key].astype(float) for mode,key in zip(modes,keys)}


def save_run(dest,experiment,traces,seed,gain=None):
    rows = [dict(controller=m,seed=seed,**score(a,m,PROTOCOL)) for m,a in traces.items()]
    with (dest/"scores.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    np.savez_compressed(dest/"traces.npz",**traces)
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    dump(dest/"run.json",dict(experiment=experiment,seed=seed,condition=condition_for(experiment,gain),
        controllers=list(traces),fields=FIELDS,code_commit=head,backend="mujoco",mujoco=mujoco.__version__,
        recorded_utc=datetime.now(timezone.utc).isoformat(),terminal_program=os.getenv("TERM_PROGRAM"),
        vscode_pid=os.getenv("VSCODE_PID"),run_origin="fresh simulation",dt_s=PROTOCOL["dt_s"],
        duration_s=PROTOCOL["steps"]*PROTOCOL["dt_s"],event_s=PROTOCOL["event_s"],
        model_sha256=sha(ROOT/"model/two_link.xml"),config_sha256=sha(CONFIG),
        checkpoint_sha256=PROTOCOL["checkpoint_sha256"],trace_sha256=sha(dest/"traces.npz")))
    for row in rows:
        print(f'{row["controller"]:14s} {row["rmse_rad"]:.6f} rad   saturation {row["saturation_fraction"]:.1%}')
    print(dest)
