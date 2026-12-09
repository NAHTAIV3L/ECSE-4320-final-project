#!/usr/bin/env python3
"""Run a gem5 experiment suite.

Raw ``stats.txt`` files are gzip-compressed into
``data/raw/<suite>/<run_id>.stats.txt.gz`` and a ``manifest.json`` records the
exact command line and parameters for every run.

Example:
    python3 scripts/run_experiments.py --suite main --jobs 8
    python3 scripts/run_experiments.py --suite all --jobs 8 --force
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import gzip
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEM5_ROOT = Path(os.environ.get("GEM5_ROOT", Path.home() / "opt" / "gem5"))
GEM5 = GEM5_ROOT / "build" / "ALL" / "gem5.opt"
CONFIG = ROOT / "configs" / "bp_se.py"
RAW = ROOT / "data" / "raw"
TMP = ROOT / "data" / "tmp"


def build_cmd(spec, outdir):
    cmd = [
        str(GEM5),
        "-d",
        str(outdir),
        str(CONFIG),
        f"--predictor={spec['predictor']}",
        f"--binary={ROOT / spec['binary']}",
        f"--options={spec['options']}",
        f"--bp-scale={spec['bp_scale']:g}",
        f"--loop-scale={spec['loop_scale']:g}",
        f"--width={spec['width']}",
        f"--rob={spec['rob']}",
    ]
    return cmd


def run_one(spec, force=False, timeout=1800):
    rid = experiments.run_id(spec)
    out = RAW / spec["_suite"]
    out.mkdir(parents=True, exist_ok=True)
    stats_gz = out / f"{rid}.stats.txt.gz"
    meta_path = out / f"{rid}.json"

    if stats_gz.exists() and meta_path.exists() and not force:
        try:
            prev = json.loads(meta_path.read_text())
        except (OSError, ValueError):
            prev = {}
        if prev.get("status") == "ok":
            return {"run_id": rid, "status": "skipped"}

    tmpdir = TMP / spec["_suite"] / rid
    if tmpdir.exists():
        shutil.rmtree(tmpdir)
    tmpdir.mkdir(parents=True, exist_ok=True)

    cmd = build_cmd(spec, tmpdir)
    started = time.time()
    try:
        with open(tmpdir / "stdout.log", "wb") as fout, \
                open(tmpdir / "stderr.log", "wb") as ferr:
            proc = subprocess.run(cmd, stdout=fout, stderr=ferr,
                                  timeout=timeout)
        elapsed = time.time() - started
        stats = tmpdir / "stats.txt"
        status = "ok" if proc.returncode == 0 and stats.exists() else "failed"
        if stats.exists():
            with open(stats, "rb") as src, gzip.open(stats_gz, "wb") as dst:
                shutil.copyfileobj(src, dst)
        meta = {
            "run_id": rid,
            "suite": spec["_suite"],
            "status": status,
            "returncode": proc.returncode,
            "elapsed_s": round(elapsed, 2),
            "cmd": [str(c) for c in cmd],
            "spec": {k: v for k, v in spec.items() if not k.startswith("_")},
        }
        meta_path.write_text(json.dumps(meta, indent=2) + "\n")
        if status != "ok":
            # Keep failure logs for debugging.
            shutil.copy2(tmpdir / "stderr.log",
                         out / f"{rid}.stderr.log")
        return {"run_id": rid, "status": status, "elapsed_s": elapsed}
    except subprocess.TimeoutExpired:
        meta = {
            "run_id": rid,
            "suite": spec["_suite"],
            "status": "timeout",
            "timeout_s": timeout,
            "cmd": [str(c) for c in cmd],
            "spec": {k: v for k, v in spec.items() if not k.startswith("_")},
        }
        meta_path.write_text(json.dumps(meta, indent=2) + "\n")
        return {"run_id": rid, "status": "timeout"}
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", default="main",
                        choices=list(experiments.SUITES) + ["all"])
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args()

    if not GEM5.exists():
        sys.exit(f"gem5 not found at {GEM5}; set GEM5_ROOT")

    suites = (list(experiments.SUITES) if args.suite == "all"
              else [args.suite])
    for suite in suites:
        specs = experiments.SUITES[suite]()
        for spec in specs:
            spec["_suite"] = suite
        print(f"[{suite}] {len(specs)} runs with {args.jobs} jobs", flush=True)
        t0 = time.time()
        results = []
        with cf.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = {
                pool.submit(run_one, spec, args.force, args.timeout): spec
                for spec in specs
            }
            done = 0
            for fut in cf.as_completed(futures):
                res = fut.result()
                done += 1
                if res["status"] not in ("ok", "skipped"):
                    print(f"  [{done}/{len(specs)}] {res['run_id']}: "
                          f"{res['status']}", flush=True)
                elif res["status"] == "ok":
                    print(f"  [{done}/{len(specs)}] {res['run_id']}: "
                          f"{res['elapsed_s']:.1f}s", flush=True)
                results.append(res)
        ok = sum(r["status"] == "ok" for r in results)
        skipped = sum(r["status"] == "skipped" for r in results)
        bad = [r for r in results if r["status"] not in ("ok", "skipped")]
        print(f"[{suite}] done: {ok} run, {skipped} skipped, "
              f"{len(bad)} failed in {time.time() - t0:.1f}s", flush=True)
        if bad:
            for r in bad:
                print(f"  FAILED {r['run_id']}: {r['status']}", flush=True)
            sys.exit(1)


if __name__ == "__main__":
    main()
