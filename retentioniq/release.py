"""Offline build and preflight for RetentionIQ. Never rebuild in a web request."""
import argparse
import json
import os
from pathlib import Path

from .dashboard_data import DATA, ROOT, build_cube
from .validation import require


def build(root):
    from .generate import build as generate
    from .analytics import publish
    from .train import run as train
    from .decisions import run as decisions

    root.mkdir(parents=True,exist_ok=False)
    generate(root)
    publish(output=root/"analytics",source=root/"synthetic.sqlite")
    fingerprints=train(root)
    decisions(root,root/"decisions")
    build_cube(root)
    return fingerprints["pipeline.skops"]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",action="store_true",help="Create a fresh output directory")
    parser.add_argument("--root",type=Path,default=DATA)
    args=parser.parse_args()
    root=(ROOT/args.root).resolve()
    if args.build:
        require(not root.exists(),"Use a new release directory. Existing releases are never overwritten.")
        trusted=build(root)
    else:
        trusted=os.environ.get("RETENTIONIQ_MODEL_SHA256",
            "254d9e31f805805021e2dffa4573369289873a22c1126346e25913d3addd128f")
    from .audit import verify
    result=verify(root,trusted)
    print(json.dumps(result,indent=2))
    if args.build:
        from .manifest import write_manifest
        print("RETENTIONIQ_DATA="+str(root))
        print("RETENTIONIQ_MODEL_SHA256="+trusted)
        print("RETENTIONIQ_MANIFEST_SHA256="+write_manifest(root))


if __name__=="__main__":
    main()
