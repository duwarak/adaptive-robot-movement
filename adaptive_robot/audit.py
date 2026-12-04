"""Replay development experiments and connect retained media to exact source samples."""
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.challenge import score,simulate
from src.learn import load_policy
from src.verify import compare_records
from .analysis import read
from .lab import CONFIG,PROTOCOL,ROOT,sha
from .learning import CONFIG as EXT_CONFIG,SPEC
from .studies import actuator_trials,comparisons,motor_study


def validate():
    evidence=ROOT/"evidence"
    count=0
    for folder in sorted((evidence/"learning").iterdir()):
        fit=json.loads((folder/"fit.json").read_text())
        assert fit["config_sha256"]==sha(EXT_CONFIG)
        assert fit["checkpoint_sha256"]==sha(folder/"policy.pt")
        assert fit["evaluations_sha256"]==sha(folder/"evaluations.npz")
        net=load_policy(folder/"policy.pt")
        records=[]
        with np.load(folder/"evaluations.npz",allow_pickle=False) as stored:
            for case in SPEC["conditions"]:
                for seed in SPEC["test_seeds"]:
                    a=simulate(net,"fixed",PROTOCOL["conditions"][case],seed,PROTOCOL)
                    np.testing.assert_allclose(a.astype(np.float32),stored[f"{case}_{seed}"],rtol=1e-6,atol=2e-6)
                    records.append(dict(method=fit["method"],training_seed=fit["training_seed"],condition=case,test_seed=seed,**score(a,"fixed",PROTOCOL)))
        compare_records(records,read(folder/"evaluation.csv"),["method","training_seed","condition","test_seed"])
        count+=len(records)
    mech=evidence/"mechanics"
    study=json.loads((mech/"study.json").read_text())
    assert study["config_sha256"]==sha(EXT_CONFIG)
    for f,digest in study["hashes"].items():
        assert sha(mech/f)==digest,f
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp)
        policy=load_policy(ROOT/PROTOCOL["checkpoint"])
        motor_study(policy,temp)
        comparisons(policy,temp)
        actuator_trials(temp)
        for f in study["hashes"]:
            if f.endswith(".npz"):
                with np.load(mech/f) as saved,np.load(temp/f) as new:
                    assert set(saved.files)==set(new.files)
                    for k in saved.files:
                        np.testing.assert_allclose(saved[k],new[k],rtol=1e-6,atol=2e-6)
            else:
                saved,new=read(mech/f),read(temp/f)
                keys={"factorial.csv":["seed","gain","speed","controller"],"actuators.csv":["seed","speed","plant"],
                      "tuning.csv":["kp","kd","ki"],"sensor_windows.csv":["condition","seed","t_start_s"]}[f]
                compare_records(new,saved,keys)
    for folder in sorted(p for p in (ROOT/"media/lab").iterdir() if p.is_dir()):
        manifest=json.loads((folder/"manifest.json").read_text())
        for name,digest in manifest["files"].items():
            assert sha(folder/name)==digest,(folder,name)
        if folder.name=="V01":
            assert manifest["model_source_sha256"]==sha(ROOT/manifest["model_source"])
            continue
        assert manifest["config_sha256"]==sha(CONFIG) and manifest["model_sha256"]==sha(ROOT/"model/two_link.xml")
        for label,panel in manifest["panels"].items():
            src=panel["trace_source"].replace("\\","/")
            path=(folder if src=="raw.npz" else ROOT)/src
            with np.load(path,allow_pickle=False) as bundle:
                key=label if src=="raw.npz" else panel["controller"] if src.startswith("evidence/") else f'{panel["controller"]}_{manifest["seed"]}'
                arr=np.ascontiguousarray(bundle[key],dtype="<f8")
                assert hashlib.sha256(arr.tobytes()).hexdigest()==panel["array_sha256_float64"],(folder,label)
    sources=json.loads((evidence/"analysis/sources.json").read_text())
    for path,digest in sources.items():
        assert sha(ROOT/path)==digest,path
    # Physical trajectories. Tuning used three candidates x two seeds x two conditions.
    return count+len(read(mech/"factorial.csv"))+len(read(mech/"actuators.csv"))+12+12
