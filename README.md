# gem5-Based Branch Prediction and Speculation Exploration

ECSE 4320/6320 final project (Track B, Topic 4).  This project studies how
conditional branch prediction affects out-of-order performance in gem5, and
extends gem5's BiMode predictor with a small per-PC **loop-exit predictor**
("BiMode+Loop").

## Layout

```
configs/bp_se.py            gem5 SE-mode config: predictor selection, CPU width/ROB, memory hierarchy
benchmarks/                 synthetic branch/loop/memory microbenchmarks + vendored CoreMark
gem5/bi_mode_loop.patch     the gem5 source modification (applies to gem5 v26.0.0.0, 9d368896ce)
scripts/experiments.py      experiment matrix definitions (workloads x predictors x sweeps)
scripts/run_experiments.py  runs gem5, gzips stats, records a manifest per run
scripts/collect.py           parses raw stats into data/processed/results.{csv,json}
scripts/predictor_storage.py bit-budget model for each predictor (complexity proxy)
analysis/summarize.py       markdown summary tables -> data/processed/summary.md
analysis/plot.py            all report figures -> figures/
data/raw/<suite>/           one .stats.txt.gz + .json manifest per simulation run
data/processed/             results.csv / results.json / summary.md
figures/                    report figures (PNG)
PROPOSAL.md                 project proposal
REPORT.md                   final report (results, discussion, limitations)
```

## Requirements

- gem5 v26.0.0.0 (commit `9d368896ce119c17e1289dcbb18f33624724b843`) built
  with the patch in `gem5/bi_mode_loop.patch` applied.  Build:
  `PYTHONPATH=$PWD/build_tools scons build/ALL/gem5.opt -j$(nproc)`.
  The binary location is taken from `$GEM5_ROOT` (default `~/opt/gem5`).
- gcc (any recent version) for the benchmarks.
- Python 3 with `matplotlib` + `pandas` for the analysis scripts
  (a venv is recommended, e.g. `python3 -m venv .venv && .venv/bin/pip install matplotlib pandas`).

## Reproducing the results

```sh
# 1. benchmarks
cd benchmarks && make && cd ..

# 2. gem5 patch (once, in your gem5 checkout)
cd $GEM5_ROOT && git apply /path/to/this/repo/gem5/bi_mode_loop.patch
PYTHONPATH=$PWD/build_tools scons build/ALL/gem5.opt -j$(nproc)
cd -

# 3. run all four suites (main, size, loop_size, cpu; ~207 gem5 runs)
python3 scripts/run_experiments.py --suite all --jobs $(nproc)

# 4. parse + summarize + plot
python3 scripts/collect.py
.venv/bin/python analysis/summarize.py
.venv/bin/python analysis/plot.py
```

A single run looks like:

```sh
$GEM5_ROOT/build/ALL/gem5.opt -d /tmp/out configs/bp_se.py \
    --predictor=bimode_loop --binary=benchmarks/loopmix \
    --options="fixed 5000" --bp-scale=1 --loop-scale=1 --width=4 --rob=192
```

Predictors: `local`, `bimode`, `bimode_loop` (ours), `tournament`, `tage`,
`ltage`.  `--bp-scale` scales the main prediction tables, `--loop-scale`
scales only the loop-exit table, `--width`/`--rob` change the O3 CPU.

## Key results (summary)

See `REPORT.md` and `figures/` for the full analysis.  Highlights:

- BiMode+Loop cuts MPKI on fixed-trip-count loops by ~2.6x (loop_fixed
  3.04 -> 1.19) and ~3x on deeply nested loops (loop_deep 9.34 -> 3.09)
  while adding only ~2.6 KiB of storage to BiMode (6.0 -> 8.4 KiB).
- The modification *hurts* on data-dependent trip counts (loop_variable
  MPKI +9%), biased/random branch mixes, and a memory-latency-bound pointer
  chase — reported as negative results.
- TAGE remains the strongest predictor overall; simply enlarging TAGE's
  tables does not monotonically improve MPKI because gem5's TAGE index hash
  depends on table size (aliasing changes).
- Branch-prediction changes move MPKI a lot but IPC only when the
  mispredictions sit on the critical path (loop_indep vs loop_fixed; ptrchase).