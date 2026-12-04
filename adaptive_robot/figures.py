"""Generate physical diagnostics per locked condition and retain exact source hashes."""
import argparse
from pathlib import Path

from .lab import CATALOG,ROOT,archived,dump,new_dir,sha
from .visuals import plot


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    root=new_dir(a.out,"figures")
    seen=set()
    for ex,case in CATALOG.items():
        c=case["condition"]
        if c in seen:
            continue
        seen.add(c)
        dest=new_dir(root/c,c)
        modes=["fixed","adaptive","gated","pd","oracle"]
        traces=archived(ex,modes,101)
        plot(ex,traces,dest,101)
        archive=ROOT/"results_locked/trials"/(c+".npz")
        dump(dest/"source.json",dict(experiment=ex,condition=c,seed=101,controllers=modes,
             source=archive.relative_to(ROOT).as_posix(),source_sha256=sha(archive),
             files={f.name:sha(f) for f in dest.iterdir()}))


if __name__=="__main__":
    main()
