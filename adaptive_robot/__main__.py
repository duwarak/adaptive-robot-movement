"""Run from the repository root or an editable installation."""
import argparse
import json
import sys
from pathlib import Path

from .lab import CATALOG, DEFAULT_MODES, MODES, ROOT, archived, fresh, new_dir, save_run


from .investigate import SPECIAL

ALL_IDS=sorted(set(CATALOG)|set(SPECIAL))
DEFAULT_COMPARISONS={"E02":["teacher","fixed"],"E12":["fixed","estimate_only","adaptive"],"E13":["pd","teacher","adaptive"],"E14":["fixed","adaptive","oracle"]}


def parser():
    p = argparse.ArgumentParser(description="Adaptive Robot Movement · MuJoCo research lab")
    sub = p.add_subparsers(dest="action",required=True)
    sub.add_parser("list",help="List executable matched movement experiments")
    for action in ("describe","run","compare","explore","visualize","live","record","replay"):
        cmd = sub.add_parser(action)
        choices=ALL_IDS if action in ("describe","run") else CATALOG
        cmd.add_argument("id",choices=choices,nargs="?")
        cmd.add_argument("--experiment",choices=choices)
        if action=="describe":
            continue
        cmd.add_argument("--seed",type=int,default=101)
        cmd.add_argument("--controller",nargs="+",choices=MODES)
        cmd.add_argument("--out",type=Path,help="A new directory; defaults to a timestamped folder in runs/")
        if action in ("run","live"):
            cmd.add_argument("--backend",choices=["mujoco"],default="mujoco")
            cmd.add_argument("--fault-strength",type=float,help="Remaining shoulder effectiveness from 0 to 1")
        else:
            group=cmd.add_mutually_exclusive_group()
            group.add_argument("--source",type=Path,help="Fresh run directory")
            group.add_argument("--fresh",action="store_true")
        if action in ("record","replay","live"):
            cmd.add_argument("--speed",type=float,default=1.)
            cmd.add_argument("--fps",type=int,default=15)
            cmd.add_argument("--size",type=int,nargs=2,default=[368,224],metavar=("WIDTH","HEIGHT"))
            cmd.add_argument("--camera",choices=["overview","close"],default="close")
        if action=="record":
            cmd.add_argument("--headless",action="store_true",help="Use the offscreen renderer (default)")
            cmd.add_argument("--format",choices=["mp4","gif","png"],default="mp4")
        if action in ("explore","visualize"):
            cmd.add_argument("--show",action="store_true")
    bench=sub.add_parser("benchmark")
    bench.add_argument("--suite",choices=["locked-v1"],default="locked-v1")
    bench.add_argument("--out",type=Path,required=True)
    verify=sub.add_parser("verify")
    verify.add_argument("--report",type=Path,required=True)
    training=sub.add_parser("train")
    training.add_argument("--method",choices=["behavioral-cloning","dagger"],default="behavioral-cloning")
    training.add_argument("--seed",type=int,default=11)
    training.add_argument("--out",type=Path)
    return p


def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8","utf8"):
        sys.stdout.reconfigure(encoding="utf-8")
    p=parser()
    a=p.parse_args()
    if a.action=="list":
        for key in ALL_IDS:
            print(key,SPECIAL[key] if key in SPECIAL else CATALOG[key]["question"])
        return
    if a.action=="benchmark":
        from src.challenge import run
        run(a.out)
        return
    if a.action=="verify":
        from src.verify import verify_checkout
        verify_checkout(a.report)
        return
    if a.action=="train":
        from adaptive_robot.learning import train_method
        train_method(a.method,a.seed,new_dir(a.out,a.method))
        return
    if a.id and a.experiment and a.id!=a.experiment:
        p.error("Choose one experiment ID")
    ex=a.experiment or a.id or "E03"
    if a.action=="describe":
        print((ROOT/"experiments"/ex/"README.md").read_text(encoding="utf-8"))
        return
    if a.action=="run" and ex in SPECIAL:
        from .investigate import run
        if a.controller or a.fault_strength is not None:
            p.error("This investigation defines its own paired conditions and controllers")
        if a.out is None:
            from datetime import datetime,timezone
            a.out=ROOT/"runs"/(ex+"-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        run(ex,a.out,a.seed)
        return
    modes=a.controller or (["adaptive"] if a.action in ("live","replay") else DEFAULT_COMPARISONS.get(ex,DEFAULT_MODES))
    if len(set(modes))!=len(modes):
        p.error("Each controller must be selected only once")
    if a.action in ("live","replay") and len(modes)!=1:
        p.error("The native viewer accepts one controller; use record for a synchronized comparison")
    try:
        if a.action in ("run","live"):
            if a.action=="live":
                from .visuals import native
                traces=native(ex,modes[0],a,fresh_simulation=True)
            else:
                traces=fresh(ex,modes,a.seed,a.fault_strength)
            save_run(new_dir(a.out,ex),ex,traces,a.seed,a.fault_strength)
            return
        if a.action=="replay":
            from .visuals import native
            native(ex,modes[0],a,fresh_simulation=False)
            return
        traces=fresh(ex,modes,a.seed) if a.fresh else archived(ex,modes,a.seed,a.source)
        from .visuals import plot, record
        dest=new_dir(a.out,ex+"-"+a.action)
        if a.action=="record":
            record(ex,traces,a,dest)
        else:
            save_run(dest,ex,traces,a.seed)
            if not a.fresh:
                from .lab import dump
                meta=json.loads((dest/"run.json").read_text())
                meta["run_origin"]="analysis of recorded traces"
                if a.source:
                    original=json.loads((a.source/"run.json").read_text())
                    meta["condition"]=original["condition"]
                    meta["source_run"]=str(a.source)
                dump(dest/"run.json",meta)
            plot(ex,traces,dest,a.seed,getattr(a,"show",False))
    except (ValueError,FileExistsError,FileNotFoundError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
