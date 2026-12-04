"""Re-execute recorded physics and check every result file against its evidence.

Run from a Git checkout. The report destination should be outside the checkout.
Display-equation rendering and the legacy simulator are separate release checks.
"""
import argparse
import ast
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

import numpy as np
import torch
from PIL import Image

from .challenge import CONFIG, ROOT, FIELDS, score, simulate
from .experiment import rollout
from .figures import aggregate, add_recovery, read
from .learn import load_policy, network


def compare(a,b, *, atol=1e-8, rtol=1e-6):
    np.testing.assert_allclose(a,b,rtol=rtol,atol=atol,equal_nan=True)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_records(actual, expected, keys):
    indexed=lambda rows:{tuple(str(r[k]) for k in keys):r for r in rows}
    left,right=indexed(actual),indexed(expected)
    assert len(left)==len(actual)==len(right)==len(expected) and left.keys()==right.keys()
    for key,row in left.items():
        other=right[key]
        assert row.keys()==other.keys()
        for field,val in row.items():
            if field in keys:
                continue
            if val in (None,""):
                assert other[field] in (None,""),(key,field)
            else:
                compare(float(val),float(other[field]),atol=1e-8)


def legacy(directory):
    location=ROOT/directory
    analytic=directory=="results"
    backend="analytic" if analytic else "mujoco"
    scores=read(location/("summary_single_seed.csv" if analytic else "summary.csv"))
    assert len(scores)==(42 if analytic else 210)
    policy=load_policy(location/"policy.pt")
    grouped={}
    for row in scores:
        scenario,mode,seed=row["scenario"],row["controller"],int(row["seed"])
        assert row["backend"]==backend
        a=rollout(backend,policy,mode,scenario,seed)
        if seed==1:
            old=np.loadtxt(location/"trials"/f"{scenario}_{mode}.csv",delimiter=",",skiprows=1)
            compare(a,old,atol=3e-5,rtol=1e-5)
        post=a[a[:,0]>=2.4]
        rmse=np.sqrt(np.mean((post[:,1:3]-post[:,3:5])**2))
        sat=np.mean(np.any(np.abs(post[:,9:11])>=6.5-1e-6,axis=1))
        mae=np.abs(post[:,7:9]-post[:,5:7]).mean() if mode in ("adaptive","estimate_only") else np.nan
        compare([rmse,sat,mae],[float(row[k]) for k in ("post_event_rmse_rad","saturated_fraction","gain_mae")],atol=1e-6)
        grouped.setdefault((scenario,mode),[]).append(rmse)
    if not analytic:
        for row in read(location/"aggregates.csv"):
            group=grouped[row["scenario"],row["controller"]]
            compare([np.mean(group),np.std(group,ddof=1)],
                    [float(row["mean_rmse_rad"]),float(row["sample_sd_rad"])],atol=1e-7)
    return len(scores)


def locked():
    folder=ROOT/"results_locked"
    cfg=json.loads(CONFIG.read_text())
    record=json.loads((folder/"run.json").read_text())
    assert record["fields"]==FIELDS and record["protocol"]==cfg
    assert record["protocol_canonical_sha256"]==hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest()
    assert sha(ROOT/cfg["checkpoint"])==cfg["checkpoint_sha256"]
    policy=load_policy(ROOT/cfg["checkpoint"])
    scores=[]
    for name,condition in cfg["conditions"].items():
        with np.load(folder/"trials"/f"{name}.npz",allow_pickle=False) as traces:
            assert set(traces.files)=={f"{m}_{s}" for m in cfg["controllers"] for s in cfg["seeds"]}
            for mode in cfg["controllers"]:
                for seed in cfg["seeds"]:
                    data=simulate(policy,mode,condition,seed,cfg)
                    compare(data.astype(np.float32),traces[f"{mode}_{seed}"],atol=2e-6)
                    scores.append(dict(condition=name,controller=mode,seed=seed,**score(data,mode,cfg)))
    keys=["condition","controller","seed"]
    compare_records(scores,read(folder/"scores.csv"),keys)
    saved=read(folder/"scores.csv")
    add_recovery(saved,folder)
    compare_records(saved,read(folder/"review/scores_with_recovery.csv"),keys)
    compare_records(aggregate(saved),read(folder/"review/summary.csv"),keys[:2])
    return len(scores)


def diagnostics():
    from .diagnostics import sensitivity
    cfg=json.loads(CONFIG.read_text())
    folder=ROOT/"results_diagnostics"
    scores, fits=[],[]
    for label,path in (("perturbed",ROOT/cfg["checkpoint"]),("nominal_only",folder/"policy.pt")):
        policy=load_policy(path)
        for name in ("nominal","loss50","unseen"):
            for seed in (201,202,203):
                trace=simulate(policy,"fixed",cfg["conditions"][name],seed,cfg)
                scores.append(dict(training=label,condition=name,seed=seed,rmse_rad=score(trace,"fixed",cfg)["rmse_rad"]))
                if label=="perturbed" and name=="loss50":
                    fits.extend(dict(seed=seed,**f) for f in sensitivity(trace))
    compare_records(scores,read(folder/"coverage.csv"),["training","condition","seed"])
    compare_records(fits,read(folder/"sensitivity.csv"),["seed","window","forgetting","energy_threshold","gain_floor"])
    return len(scores)


def check_file(path):
    ext=path.suffix
    if ext==".py":
        ast.parse(path.read_text(encoding="utf-8-sig"))
        return "Python parsed"
    if ext==".csv":
        with path.open(newline="",encoding="utf-8-sig") as stream:
            reader=csv.reader(stream)
            header=next(reader)
            count=0
            for row in reader:
                assert len(row)==len(header)
                count+=1
            assert count>0
        return f"CSV schema and {count} data rows"
    if ext==".npz":
        with np.load(path,allow_pickle=False) as file:
            legacy_locked=path.parent==ROOT/"results_locked/trials"
            if legacy_locked:
                assert len(file.files)==21
            assert file.files
            for name in file.files:
                a=file[name]
                assert a.size and np.isfinite(a).all()
                if legacy_locked or path.name in ("evaluations.npz","traces.npz"):
                    assert a.shape==(1200,25)
        return "Numeric archive and trace dimensions checked"
    if ext==".pt":
        model=network()
        model.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
        assert torch.isfinite(model(torch.zeros((1,10)))).all()
        return "Weights loaded and inference executed"
    if ext in (".gif",".png"):
        with Image.open(path) as image:
            frames=getattr(image,"n_frames",1)
            for k in range(frames):
                image.seek(k)
                image.load()
        return f"Decoded {frames} image frame(s)"
    if ext==".mp4":
        import imageio_ffmpeg
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-xerror","-i",str(path),"-f","null","-"],check=True)
        return "Video decoded in full"
    if ext in (".json",".code-workspace"):

        doc=json.loads(path.read_text())
        if path.name=="training.json":
            assert sha(path.parent/"policy.pt")==doc["sha256"]
            curve=np.loadtxt(path.parent/"training_curve.csv",delimiter=",",skiprows=1)
            assert curve.shape==(120,3)
            compare(curve[-1,2],doc["final_validation_mse"])
        return "JSON parsed; training hashes and losses cross-checked where applicable"
    if ext==".md":
        source=path.read_text(encoding="utf-8")
        for match in re.finditer(r"!?\[[^\]\n]*\]\(([^)\n]+)\)",source):
            link=unquote(match.group(1)).split("#")[0].strip("<>")
            if link and "://" not in link and not link.startswith("mailto:"):
                assert (path.parent/link).exists(),(path,link)
        return "Markdown decoded and relative links resolved"
    if ext==".xml":
        import mujoco
        ElementTree.parse(path)
        assert mujoco.MjModel.from_xml_path(str(path)).nu==2
        return "XML parsed and MuJoCo model loaded"
    if ext==".pdf":
        from pypdf import PdfReader
        pages=PdfReader(path).pages
        assert len(pages)>0 and all(p.extract_text().strip() for p in pages)
        if path.name=="research-report.pdf":
            assert len(pages)==15
        return "PDF pages loaded and text extracted"
    if ext==".toml":
        import tomllib
        tomllib.loads(path.read_text(encoding="utf-8"))
        return "TOML parsed"
    if ext in (".txt",".cff",".sh") or path.name in (".gitignore",".gitattributes"):
        assert path.read_text(encoding="utf-8").strip()
        return "Text decoded"
    raise ValueError(f"Provide a check for {path.name}")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    verify_checkout(args.report)


def verify_checkout(report_path):
    raw=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode()
    entries,errors={},{}
    for name in filter(None,raw.split("\0")):
        path=ROOT/name
        try:
            entries[name]=dict(bytes=path.stat().st_size,sha256=sha(path),check=check_file(path))
        except Exception as error:
            errors[name]=repr(error)
    rollouts={}
    for name,verify in [(n,lambda n=n:legacy(n)) for n in ("results","results_mujoco","results_mujoco_transfer")]+[("results_locked",locked),("results_diagnostics",diagnostics)]:
        try:
            rollouts[name]=verify()
            print(name,rollouts[name],flush=True)
        except Exception as error:
            errors[name]=repr(error)
    try:
        from adaptive_robot.audit import validate
        rollouts["development_studies"]=validate()
    except Exception as error:
        errors["development_studies"]=repr(error)
    report=dict(commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                files=entries,simulations_replayed=rollouts,errors=errors)
    report_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"{len(entries)} files checked, {len(errors)} errors",flush=True)
    if errors:
        print(json.dumps(errors,indent=2)[:4000])
        sys.exit(1)


if __name__=="__main__":
    main()
