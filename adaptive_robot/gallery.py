"""Render sixteen reproducible movement demonstrations from time-indexed trials."""
import argparse
import hashlib
import subprocess
from pathlib import Path
from types import SimpleNamespace

import imageio_ffmpeg
import mujoco
import numpy as np
from PIL import Image,ImageDraw

from archive import one_joint_original as single
from src.demo import font
from .lab import CATALOG,PROTOCOL,ROOT,archived,dump,new_dir,sha
from .visuals import DT,record

# Each panel explicitly names the condition, policy and controller.
PANELS={
    "V02":("E01","Two-link reference tracking",["fixed"]),
    "V03":("E02","Computed-torque expert",["teacher"]),
    "V04":("E02","Student trained on nominal demonstrations",["nominal_only"]),
    "V05":("E02","Training coverage on the same movement",["nominal_only","perturbed_training"]),
    "V06":("E03","Hidden shoulder weakening",["fixed"]),
    "V07":("E03","Fixed and adaptive shoulder control",["fixed","adaptive"]),
    "V08":("E12","Estimate the gain before using it",["estimate_only","adaptive"]),
    "V09":("E04","Matched fault severities",["70% authority","50% authority","30% authority"]),
    "V10":("E06","External torque pulse",["fixed","adaptive"]),
    "V11":("E23","Different causes, identical observed angles",["weak motor","opposed healthy motor"]),
    "V12":("E07","Friction and false weakness alarms",["estimate_only","adaptive"]),
    "V13":("E19","Compensation with a residual gate",["adaptive","gated"]),
    "V14":("E13","Classical feedback under friction",["pd","adaptive"]),
    "V15":("E18","Ten percent authority at high speed",["fixed","adaptive","pd","oracle"]),
    "V16":("E03","Five controllers at half shoulder torque",["fixed","adaptive","gated","pd","oracle"]),
}


def one_joint(out):
    # Step the archived fixed-control law against its original single-joint MJCF.
    model=mujoco.MjModel.from_xml_string(single.XML)
    data=mujoco.MjData(model)
    rows=[]
    for _ in range(1000):
        t,q,v=data.time,data.qpos[0],data.qvel[0]
        gain=1. if t<single.FAULT_TIME else single.ALPHA_AFTER
        u=np.clip(10*(single.TARGET-q)-3*v,-single.LIMIT,single.LIMIT)
        rows.append((t,q,v,single.TARGET,gain,u))
        data.ctrl[0]=gain*u
        mujoco.mj_step(model,data)
    a=np.asarray(rows)
    np.savetxt(out/"trajectory.csv",a,delimiter=",",header="time_s,q_rad,v_rad_s,target_rad,gain,command_Nm",comments="")
    camera=mujoco.MjvCamera()
    camera.lookat[:]=[.25,.2,0]
    camera.distance=1.4
    camera.azimuth=90
    camera.elevation=-89
    renderer=mujoco.Renderer(model,height=240,width=460)
    writer=imageio_ffmpeg.write_frames(str(out/"movement.mp4"),(460,306),fps=12,macro_block_size=1,codec="libx264")
    writer.send(None)
    try:
        for i,j in enumerate(np.rint(np.arange(60)/12/DT).astype(int)):
            t,q,v,ref,g,u=a[j]
            data.qpos[0]=q
            mujoco.mj_forward(model,data)
            renderer.update_scene(data,camera=camera)
            scene=renderer.scene
            origin=np.array([0.,0.,.045])
            end=origin+.6*np.array([np.cos(ref),np.sin(ref),0])
            geom=scene.geoms[scene.ngeom]
            mujoco.mjv_initGeom(geom,mujoco.mjtGeom.mjGEOM_CAPSULE,np.zeros(3),origin,np.eye(3).ravel(),np.array([.3,1.,.72,1.],np.float32))
            mujoco.mjv_connector(geom,mujoco.mjtGeom.mjGEOM_CAPSULE,.007,origin,end)
            scene.ngeom+=1
            im=Image.new("RGB",(460,306),"#112232")
            im.paste(Image.fromarray(renderer.render()),(0,32))
            d=ImageDraw.Draw(im)
            d.text((9,7),f"V01 | Single-joint fixed control | {t:.2f} s",font=font(15,True))
            d.text((8,280),f"Target 1 rad (green) | q {q:.2f} rad | gain {g:.2f} | u {u:.2f} Nm",font=font(12))
            if i==30:
                im.save(out/"frame.png")
            writer.send(np.asarray(im).tobytes())
    finally:
        writer.close()
        renderer.close()
    dump(out/"manifest.json",dict(experiment="E00",seed=None,backend="mujoco",mujoco=mujoco.__version__,fps=12,frames=60,
        duration_s=5,dt_s=DT,event_s=single.FAULT_TIME,controller="fixed",checkpoint=None,model_source="archive/one_joint_original.py",
        code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        model_source_sha256=sha(ROOT/"archive/one_joint_original.py"),files={name:sha(out/name) for name in ("movement.mp4","frame.png","trajectory.csv")}))


def build(video,out):
    if video=="V01":
        return one_joint(out)
    ex,title,panels=PANELS[video]
    seed=101
    model_hash=PROTOCOL["checkpoint_sha256"]
    traces,sources={},{}
    for label in panels:
        case=CATALOG[ex]["condition"]
        mode=label
        checkpoint=model_hash
        source=f"results_locked/trials/{case}.npz"
        if label in ("weak motor","opposed healthy motor","70% authority","50% authority","30% authority"):
            case={"weak motor":"loss50","opposed healthy motor":"mimic_loss","70% authority":"loss30","50% authority":"loss50","30% authority":"loss70"}[label]
            mode="estimate_only" if video=="V11" else "adaptive"
            source=f"results_locked/trials/{case}.npz"
        if label in ("nominal_only","perturbed_training"):
            from src.learn import load_policy
            from src.challenge import simulate
            path=ROOT/("results_diagnostics/policy.pt" if label=="nominal_only" else PROTOCOL["checkpoint"])
            mode="fixed"
            checkpoint=sha(path)
            a=simulate(load_policy(path),mode,PROTOCOL["conditions"][case],seed,PROTOCOL)
            source="raw.npz"
        elif video=="V16":
            source="evidence/vscode-E03/traces.npz"
            a=archived(ex,[mode],seed,ROOT/"evidence/vscode-E03")[mode]
        else:
            with np.load(ROOT/source,allow_pickle=False) as bundle:
                a=bundle[f"{mode}_{seed}"].astype(float)
        traces[label]=a
        sources[label]=dict(condition=case,controller=mode,trace_source=source,checkpoint_sha256=checkpoint if mode not in ("teacher","pd") else None)
    if video in ("V04","V05"):
        np.savez_compressed(out/"raw.npz",**traces)
    args=SimpleNamespace(format="mp4",speed=1.,fps=12,size=(368,224),camera="close",seed=seed)
    record(ex,traces,args,out,sources=sources,title=title)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("videos",nargs="+",choices=["V01",*PANELS])
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    for video in a.videos:
        build(video,new_dir(a.out/video,video))
        print(video,flush=True)


if __name__=="__main__":
    main()
