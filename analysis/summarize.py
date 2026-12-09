#!/usr/bin/env python3
"""Emit markdown summary tables (data/processed/summary.md) from results.csv."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = PROC / "summary.md"

PREDICTORS = ["local", "bimode", "bimode_loop", "tournament", "tage", "ltage"]
WORKLOADS = [
    "branchmix_random", "branchmix_biased", "branchmix_pattern",
    "branchmix_phase", "loop_fixed", "loop_short", "loop_variable",
    "loop_indep", "loop_deep", "coremark", "ptrchase",
]


def load():
    with open(PROC / "results.csv") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            if k not in ("suite", "run_id", "workload", "family", "predictor"):
                try:
                    r[k] = float(v)
                except (TypeError, ValueError):
                    r[k] = None
    return rows


def table(rows, suite, key, fmt="{:.2f}", preds=PREDICTORS,
          workloads=WORKLOADS):
    lines = ["| workload | " + " | ".join(preds) + " |",
             "|---|" + "---|" * len(preds)]
    for w in workloads:
        cells = []
        for p in preds:
            m = [r for r in rows if r["suite"] == suite
                 and r["workload"] == w and r["predictor"] == p]
            cells.append(fmt.format(m[0][key]) if m and m[0][key] is not None
                       else "–")
        lines.append(f"| {w} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    rows = load()
    out = ["# Processed results summary", ""]
    out += ["## Main suite MPKI", "", table(rows, "main", "mpki"), ""]
    out += ["## Main suite IPC", "", table(rows, "main", "ipc", "{:.3f}"), ""]
    out += ["## Main suite accuracy", "",
            table(rows, "main", "cond_accuracy", "{:.4f}"), ""]
    out += ["## Main suite squashed insts / kinst", "",
            table(rows, "main", "squashed_insts_per_kinst"), ""]
    out += ["## Storage (bits)", ""]
    seen = {}
    for r in rows:
        if r["suite"] == "main":
            seen[r["predictor"]] = r["pred_storage_bits"]
    for p in PREDICTORS:
        if p in seen:
            out.append(f"- {p}: {seen[p]:,.0f} bits "
                       f"({seen[p] / 8 / 1024:.2f} KiB)")
    out.append("")
    # bimode_loop delta vs bimode
    out += ["## BiMode+Loop vs BiMode (main suite)", "",
            "| workload | MPKI bimode | MPKI +Loop | Δ% | IPC Δ% |",
            "|---|---|---|---|---|"]
    for w in WORKLOADS:
        b = [r for r in rows if r["suite"] == "main" and r["workload"] == w
             and r["predictor"] == "bimode"]
        l = [r for r in rows if r["suite"] == "main" and r["workload"] == w
             and r["predictor"] == "bimode_loop"]
        if b and l:
            dm = 100 * (l[0]["mpki"] - b[0]["mpki"]) / b[0]["mpki"]
            di = 100 * (l[0]["ipc"] - b[0]["ipc"]) / b[0]["ipc"]
            out.append(f"| {w} | {b[0]['mpki']:.2f} | {l[0]['mpki']:.2f} "
                       f"| {dm:+.1f}% | {di:+.1f}% |")
    out.append("")
    OUT.write_text("\n".join(out))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()