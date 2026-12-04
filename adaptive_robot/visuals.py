"""Inspect aligned simulation states with Matplotlib or the native MuJoCo renderer."""
import hashlib
import math
import subprocess
import time
from contextlib import ExitStack

import imageio_ffmpeg
import mujoco
import numpy as np
from PIL import Image, ImageDraw

from src.challenge import first_sustained
from src.demo import font, render_pose
from .lab import CATALOG, CONFIG, PROTOCOL, ROOT, archived, dump, fresh, sha

ESTIMATORS = {"adaptive", "estimate_only", "gated"}
EVENT = PROTOCOL["event_s"]
DT = PROTOCOL["dt_s"]
LIMIT = PROTOCOL["command_limit_Nm"]


def rms(values):
    return np.sqrt(np.mean(values**2, axis=-1))


def plot(ex, traces, dest, seed, show=False):
    import matplotlib
    if not show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 3, figsize=(14, 9), layout="constrained")
    panels = axes.ravel()
    for mode, a in traces.items():
        t = a[:, 0]
        series = (a[:, 1], a[:, 2], rms(a[:, 1:3]-a[:, 3:5]), a[:, 9], a[:, 19],
                  rms(a[:, 17:19]-a[:, 15:17]), a[:, 7], a[:, 23], a[:, 11])
        for i, y in enumerate(series):
            if (i == 6 and mode not in ESTIMATORS) or (i == 7 and mode != "gated"):
                continue
            panels[i].plot(a[:, 1] if i == 8 else t, y, lw=1.0, label=mode)
    for i in (0, 1, 6):
        panels[i].plot(t, a[:, {0:3, 1:4, 6:5}[i]], "k--", lw=1, label="truth" if i==6 else "reference")
    for i, label in enumerate(("Shoulder angle (rad)", "Elbow angle (rad)", "Joint RMS error (rad)",
            "Issued shoulder torque (N m)", "Motor torque (N m)", "Next-velocity residual (rad/s)",
            "Shoulder effectiveness", "Shoulder gate open (0/1)", "Shoulder velocity (rad/s)")):
        panels[i].set(xlabel="Shoulder angle (rad)" if i==8 else "Simulation time (s)", ylabel=label)
        panels[i].grid(alpha=.18)
        if i != 8:
            panels[i].axvline(EVENT, ls=":", color="0.45")
    for value in (-LIMIT,LIMIT):
        panels[3].axhline(value, ls=":", color="0.6")
    panels[0].legend(fontsize=8,ncol=2)
    fig.suptitle(f"{ex}  |  {CATALOG[ex]['question']}  |  MuJoCo seed {seed}")
    fig.savefig(dest/"diagnostics.png", dpi=150)
    fig.savefig(dest/"diagnostics.pdf")
    if show:
        plt.show()
    plt.close(fig)


def ghost(scene, joints):
    origin = np.array([0.,0.,.044])
    for angle, length in zip(np.cumsum(joints), (.6,.45)):
        end = origin + length*np.array([np.cos(angle),np.sin(angle),0.])
        geom = scene.geoms[scene.ngeom]
        mujoco.mjv_initGeom(geom,mujoco.mjtGeom.mjGEOM_CAPSULE,np.zeros(3),origin,
                            np.eye(3).ravel(),np.array([.3,1.,.72,1.],np.float32))
        mujoco.mjv_connector(geom,mujoco.mjtGeom.mjGEOM_CAPSULE,.008,origin,end)
        scene.ngeom += 1
        origin = end


def timing(args):
    if not 0 < args.fps <= 200 or not np.isfinite(args.speed) or args.speed <= 0:
        raise ValueError("Choose a positive speed and FPS from 1 to 200")
    w,h=args.size
    if not (240 <= w <= 1600 and 160 <= h <= 1000):
        raise ValueError("Panel width must be 240–1600 and height 160–1000 pixels")
    return w,h


def scene(args):
    model = mujoco.MjModel.from_xml_path(str(ROOT/"model/two_link.xml"))
    if args.camera == "close":
        model.cam_pos[0] = [.50,0,1.85]
    model.vis.global_.offwidth=max(model.vis.global_.offwidth,args.size[0])
    model.vis.global_.offheight=max(model.vis.global_.offheight,args.size[1])
    return model,mujoco.MjData(model)


def native(ex, mode, args, *, fresh_simulation):
    from mujoco import viewer
    timing(args)
    model, display = scene(args)
    with viewer.launch_passive(model,display) as window:
        window.cam.type=mujoco.mjtCamera.mjCAMERA_FIXED
        window.cam.fixedcamid=0
        start=time.perf_counter()
        next_frame=0.
        def present(env,row,controller):
            nonlocal next_frame
            t=row[0]
            if t+1e-8 < next_frame or not window.is_running():
                return
            next_frame += args.speed/args.fps
            with window.lock():
                display.qpos[:]=row[1:3]
                display.qvel[:]=row[11:13]
                display.time=t
                mujoco.mj_forward(model,display)
                window.user_scn.ngeom=0
                ghost(window.user_scn,row[3:5])
            estimate=f"{row[7]:.2f}" if mode in ESTIMATORS else "off"
            window.set_texts((None,None,f"{ex}  {mode}  {t:.2f} s",
                f"target: green | error {rms(row[1:3]-row[3:5]):.3f} rad | gain {estimate} | command {row[9]:.2f} Nm"))
            time.sleep(max(0., start+t/args.speed-time.perf_counter()))
            if window.is_running():
                window.sync()
        if fresh_simulation:
            return fresh(ex,[mode],args.seed,args.fault_strength,observer=present)
        traces=fresh(ex,[mode],args.seed) if args.fresh else archived(ex,[mode],args.seed,args.source)
        for row in traces[mode]:
            if not window.is_running():
                break
            present(None,row,mode)
        return traces


def tracking_panel(traces):
    colors=["#96bfff","#6de4a3","#ffb357","#ff82a5","#ceaeff"]
    signals={}
    for (mode,a),color in zip(traces.items(),colors):
        error=rms(a[:,1:3]-a[:,3:5])
        post=np.flatnonzero((a[:,0]>=EVENT)&(error>.08))
        recovered=None
        if len(post):
            start=post[0]
            after=first_sustained(error[start:]<=.08,40)
            if after is not None:
                recovered=a[start+after+39,0]
        signals[mode]=(error,color,recovered)
    return signals


def draw_tracking(draw,x,y,w,h,t,j,signals,title_font,small_font):
    draw.text((x+9,y+2),"Joint tracking error (rad)",font=title_font,fill="white")
    left,right,top,bottom=x+40,x+w-13,y+39,y+h-28
    maximum=max(.10,max(err.max() for err,_,_ in signals.values()))
    def position(i,value):
        return left+(right-left)*i/(len(t)-1),bottom-(bottom-top)*value/maximum
    draw.line((left,top,left,bottom,right,bottom),fill="#85939e")
    draw.text((x+3,top-3),f"{maximum:.2f}",font=small_font,fill="white")
    draw.text((left,bottom+4),"0 s",font=small_font,fill="white")
    draw.text((right-22,bottom+4),"6 s",font=small_font,fill="white")
    event=position(round(EVENT/DT),0)[0]
    draw.line((event,top,event,bottom),fill="#baa07e")
    draw.text((event+2,top),"event",font=small_font,fill="#dbbf99")
    for error,color,_ in signals.values():
        pts=[position(i,error[i]) for i in range(0,j+1,4)]+[position(j,error[j])]
        if len(pts)>1:
            draw.line(pts,fill=color,width=2)
    for k,(mode,(error,color,recovered)) in enumerate(signals.items()):
        status="returned" if recovered is not None and t[j]>=recovered else "above" if error[j]>.08 else "within"
        draw.text((x+8+(k%2)*(w//2),y+h+4+16*(k//2)),f"{mode}: {status}",font=small_font,fill=color)
    draw.text((x+8,y+h+55),"Band: 0.08 rad | return held for 0.20 s",font=small_font,fill="white")


def record(ex,traces,args,dest,*,sources=None,title=None):
    w,h=timing(args)
    modes=list(traces)
    model,data=scene(args)
    columns=min(3,len(modes))
    height=62+math.ceil(len(modes)/columns)*(h+108)+30
    width=columns*w
    width+=width%2
    height+=height%2
    t=next(iter(traces.values()))[:,0]
    for a in traces.values():
        np.testing.assert_array_equal(a[:,0],t)
    indices=np.minimum(len(t)-1,np.rint(np.arange(0,len(t)*DT, args.speed/args.fps)/DT).astype(int))
    if args.format=="png":
        indices=[min(len(t)-1,round((EVENT+.8)/DT))]
    headline,body=font(17,True),font(12)
    chart=tracking_panel(traces) if len(traces)==5 else None
    still_frames=[]
    file=dest/("movement."+args.format)
    with ExitStack() as stack:
        renderer=stack.enter_context(mujoco.Renderer(model,height=h,width=w))
        if args.format=="mp4":
            writer=imageio_ffmpeg.write_frames(str(file),(width,height),fps=args.fps,
                macro_block_size=1,codec="libx264",output_params=["-movflags","+faststart"])
            writer.send(None)
            stack.callback(writer.close)
        for frame_idx,j in enumerate(indices):
            image=Image.new("RGB",(width,height),"#112232")
            draw=ImageDraw.Draw(image)
            draw.text((10,6),title or f"{ex} | {CATALOG[ex]['condition']}",font=headline,fill="white")
            draw.text((10,31),f"MuJoCo | seed {args.seed} | {t[j]:.2f} s | {'post-event' if t[j]>=EVENT else 'pre-event'}",font=body,fill="#f5cf93")
            for k,(mode,trace) in enumerate(traces.items()):
                row=trace[j]
                x=k%columns*w
                y=61+k//columns*(h+108)
                draw.text((x+8,y),mode.replace("_"," "),font=headline,fill="white")
                image.paste(render_pose(renderer,model,data,row),(x,y+25))
                controller=mode if not sources else sources[mode]["controller"]
                estimate=f"{row[7]:.2f}" if controller in ESTIMATORS else "off"
                sat="yes" if np.max(abs(row[9:11]))>=LIMIT-1e-5 else "no"
                readings=[f"Joint RMS {rms(row[1:3]-row[3:5]):.3f} rad | saturated {sat}",
                    f"Shoulder gain: true {row[5]:.2f} | estimate {estimate}",
                    f"Command {row[9]:+.2f} | motor {row[19]:+.2f} N m",
                    f"Velocity residual {rms(row[17:19]-row[15:17]):.3f} rad/s"]
                for line,s in enumerate(readings):
                    draw.text((x+8,y+h+27+16*line),s,font=body,fill="#d0e5ed")
            if chart:
                draw_tracking(draw,2*w,61+h+108,w,h,t,j,chart,headline,body)
            draw.text((8,height-22),"Green = target | Solid links = simulated arm",font=body,fill="#83edbc")
            if frame_idx==len(indices)//2:
                image.save(dest/"frame.png")
            if args.format=="mp4":
                writer.send(np.asarray(image).tobytes())
            elif args.format=="png":
                image.save(file)
            else:
                still_frames.append(image)
        if still_frames:
            durations=[round(100*(i+1)/args.fps)*10-round(100*i/args.fps)*10 for i in range(len(still_frames))]
            still_frames[0].save(file,save_all=True,append_images=still_frames[1:],duration=durations,loop=0)
    if sources is None:
        source=args.source if getattr(args,"source",None) else None
        if source:
            from json import loads
            run=loads((source/"run.json").read_text())
            if sha(source/"traces.npz")!=run["trace_sha256"]:
                raise ValueError("Trace hash mismatch")
        sources={m:dict(controller=m,condition=CATALOG[ex]["condition"],
            trace_source=str(source/"traces.npz") if source else ("fresh" if args.fresh else f"results_locked/trials/{CATALOG[ex]['condition']}.npz"),
            checkpoint_sha256=PROTOCOL["checkpoint_sha256"]) for m in modes}
    for mode,a in traces.items():
        sources[mode]["array_sha256_float64"]=hashlib.sha256(np.ascontiguousarray(a,dtype="<f8").tobytes()).hexdigest()
    dump(dest/"manifest.json",dict(experiment=ex,seed=args.seed,frames=len(indices),fps=args.fps,
        camera=args.camera,size_px=[width,height],playback_speed=args.speed,source_dt_s=DT,event_s=EVENT,
        source_duration_s=len(t)*DT,panels=sources,model_sha256=sha(ROOT/"model/two_link.xml"),
        config_sha256=sha(CONFIG),mujoco=mujoco.__version__,
        code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        files={p.name:sha(p) for p in (file,dest/"frame.png")}))
