#!/usr/bin/env python3
"""Generate all report figures from data/processed/results.csv.

Usage (inside the project venv):
    python analysis/plot.py
Writes PNG figures into figures/.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"

PREDICTORS = ["local", "bimode", "bimode_loop", "tournament", "tage", "ltage"]
COLORS = {
    "local": "#999999",
    "bimode": "#1f77b4",
    "bimode_loop": "#d62728",
    "tournament": "#2ca02c",
    "tage": "#9467bd",
    "ltage": "#8c564b",
}
LABELS = {
    "local": "Local",
    "bimode": "BiMode",
    "bimode_loop": "BiMode+Loop (ours)",
    "tournament": "Tournament",
    "tage": "TAGE",
    "ltage": "LTAGE",
}

WORKLOAD_ORDER = [
    "branchmix_random", "branchmix_biased", "branchmix_pattern",
    "branchmix_phase", "loop_fixed", "loop_short", "loop_variable",
    "loop_indep", "loop_deep", "coremark", "ptrchase",
]
WORKLOAD_LABELS = {
    "branchmix_random": "rand", "branchmix_biased": "bias",
    "branchmix_pattern": "pattern", "branchmix_phase": "phase",
    "loop_fixed": "loop64", "loop_short": "loop4",
    "loop_variable": "loopvar", "loop_indep": "loopindep",
    "loop_deep": "loopdeep", "coremark": "coremark", "ptrchase": "ptrchase",
}


def load():
    rows = []
    with open(PROC / "results.csv") as f:
        for row in csv.DictReader(f):
            for k, v in row.items():
                if k not in ("suite", "run_id", "workload", "family",
                             "predictor"):
                    try:
                        row[k] = float(v)
                    except (TypeError, ValueError):
                        row[k] = None
            rows.append(row)
    return rows


def suite(rows, name):
    return [r for r in rows if r["suite"] == name]


def grouped_bar(rows, key, ylabel, fname, title, log=False,
                workloads=None, predictors=PREDICTORS, figsize=(11, 4.5)):
    workloads = workloads or [w for w in WORKLOAD_ORDER
                              if any(r["workload"] == w for r in rows)]
    preds = [p for p in predictors if any(r["predictor"] == p for r in rows)]
    fig, ax = plt.subplots(figsize=figsize)
    n, m = len(workloads), len(preds)
    width = 0.8 / m
    xs = range(n)
    for j, p in enumerate(preds):
        vals = []
        for w in workloads:
            match = [r for r in rows if r["workload"] == w
                     and r["predictor"] == p]
            vals.append(match[0][key] if match else 0)
        bars = ax.bar([x + j * width for x in xs], vals, width,
                      label=LABELS.get(p, p), color=COLORS.get(p))
        ax.bar_label(bars, fmt="%.2f", fontsize=6, rotation=90,
                     padding=1)
    ax.set_xticks([x + 0.8 / 2 - width / 2 for x in xs])
    ax.set_xticklabels([WORKLOAD_LABELS.get(w, w) for w in workloads])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    vals = [p.get_height() for p in ax.patches]
    if log:
        ax.set_yscale("log")
        ax.set_ylim(top=max(vals) * 1.6)
    else:
        ax.set_ylim(0, max(vals) * 1.18)
    ax.legend(fontsize=8, ncol=3)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / fname, dpi=160)
    plt.close(fig)


def size_sweep(rows):
    """MPKI vs bp_scale, small multiples per workload."""
    s = suite(rows, "size")
    workloads = sorted({r["workload"] for r in s})
    preds = ["bimode", "bimode_loop", "tournament", "tage"]
    fig, axes = plt.subplots(1, len(workloads), figsize=(3.4 * len(workloads), 3.2),
                             sharey=False)
    for ax, wl in zip(axes, workloads):
        for p in preds:
            pts = sorted((r["bp_scale"], r["mpki"]) for r in s
                         if r["workload"] == wl and r["predictor"] == p)
            ax.plot([x for x, _ in pts], [y for _, y in pts], "o-",
                    label=LABELS[p], color=COLORS[p], ms=4)
        ax.set_title(WORKLOAD_LABELS.get(wl, wl), fontsize=9)
        ax.set_xlabel("bp-scale (table size factor)", fontsize=8)
        ax.grid(alpha=0.3)
        ax.tick_params(labelsize=8)
    axes[0].set_ylabel("MPKI")
    axes[0].legend(fontsize=7)
    fig.suptitle("Predictor size sweep: MPKI vs table size", y=1.02)
    fig.tight_layout()
    fig.savefig(FIG / "size_sweep.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def loop_size(rows):
    s = suite(rows, "loop_size")
    workloads = sorted({r["workload"] for r in s})
    fig, ax = plt.subplots(figsize=(5, 3.6))
    for wl in workloads:
        pts = sorted((r["loop_scale"], r["mpki"]) for r in s
                     if r["workload"] == wl)
        ax.plot([x for x, _ in pts], [y for _, y in pts], "o-",
                label=WORKLOAD_LABELS.get(wl, wl))
    ax.set_xscale("log", base=2)
    ax.set_xticks([0.25, 1, 4, 16], ["1/4", "1x", "4x", "16x"])
    ax.set_xlabel("loop-exit table size (x128 entries)")
    ax.set_ylabel("MPKI")
    ax.set_title("BiMode+Loop: MPKI vs loop-exit table size")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "loop_size.png", dpi=160)
    plt.close(fig)


def cpu_sensitivity(rows):
    s = suite(rows, "cpu")
    workloads = sorted({r["workload"] for r in s})
    preds = ["bimode", "bimode_loop", "tage"]
    fig, axes = plt.subplots(1, len(workloads), figsize=(4.2 * len(workloads), 3.4))
    for ax, wl in zip(axes, workloads):
        pts = sorted(s, key=lambda r: (r["width"], r["rob"], r["predictor"]))
        cfgs = sorted({(r["width"], r["rob"]) for r in s if r["workload"] == wl})
        for p in preds:
            xs, ys = [], []
            for c in cfgs:
                m = [r for r in s if r["workload"] == wl
                     and r["predictor"] == p and (r["width"], r["rob"]) == c]
                if m:
                    xs.append(c)
                    ys.append(m[0]["ipc"])
            ax.plot(range(len(xs)), ys, "o-", label=LABELS[p], color=COLORS[p])
        ax.set_xticks(range(len(cfgs)),
                      [f"w{w}/r{r}" for w, r in cfgs], fontsize=7, rotation=20)
        ax.set_title(WORKLOAD_LABELS.get(wl, wl), fontsize=9)
        ax.set_ylabel("IPC")
        ax.grid(alpha=0.3)
        ax.tick_params(labelsize=8)
    axes[0].legend(fontsize=7)
    fig.suptitle("CPU width / ROB sensitivity", y=1.02)
    fig.tight_layout()
    fig.savefig(FIG / "cpu_sensitivity.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def storage_scatter(rows):
    m = suite(rows, "main")
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    for p in PREDICTORS:
        pts = [r for r in m if r["predictor"] == p and r["pred_storage_bits"]]
        ax.scatter([r["pred_storage_bits"] for r in pts],
                   [r["mpki"] for r in pts], s=18, alpha=0.65,
                   label=LABELS[p], color=COLORS[p])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("predictor storage (bits, log scale)")
    ax.set_ylabel("MPKI (log scale)")
    ax.set_title("Storage vs MPKI (main suite)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "storage_vs_mpki.png", dpi=160)
    plt.close(fig)


def loopexit_stats(rows):
    """Loop-exit override counts and precision for bimode_loop runs."""
    m = [r for r in suite(rows, "main") if r["predictor"] == "bimode_loop"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    ax = axes[0]
    ws = [r["workload"] for r in m]
    ax.bar(range(len(m)), [r["loop_exit_predicted"] or 0 for r in m],
           color=COLORS["bimode_loop"], alpha=0.8)
    ax.set_xticks(range(len(m)),
                  [WORKLOAD_LABELS.get(w, w) for w in ws], rotation=45,
                  ha="right", fontsize=7)
    ax.set_ylabel("loop-exit overrides")
    ax.set_title("Overrides by BiMode base predictor")
    ax.grid(axis="y", alpha=0.3)
    ax = axes[1]
    ax.bar(range(len(m)),
           [(r["loop_exit_precision"] or 0) for r in m],
           color=COLORS["bimode_loop"], alpha=0.8)
    ax.set_xticks(range(len(m)),
                  [WORKLOAD_LABELS.get(w, w) for w in ws], rotation=45,
                  ha="right", fontsize=7)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("precision")
    ax.set_title("Fraction of overrides that were correct")
    ax.grid(axis="y", alpha=0.3)
    fig.suptitle("BiMode+Loop loop-exit predictor activity", y=1.02)
    fig.tight_layout()
    fig.savefig(FIG / "loopexit_activity.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    rows = load()
    grouped_bar(suite(rows, "main"), "mpki", "MPKI", "main_mpki.png",
                "Main suite: mispredictions per kilo-instruction", log=True)
    grouped_bar(suite(rows, "main"), "ipc", "IPC", "main_ipc.png",
                "Main suite: IPC (4-wide, ROB 192)")
    grouped_bar(suite(rows, "main"), "cond_accuracy", "accuracy",
                "main_accuracy.png", "Main suite: conditional branch accuracy")
    grouped_bar(suite(rows, "main"), "squashed_insts_per_kinst",
                "squashed insts / kinst", "wrongpath.png",
                "Wrong-path effect: squashed instructions per 1000 committed",
                log=True)
    storage_scatter(rows)
    size_sweep(rows)
    loop_size(rows)
    cpu_sensitivity(rows)
    loopexit_stats(rows)
    print("wrote figures:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()