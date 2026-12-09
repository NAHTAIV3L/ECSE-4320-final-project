#!/usr/bin/env python3
"""Parse raw gem5 stats into a single CSV/JSON table.

Reads ``data/raw/<suite>/<run_id>.stats.txt.gz`` and writes
``data/processed/results.csv`` (one row per run) plus a JSON copy.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import predictor_storage  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"

STAT_RE = re.compile(r"^(\S+)\s+([-0-9.eE+]+)\s")

# Stat name -> output column.  Only stats that are useful for the report are
# kept; the complete raw stats remain in data/raw.
WANTED = {
    "simInsts": "sim_insts",
    "simTicks": "sim_ticks",
    "simSeconds": "sim_seconds",
    "system.cpu.numCycles": "num_cycles",
    "system.cpu.ipc": "ipc",
    "system.cpu.branchPred.condPredicted": "cond_predicted",
    "system.cpu.branchPred.condPredictedTaken": "cond_predicted_taken",
    "system.cpu.branchPred.condIncorrect": "cond_incorrect",
    "system.cpu.branchPred.lookups_0::total": "bp_lookups",
    "system.cpu.branchPred.BTBLookups": "btb_lookups",
    "system.cpu.branchPred.BTBHits": "btb_hits",
    "system.cpu.branchPred.squashes_0::total": "squashed_branches",
    "system.cpu.squashedInstsExamined": "squashed_insts_examined",
    "system.cpu.squashedInstsIssued": "squashed_insts_issued",
    "system.cpu.numSquashedInsts": "squashed_insts_skipped",
    "system.cpu.icache.overallMissRate::total": "icache_miss_rate",
    "system.cpu.dcache.overallMissRate::total": "dcache_miss_rate",
    "system.l2cache.overallMissRate::total": "l2_miss_rate",
    "system.cpu.branchPred.conditionalBranchPred.loopExitPredicted":
        "loop_exit_predicted",
    "system.cpu.branchPred.conditionalBranchPred.loopExitCorrect":
        "loop_exit_correct",
    "system.cpu.branchPred.conditionalBranchPred.loopExitWrong":
        "loop_exit_wrong",
}


def parse_stats(path):
    values = {}
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", errors="replace") as f:
        for line in f:
            m = STAT_RE.match(line)
            if m:
                name, val = m.group(1), m.group(2)
                if name in WANTED:
                    try:
                        values[name] = float(val)
                    except ValueError:
                        pass
    return values


def storage_for(spec):
    return predictor_storage.predictor_storage_bits(
        spec["predictor"], spec["bp_scale"], spec["loop_scale"]
    )


def main():
    PROC.mkdir(parents=True, exist_ok=True)
    rows = []
    for suite_dir in sorted(RAW.glob("*")):
        if not suite_dir.is_dir():
            continue
        for meta_path in sorted(suite_dir.glob("*.json")):
            meta = json.loads(meta_path.read_text())
            if meta.get("status") != "ok":
                continue
            stats_path = suite_dir / f"{meta['run_id']}.stats.txt.gz"
            if not stats_path.exists():
                continue
            vals = parse_stats(stats_path)
            spec = meta["spec"]
            row = {
                "suite": meta["suite"],
                "run_id": meta["run_id"],
                "workload": spec["workload"],
                "family": spec["family"],
                "predictor": spec["predictor"],
                "bp_scale": spec["bp_scale"],
                "loop_scale": spec["loop_scale"],
                "width": spec["width"],
                "rob": spec["rob"],
                "elapsed_s": meta.get("elapsed_s", ""),
            }
            for name, col in WANTED.items():
                row[col] = vals.get(name, "")
            inst = vals.get("simInsts", 0.0)
            cyc = vals.get("system.cpu.numCycles", 0.0)
            pred = vals.get("system.cpu.branchPred.condPredicted", 0.0)
            inc = vals.get("system.cpu.branchPred.condIncorrect", 0.0)
            bc = vals.get("system.cpu.branchPred.BTBLookups", 0.0)
            bh = vals.get("system.cpu.branchPred.BTBHits", 0.0)
            lep = vals.get("system.cpu.branchPred.conditionalBranchPred."
                           "loopExitPredicted", 0.0)
            lec = vals.get("system.cpu.branchPred.conditionalBranchPred."
                           "loopExitCorrect", 0.0)
            row["cpi"] = cyc / inst if inst else ""
            row["mpki"] = 1000.0 * inc / inst if inst else ""
            row["cond_accuracy"] = 1.0 - inc / pred if pred else ""
            row["btb_hit_rate"] = bh / bc if bc else ""
            row["squashed_insts_per_kinst"] = (
                1000.0 * vals.get("system.cpu.squashedInstsExamined", 0.0)
                / inst if inst else ""
            )
            row["loop_exit_precision"] = lec / lep if lep else ""
            row["pred_storage_bits"] = storage_for(spec)
            rows.append(row)

    if not rows:
        sys.exit("no successful runs found; run scripts/run_experiments.py")

    rows.sort(key=lambda r: (r["suite"], r["workload"], r["predictor"],
                             r["bp_scale"], r["loop_scale"], r["width"],
                             r["rob"]))
    cols = list(rows[0].keys())
    with open(PROC / "results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(rows)
    (PROC / "results.json").write_text(json.dumps(rows, indent=1) + "\n")
    print(f"wrote {len(rows)} rows to {PROC / 'results.csv'}")


if __name__ == "__main__":
    main()
