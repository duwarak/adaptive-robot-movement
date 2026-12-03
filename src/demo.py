"""Replay paired MuJoCo joint states through the native renderer with a reference overlay."""
import argparse
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import mujoco
import numpy as np
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

from .challenge import ROOT


def font(size, bold=False):
    prop = font_manager.FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")
    return ImageFont.truetype(font_manager.findfont(prop),size)


def render_pose(renderer, model, data, row):
    data.qpos[:] = row[1:3]
    mujoco.mj_forward(model,data)
    renderer.update_scene(data,camera="overview")
    scene = renderer.scene
    angles = np.cumsum(row[3:5])
    origin = np.array([0.,0.,.044])
    for angle,length in zip(angles,(.6,.45)):
        end = origin + length*np.array([np.cos(angle),np.sin(angle),0.])
        geom = scene.geoms[scene.ngeom]
        mujoco.mjv_initGeom(geom,mujoco.mjtGeom.mjGEOM_CAPSULE,np.zeros(3),origin,
                            np.eye(3).ravel(),np.array([.3,1.,.72,1.],np.float32))
        mujoco.mjv_connector(geom,mujoco.mjtGeom.mjGEOM_CAPSULE,.008,origin,end)
        scene.ngeom += 1
        origin = end
    return Image.fromarray(renderer.render())


def render(trials,out):
    cfg = json.loads((trials/"run.json").read_text())["protocol"]
    out.mkdir(parents=True,exist_ok=True)
    with np.load(trials/"trials/loss50.npz") as archive:
        fixed,adaptive = archive["fixed_101"],archive["adaptive_101"]
    model = mujoco.MjModel.from_xml_path(str(ROOT/"model/two_link.xml"))
    model.cam_pos[0] = [.52,0,1.85]
    data = mujoco.MjData(model)
    title,head,body = font(21,True),font(16,True),font(14)
    frames = []
    with mujoco.Renderer(model,height=216,width=388) as renderer:
        for j in np.rint(np.arange(90)*200/15).astype(int):
            frame = Image.new("RGB",(832,414),"#101c2b")
            draw = ImageDraw.Draw(frame)
            draw.text((18,12),"When shoulder torque drops by half",font=title,fill="white")
            after = fixed[j,0] >= cfg["event_s"]-1e-6
            state = "FAULT ACTIVE" if after else "HEALTHY"
            draw.text((18,44),f"MuJoCo   /   seed 101   /   {fixed[j,0]:.2f} s   /   {state}",font=body,
                      fill="#ffc276" if after else "#cfdee9")
            for col,(trace,label) in enumerate(((fixed,"Fixed policy"),(adaptive,"Adaptive policy"))):
                row = trace[j]
                x = 18 + col*406
                draw.text((x,75),label,font=head,fill="white")
                frame.paste(render_pose(renderer,model,data,row),(x,101))
                err = np.sqrt(np.mean((row[1:3]-row[3:5])**2))
                delta = np.max(np.abs(row[9:11]-row[13:15]))
                est = f"{row[7]:.2f}" if col else "off"
                sat = "YES" if np.any(np.abs(row[9:11]) >= 6.5-1e-5) else "no"
                draw.text((x,324),f"Tracking error  {err:.3f} rad     |     Gain estimate  {est}",font=body,fill="white")
                draw.text((x,349),f"Command change  {delta:.2f} Nm     |     Saturated  {sat}",font=body,fill="#cfdee9")
            draw.text((18,385),f"Green line: target    /    Solid links: arm    /    True shoulder gain (evaluation only): {fixed[j,5]:.1f}",font=body,fill="#8df5cb")
            frames.append(frame)
    frames[54].save(out/"mujoco-frame.png")
    frames[0].save(out/"mujoco-comparison.gif",save_all=True,append_images=frames[1:],
                   duration=[70,60,70]*30,loop=0,optimize=True)
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),"-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
         "-s","832x414","-r","15","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(out/"mujoco-comparison.mp4")]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for frame in frames:
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,default=ROOT/"results_locked")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    render(args.run,args.out)
