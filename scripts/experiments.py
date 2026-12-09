"""Experiment matrix definitions for the gem5 branch-prediction study.

Each suite is a list of run specifications.  A run specification is a dict of
``gem5`` configuration arguments plus the workload to execute.  The runner and
collector both import this module so that the raw data and the processed CSV
stay in sync.
"""

from __future__ import annotations

# Workloads -----------------------------------------------------------------
#
# ``binary`` is relative to the project root.  The synthetic benchmarks are
# built by ``benchmarks/Makefile``; CoreMark is vendored under
# ``benchmarks/coremark`` (see benchmarks/coremark/README.md).
WORKLOADS = {
    "branchmix_random": {
        "binary": "benchmarks/branchmix",
        "options": "random 100000",
        "family": "branchmix",
        "description": "unbiased random conditional branches",
    },
    "branchmix_biased": {
        "binary": "benchmarks/branchmix",
        "options": "biased 100000 90",
        "family": "branchmix",
        "description": "90%-biased conditional branches",
    },
    "branchmix_pattern": {
        "binary": "benchmarks/branchmix",
        "options": "pattern 100000",
        "family": "branchmix",
        "description": "periodic (predictable) branch pattern",
    },
    "branchmix_phase": {
        "binary": "benchmarks/branchmix",
        "options": "phase 100000",
        "family": "branchmix",
        "description": "phase changes between biased and random regimes",
    },
    "loop_fixed": {
        "binary": "benchmarks/loopmix",
        "options": "fixed 5000",
        "family": "loopmix",
        "description": "nested fixed-trip-count loops (inner=64)",
    },
    "loop_short": {
        "binary": "benchmarks/loopmix",
        "options": "short 60000",
        "family": "loopmix",
        "description": "very short fixed loops (inner=4)",
    },
    "loop_variable": {
        "binary": "benchmarks/loopmix",
        "options": "variable 10000",
        "family": "loopmix",
        "description": "data-dependent trip counts (8..64)",
    },
    "loop_indep": {
        "binary": "benchmarks/loopmix",
        "options": "indep 5000",
        "family": "loopmix",
        "description": "fixed loops with four independent accumulating chains",
    },
    "loop_deep": {
        "binary": "benchmarks/loopmix",
        "options": "deep 200",
        "family": "loopmix",
        "description": "three nested fixed loops (64x32x16)",
    },
    "coremark": {
        "binary": "benchmarks/coremark_bin",
        "options": "0 0 0x66 10",
        "family": "real",
        "description": "CoreMark, 10 iterations (list/matrix/state machine)",
    },
    "ptrchase": {
        "binary": "benchmarks/ptrchase",
        "options": "16 20000",
        "family": "memory",
        "description": "memory-latency-bound pointer chase with random branches",
    },
}

PREDICTORS = ["local", "bimode", "bimode_loop", "tournament", "tage", "ltage"]

DEFAULT_CPU = {"width": 4, "rob": 192}


def _run(workload, predictor, bp_scale=1.0, loop_scale=1.0,
         width=4, rob=192):
    w = WORKLOADS[workload]
    return {
        "workload": workload,
        "binary": w["binary"],
        "options": w["options"],
        "predictor": predictor,
        "bp_scale": bp_scale,
        "loop_scale": loop_scale,
        "width": width,
        "rob": rob,
        "family": w["family"],
    }


def main_suite():
    return [
        _run(workload, predictor)
        for workload in WORKLOADS
        for predictor in PREDICTORS
    ]


SIZE_WORKLOADS = [
    "branchmix_pattern",
    "branchmix_random",
    "coremark",
    "loop_fixed",
    "loop_variable",
]
SIZE_PREDICTORS = ["bimode", "bimode_loop", "tournament", "tage"]
SIZE_SCALES = [0.25, 0.5, 1.0, 2.0]


def size_suite():
    return [
        _run(workload, predictor, bp_scale=scale)
        for workload in SIZE_WORKLOADS
        for predictor in SIZE_PREDICTORS
        for scale in SIZE_SCALES
    ]


LOOP_SIZE_WORKLOADS = ["loop_fixed", "loop_deep", "loop_variable", "coremark"]
LOOP_SCALES = [0.25, 1.0, 4.0, 16.0]


def loop_size_suite():
    return [
        _run(workload, "bimode_loop", loop_scale=scale)
        for workload in LOOP_SIZE_WORKLOADS
        for scale in LOOP_SCALES
    ]


CPU_WORKLOADS = ["loop_fixed", "loop_variable", "coremark"]
CPU_PREDICTORS = ["bimode", "bimode_loop", "tage"]
CPU_POINTS = [
    {"width": 2, "rob": 192},
    {"width": 4, "rob": 192},
    {"width": 8, "rob": 192},
    {"width": 4, "rob": 64},
    {"width": 4, "rob": 384},
]


def cpu_suite():
    return [
        _run(workload, predictor, width=cpu["width"], rob=cpu["rob"])
        for workload in CPU_WORKLOADS
        for predictor in CPU_PREDICTORS
        for cpu in CPU_POINTS
    ]


SUITES = {
    "main": main_suite,
    "size": size_suite,
    "loop_size": loop_size_suite,
    "cpu": cpu_suite,
}


def run_id(spec):
    """Filesystem-friendly, stable identifier for a run."""
    parts = [
        spec["workload"],
        spec["predictor"],
        f"bps{spec['bp_scale']:g}",
        f"lps{spec['loop_scale']:g}",
        f"w{spec['width']}",
        f"rob{spec['rob']}",
    ]
    return "__".join(parts)
