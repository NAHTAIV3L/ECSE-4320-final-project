# Project Proposal — gem5-Based Branch Prediction and Speculation Exploration

**Course:** ECSE 4320/6320, Track B (Topic 4)
**Due:** December 11

## 1. Problem and motivation

Conditional branch mispredictions are one of the largest performance losses in
out-of-order superscalar processors.  A misprediction flushes the pipeline and
discards all work fetched down the wrong path; its cost grows with pipeline
depth and issue width.  Modern predictors (TAGE and its variants) combine
global history, local history, and path history to reach >95% accuracy on
typical code, but they are complex, and their behaviour on *loop backedges* —
branches whose outcome is a simple periodic pattern — is still worth studying
in isolation, because loops dominate the dynamic instruction count of most
programs.

This project uses gem5's cycle-accurate O3CPU to (a) validate known
branch-prediction effects, (b) compare existing predictors head-to-head, and
(c) modify one contained gem5 predictor to quantify how much of TAGE's
advantage comes from loop handling.

## 2. Research questions

1. **RQ1 (validation):** Do 2-bit/global-history predictors behave as
   textbook theory predicts on controlled branch mixes (random, biased,
   periodic, phase-changing)?
2. **RQ2 (comparison):** How do Local, BiMode, Tournament, TAGE, and LTAGE
   compare on MPKI, conditional accuracy, IPC, and wrong-path work, at
   matched and swept table sizes?
3. **RQ3 (modification):** How much does adding a small per-PC loop-exit
   predictor to BiMode ("BiMode+Loop") recover of TAGE's loop advantage, and
   what does it cost in storage and in non-loop contexts?
4. **RQ4 (isolation):** When do branch-prediction improvements *not* move IPC
   — i.e., how do we separate branch effects from memory/latency effects?

## 3. Proposed modification

Extend `src/cpu/pred/bi_mode.{hh,cc}` with an optional, disabled-by-default
direct-mapped loop-exit predictor.  Each entry learns, per branch PC, the
number of taken backedges between loop exits plus a phase, and — once a
confidence threshold is met — overrides the BiMode direction prediction with
a periodic not-taken prediction at the learned exit.  Squash rollback is done
with a per-entry speculative iteration counter rolled back on squash.  The
stock `BiModeBP()` (loop table size 0) is bit-for-bit behaviourally unchanged,
so the baseline stays clean.

Storage proxy: BiMode base ≈ 6.0 KiB (49,165 bits); the loop table adds
163 bits/entry, so 128 entries ≈ 2.6 KiB (20,864 bits) for a total of
8.4 KiB (modelled in `scripts/predictor_storage.py`).

## 4. Workloads

| workload                                             | purpose                                                         |
|------------------------------------------------------|-----------------------------------------------------------------|
| `branchmix {random,biased,pattern,phase}`            | controlled branch statistics (RQ1)                              |
| `loopmix {fixed,short,variable,deep,indep}`          | loop backedge behaviour, incl. data-dependent trip counts (RQ3) |
| `ptrchase`                                           | memory-latency-bound control case (RQ4)                         |
| CoreMark (1 iteration, vendored, checksums verified) | realistic branchy code (RQ2/RQ3)                                |

Synthetic benchmarks are compiled with `-fno-if-conversion -fno-if-conversion2
-fno-tree-loop-if-convert -fno-unroll-loops` so the intended branch structure
survives compilation.

## 5. Methodology and baselines

- gem5 v26.0.0.0, X86O3CPU, SE mode, 32 KiB L1I/L1D (8-way), 256 KiB shared
  L2, DDR4-2400; 2 GHz; config in `configs/bp_se.py` (no deprecated helpers).
- Baselines: `local`, `bimode`, `tournament`, `tage`, `ltage` (gem5 stock) at
  default and swept sizes (`--bp-scale` 0.25/0.5/1/2), plus a loop-table-only
  sweep for BiMode+Loop (`--loop-scale` 0.25–16).
- CPU sensitivity: fetch/issue/commit width ∈ {2,4,8}, ROB ∈ {64,192,384}.
- Metrics: MPKI, conditional accuracy, IPC, execution time (sim ticks),
  squashed instructions per 1000 committed instructions (wrong-path proxy),
  BTB hit rate, loop-exit override counts/precision, and a bit-budget storage
  proxy per predictor.
- Isolating branch vs memory effects: compare workloads with identical memory
  behaviour but different branch statistics (branchmix modes, loopmix modes,
  ptrchase), and check that cache miss rates are invariant across predictors.
- Every run is recorded with a manifest (exact command line, parameters,
  return code, elapsed time); raw `stats.txt` files are kept gzipped in the
  repo; analysis scripts regenerate all tables/figures.

## 6. Expected outcomes and risks

Expected: BiMode+Loop should recover most of the loop-exit mispredictions on
fixed-trip loops; TAGE should win on general code; IPC gains should be
modest on latency-bound workloads.  Risks: (a) the loop override could pollute
non-loop branches (we will measure this and report it as a negative result if
so); (b) gem5 simulation throughput may limit workload sizes (mitigated by
keeping per-run instruction counts ≤ ~5M and parallelising runs).

## 7. Timeline

- Week 1: gem5 setup, config, benchmark suite, baseline runs.
- Week 2: predictor modification, correctness checks (baseline unchanged),
  main comparison + sweeps.
- Week 3: analysis, figures, report, reproducibility pass.

## 8. AI-use note

AI assistants (Claude via the pi coding agent) were used for boilerplate
(gem5 config scaffolding, benchmark stubs), debugging gem5 API issues, and
drafting text.  All experimental design decisions, the predictor mechanism,
and interpretation of results are ours; all numbers in the report come from
gem5 runs whose raw stats and manifests are in `data/raw/`.
