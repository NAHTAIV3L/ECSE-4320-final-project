# gem5-Based Branch Prediction and Speculation Exploration

**ECSE 4320/6320 Track B, Topic 4 — final report**

---

## Abstract

We study conditional branch prediction in gem5's out-of-order X86O3CPU.  We
validate textbook predictor behaviour on controlled branch mixes, compare six
predictor configurations (Local, BiMode, BiMode+Loop, Tournament, TAGE,
LTAGE) over 11 workloads by MPKI, accuracy, IPC, execution time, wrong-path
work, and a storage/complexity proxy, and we extend gem5's BiMode predictor
with a small per-PC loop-exit predictor ("BiMode+Loop").  The extension cuts
loop-backedge MPKI by 2.6–3x on fixed-trip-count loops (e.g. loop_fixed
3.04 → 1.19, loop_deep 9.34 → 3.09) for +2.6 KiB of table storage, and
improves CoreMark IPC by 1.5%.  It *hurts* on data-dependent trip counts
(+9% MPKI), biased/random mixes, and a memory-latency-bound pointer chase —
we show via loop-exit override precision statistics (98.8% on true loops vs
23–28% on non-loop branches) that the regressions come from the override
firing on branches that only superficially look like loops.  We also show
that (i) cache miss rates are invariant across predictors, so MPKI deltas
are not cache artefacts, and (ii) branch-prediction quality only moves IPC
when mispredictions lie on the critical path — MPKI and IPC rank
predictors differently.

---

## 1. Introduction

A conditional-branch misprediction in an out-of-order core flushes every
instruction fetched after the branch and restarts fetch from the correct
path.  With deep pipelines and wide fetch, the wasted work ("wrong-path
effect") can exceed the cost of the correct path, which is why modern
predictors aim for >95% accuracy.  Loop backedges — taken once per iteration,
not-taken exactly once per loop invocation — are a special, highly periodic
subclass of branches.  TAGE-class predictors absorb loop structure implicitly
through long global histories; explicit loop predictors (Seznec's L-TAGE,
Winograd's loop predictor) do it with a dedicated structure.

This project asks, inside gem5: how much of the predictive advantage on
loop-heavy code comes specifically from loop handling, and what is the
cheapest mechanism that captures it?  We answer by grafting a minimal
loop-exit predictor onto BiMode and measuring the delta against both BiMode
and TAGE, on synthetic microbenchmarks with known ground truth plus CoreMark.

## 2. Related work

- **Bi-mode / gselect** (McFarling, WRL Research Report 93/7): global-history
  predictor plus a per-address choice predictor selected by a meta-mode
  bit; the classic two-level adaptive scheme.  This is gem5's `BiModeBP`.
- **TAGE** (Seznec, 2005/2011): tagged geometric-history tables with
  longest-match provision, alternate prediction, and useful-bit allocation;
  the basis of most modern predictors.  gem5's `TAGE`/`LTAGE` follow the
  CBP-2016 designs.
- **Loop predictors**: Winograd's loop predictor (ISCA 1998) learns the
  iteration count of loops and speculatively predicts the exit; Seznec's
  L-TAGE adds a dedicated loop predictor to TAGE.  gem5 ships a
  `LoopPredictor` used by some configurations; we instead implement a
  smaller, BiMode-integrated variant because gem5's BiMode has no hook for
  one, and because our variant needs no direction-bit array or speculation
  machinery.
- **Wrong-path execution**: Mutlu et al. ("Runahead execution", MICRO 2007)
  and others quantify the cost of squashed work; we use squashed instructions
  per 1000 committed instructions as a lightweight proxy.
- **Bimodal vs history predictors on controlled mixes**: our branchmix suite
  reproduces the classic result that 2-bit-per-branch predictors saturate at
  ~50–75% on periodic patterns while history-based predictors learn them
  (Seznec's CBP benchmarks; our `pattern` mode).

## 3. Methodology

### 3.1 Simulator setup

gem5 v26.0.0.0 (commit `9d368896ce`), X86O3CPU, syscall-emulation mode.
One CPU, private 32 KiB 8-way L1I/L1D, 256 KiB 8-way shared L2, DDR4-2400,
2 GHz, 2 GiB address space.  Config: `configs/bp_se.py` (written from
scratch; no deprecated helpers).  Baseline CPU: 4-wide, ROB 192; width ∈
{2,4,8} and ROB ∈ {64,192,384} are swept separately.  Every run records a
manifest (exact argv, parameters, return code, wall time) alongside the
gzipped `stats.txt` in `data/raw/`.

### 3.2 Predictors compared

| name | gem5 class | notes |
|---|---|---|
| local | `LocalBP` | 2048-entry PHT, 2-bit |
| bimode | `BiModeBP` | 8192-entry global history (13 bits) + choice predictor |
| **bimode_loop** | `BiModeBP` + **our patch** | adds 128-entry direct-mapped loop-exit table |
| tournament | `TournamentBP` | local + global + meta |
| tage | `TAGE` | 8 history tables, bimodal base, 13/9-bit tables at scale 1 |
| ltage | `LTAGE` | 13 tables + gem5 `LoopPredictor`, ~37 KiB |

`--bp-scale` multiplies the main tables (0.25/0.5/1/2); `--loop-scale`
scales only the loop-exit table (0.25–16).  Storage is modelled analytically
in `scripts/predictor_storage.py` from the configured entry counts, tag
widths, and counter widths (a bit-budget proxy, not a silicon model).

### 3.3 The modification: BiMode+Loop

`gem5/bi_mode_loop.patch` (applies cleanly to v26.0.0.0) adds to
`src/cpu/pred/bi_mode.{hh,cc}`:

- A direct-mapped table of `loopExitEntries` entries (default 0 = disabled;
  the experiment config uses 128).  Each entry stores: PC tag, a speculative
  per-PC fetch-iteration counter (`specIter`), a committed taken-run length
  (`committedTaken`), the learned run length (`lastTaken`) and exit `phase`,
  a 2-bit confidence, and a valid bit.
- **Lookup:** the entry counts how many times this PC has been fetched since
  the last squash.  Once confidence ≥ threshold and a run length has been
  observed, the entry predicts *not-taken* exactly when
  `iter % (lastTaken+1) == phase` — i.e. at the predicted loop exit — and
  otherwise passes BiMode's prediction through.
- **Update (commit):** taken outcomes extend the committed run; a committed
  not-taken closes the invocation and, if the observed run length matches the
  previous one, raises confidence, otherwise relearns run length + phase.
- **Squash:** all squashed instances of a PC carry their fetch iteration in
  `BPHistory`; the entry's `specIter` is rolled back to the minimum, which
  exactly undoes speculative fetches.
- **Stats:** `loopExitPredicted/Correct/Wrong` per run.

The mechanism is deliberately minimal: one override direction (exit ⇒
not-taken), no direction-bit array, no speculation beyond the counter
rollback.  With `loopExitEntries=0` every new code path is guarded by
`loopExitEnabled` (lookup/update/squash all return immediately), so the
stock `BiModeBP` reduces to its original code path by construction; the
experiment baseline `bimode` uses exactly that configuration.

### 3.4 Workloads

Synthetic microbenchmarks (`benchmarks/`, gcc -O2,
`-fno-if-conversion -fno-if-conversion2 -fno-tree-loop-if-convert
-fno-unroll-loops` so the intended branch structure survives):

- **branchmix** {random, biased(90%), pattern(8-bit period), phase(5%↔95%
  quarterly)}: one data-dependent conditional branch per iteration; ground
  truth is known by construction.
- **loopmix** {fixed(64), short(4), variable(8–64 random), deep(64×32×16),
  indep(64 with 4 independent accumulator chains)}: loop-backedge-dominated
  streams; `variable` is the designed failure case for fixed-iteration
  predictors; `indep` removes the loop-carried dependency so mispredict cost
  is visible in IPC.
- **ptrchase**: 2^16-node random permutation chase, one unpredictable
  data-dependent branch per step, 64-byte nodes (one cache line each) —
  memory-latency-bound control case.
- **coremark**: vendored EEMBC CoreMark 1.0 (checksums verified, see
  `benchmarks/coremark/README.md`), 1 iteration, run as
  `coremark_bin 0 0 0x66 10`.

### 3.5 Metrics

MPKI (`condIncorrect/simInsts`), conditional accuracy, IPC, simulated
execution time (ticks @2 GHz), wall-clock simulation cost, BTB hit rate,
squashed instructions examined per 1000 committed instructions (wrong-path
proxy), loop-exit override counts/precision, predictor storage bits.

### 3.6 Separating branch effects from cache/memory effects

Cache miss rates (icache/dcache/L2) are recorded for every run and compared
across predictors for the same workload.  If a predictor's advantage came
from cache behaviour, miss rates would move with it.  Additionally,
`loop_indep` vs `loop_fixed` isolates the dependency structure while keeping
the branch stream identical, and `ptrchase` holds branch statistics fixed
while varying memory pressure.

## 4. Results

All numbers below are from `data/processed/results.csv` / `summary.md`;
figures in `figures/`.

### 4.1 RQ1 — validation on controlled mixes

| branchmix mode | local MPKI | bimode | tournament | tage | accuracy: bimode → tage |
|----------------|------------|--------|------------|------|-------------------------|
| random         | 19.2       | 19.3   | 19.2       | 19.0 | 84.1% → 84.2%           |
| biased (90%)   | 37.9       | 29.8   | 29.8       | 27.6 | 96.0% → 96.2%           |
| pattern        | 22.1       | 9.6    | 0.9        | 0.8  | 89.1% → 99.0%           |
| phase          | 28.4       | 22.0   | 21.9       | 20.5 | 96.3% → 96.5%           |

Textbook behaviour is reproduced: on `random`, *every* predictor sits at the
information-theoretic floor (~19 MPKI ≈ 50% of ~38 branches/kinst mispredicted
— the RNG itself is the ceiling); on `biased`, even a 2-bit local predictor
is decent but history helps; on `pattern`, the per-PC 2-bit counters of
BiMode/local cannot learn the 8-period sequence (MPKI stuck at 9.6/22.1)
while history-indexed TAGE learns it almost perfectly (0.8).  This validates
the simulator and the benchmark design before any modification is judged.

### 4.2 RQ2 — predictor comparison (main suite, 4-wide/ROB192)

MPKI (log-scale figure `main_mpki.png`), selected values:

| workload          | local | bimode | **bimode_loop** | tournament | tage  | ltage |
|-------------------|-------|--------|-----------------|------------|-------|-------|
| loop_fixed        | 2.86  | 3.04   | **1.19**        | 2.85       | 0.89  | 0.89  |
| loop_deep         | 8.86  | 9.34   | **3.09**        | 8.84       | 2.49  | 2.29  |
| loop_variable     | 7.17  | 6.89   | **7.54**        | 6.63       | 6.23  | 6.23  |
| coremark          | 12.59 | 9.55   | **9.36**        | 6.89       | 1.89  | 1.76  |
| branchmix_pattern | 22.14 | 9.56   | **9.56**        | 0.90       | 0.82  | 0.81  |
| ptrchase          | 25.13 | 19.25  | **20.98**       | 19.03      | 17.86 | 18.14 |

Ranking on MPKI is stable: TAGE ≈ LTAGE < tournament < BiMode(+Loop) <
local.  TAGE's advantage is concentrated exactly where expected — loop
backedges and mixed real code — and is tiny on random/ptrchase where little
is predictable.

IPC tells a different story (`main_ipc.png`): on loop_fixed every predictor
sits at IPC ≈ 0.836 despite a 3.4x MPKI spread, because the loop body is a
serial `sink = sink*K + …` dependency chain; on loop_indep (no carried
dependency) the same MPKI improvements yield IPC 2.628 → 2.746 (+4.5%) for
BiMode+Loop.  CoreMark: bimode 1.436 → bimode_loop 1.458 (+1.5%) →
tournament 1.504 → tage 1.712 (+19% over bimode).  Simulated execution time
follows IPC (CoreMark: 1.182 ms bimode → 1.164 ms bimode_loop → 0.988 ms
LTAGE).

**Storage vs MPKI** (`storage_vs_mpki.png`): LTAGE spends 300.5 Kbit
(36.7 KiB) to reach the best MPKI; TAGE 71.2 Kbit (8.5 KiB) is nearly as
good; our BiMode+Loop reaches 70.0 Kbit (8.4 KiB) total, of which only
20.9 Kbit (2.6 KiB) is the new loop table — it beats stock BiMode on loops
at a storage cost comparable to adding tournament's choice predictor, but it
does not close the gap to TAGE on general code.

### 4.3 RQ3 — what the loop-exit table actually does

Loop-exit override statistics for BiMode+Loop (`loopexit_activity.png`):

| workload         | overrides | precision | MPKI vs BiMode      |
|------------------|-----------|-----------|---------------------|
| loop_short       | 60,064    | 99.97%    | 1.39 vs 1.39 (=)    |
| loop_indep       | 5,103     | 98.9%     | 1.18 vs 2.99 (−61%) |
| loop_fixed       | 5,106     | 98.8%     | 1.19 vs 3.04 (−61%) |
| loop_deep        | 6,708     | 99.0%     | 3.09 vs 9.34 (−67%) |
| coremark         | 12,737    | 82.2%     | 9.36 vs 9.55 (−2%)  |
| branchmix_biased | 13,320    | 27.4%     | 32.2 vs 29.8 (+8%)  |
| branchmix_phase  | 14,497    | 27.7%     | 24.1 vs 22.0 (+10%) |
| ptrchase         | 10,442    | 28.5%     | 21.0 vs 19.3 (+9%)  |
| loop_variable    | 3,386     | 23.5%     | 7.54 vs 6.89 (+9%)  |

The precision column is the whole story.  On genuine fixed-trip loops the
learned period/phase is right >98% of the time and the override removes most
of BiMode's residual exit mispredictions.  On non-loop code the table still
*fires* — branches with a locally periodic taken pattern (the biased RNG
stream, ptrchase keys, variable trip counts) get misidentified as loops and
the not-taken override replaces a correct BiMode prediction.  That is the
mechanism behind every regression we measured, and it is the main lesson of
the modification: **a loop predictor's value is bounded by its ability to
tell loops apart from look-alike branches.**

`loop_variable` is the designed negative result: random trip counts mean no
single period fits, the entry constantly relearns (confidence never reaches
the threshold for long), and the residual overrides cost +9% MPKI.  BiMode+Loop
is therefore not a free upgrade; it helps loop-dominated code and slightly
hurts mixed code.

**Loop-table size sweep** (`loop_size.png`, loop_scale 0.25→16): MPKI is
flat (loop_fixed 1.19 at every size, even 32 entries) — the workload has one
hot loop PC, so a tiny table suffices; we did not construct a workload with
more concurrent loops than table capacity, which is a limitation (Section 6).

### 4.4 RQ4 — branch effects vs cache/memory effects

Cache miss rates are essentially predictor-invariant.  For ptrchase, dcache
miss rate is 0.2617–0.2653 across all six predictors; for loop_fixed, icache
0.0562–0.0585 and dcache 0.0093–0.0096; for CoreMark, 0.0045–0.0085 icache
(the spread there is caused by wrong-path fetches, i.e. *by* branch
behaviour, not by data access).  L2 miss rates are identical to 3 decimal
places on every non-ptrchase workload (~0.90 — the SE-mode heap is cold and
every workload streams through it once).  Conclusion: MPKI deltas in this
study are branch-prediction deltas, not cache artefacts.

The IPC data then separates *branch correctness* from *branch criticality*:

- loop_fixed: MPKI 3.04 → 1.19 but IPC 0.836 → 0.836 — the exit
  misprediction is fully hidden behind the loop-carried multiply chain.
- loop_indep: same branch stream, no carried dependency — IPC 2.628 → 2.746.
- ptrchase: MPKI changes ±9% between predictors, IPC moves <1% (0.143–0.144)
  — memory latency dominates.
- branchmix_biased: highest wrong-path work (2,742 squashed insts/kinst for
  BiMode) yet IPC only 0.588 — mispredicts are frequent but the branchy
  body is short.

Wrong-path proxy (`wrongpath.png`): TAGE/LTAGE cut squashed work 5–10x vs
BiMode on pattern/loop/coremark (e.g. coremark 287 → 56–59 insts/kinst),
BiMode+Loop sits in between (254 on CoreMark, −11%).  The TAGE scale-2.0
anomaly (Section 4.5) shows wrong-path effects feeding back: its
wrong-path *return*-target errors jumped 533 → 5,529 when the larger tables
started mispredicting loop exits.

### 4.5 Size sweeps and the TAGE anomaly

`size_sweep.png` (bp-scale 0.25–2): BiMode, tournament, and BiMode+Loop are
nearly flat in table size on all workloads (the working sets are tiny — a
few hundred distinct branches).  TAGE is flat too **except** loop_fixed,
where MPKI jumps 0.89 → 2.75 at scale 2.0.  Root cause: gem5's TAGE index
hash mixes `abs(logTagTableSizes[bank] − bank)` into the table index
(`src/cpu/pred/tage_base.cc:221`), so enlarging tables *changes the aliasing
pattern*, not just the capacity; on a single-hot-PC loop workload the larger
tables alias the backedge's history into thrashing entries.  Lesson: "more
bits" is not monotonically better for history-based predictors, and storage
sweeps must hold the index function fixed to isolate capacity effects —
ours does not, which is a limitation.

### 4.6 CPU sensitivity

`cpu_sensitivity.png` (width 2/4/8 × ROB 64/192/384):

- Width 2 costs ~30% IPC on CoreMark (1.00 vs 1.44) and the *ranking* of
  predictors is preserved (TAGE still best; TAGE's relative advantage grows
  to +9.4% over BiMode at width 2 vs +19% at width 4 — narrower fetch hides
  some wrong-path waste but also limits history-based accuracy).
- ROB 64 vs 192 vs 384: ≤1.5% IPC effect on these workloads; the ROB is
  rarely the binding constraint at these widths.
- BiMode+Loop's CoreMark advantage (+1.5% IPC) is stable across all nine
  CPU points; its loop_variable *disadvantage* (−0.3% IPC) is also stable.

## 5. Threats to validity

1. **Single gem5 configuration family** (one CPU model, one memory
   hierarchy).  Results are about gem5's O3CPU, not a specific machine.
2. **Synthetic workloads** have known ground truth but unrepresentative
   code; CoreMark partially mitigates this but is one program, one iteration.
3. **SE mode** skips OS effects (context switches, kernel branches).
4. **Storage model is analytic** (tag widths, counter widths approximated);
   it is a complexity *proxy*, not a synthesis result.
5. **TAGE size sweep conflates capacity and aliasing** (Section 4.5).
6. **No workload with more concurrent loops than the 128-entry table**, so
   the loop-table capacity question is only half-answered.

## 6. Negative results and limitations (explicit)

- BiMode+Loop **does not help** on: branchmix_biased (+8% MPKI),
  branchmix_phase (+10%), ptrchase (+9%), loop_variable (+9%),
  branchmix_random/pattern/loop_short (±0.1%).  Any claim that it is a
  general improvement would be wrong; it is a loop-specialised trade.
- IPC gains from *any* predictor on latency-bound workloads (loop_fixed,
  ptrchase) are ≈0 — MPKI is the only meaningful discriminator there.
- The loop-exit predictor cannot predict *taken* exits (it only overrides
  with not-taken), so loops whose exit is taken-first are unhandled.
- gem5's stock `LoopPredictor` (used by LTAGE) was not compared against our
  variant inside BiMode; only its presence inside LTAGE is measured.

## 7. Conclusion

Loop backedges are where cheap predictors lose the most and where a tiny
dedicated structure pays for itself: 128 entries (+2.6 KiB) recover ~60% of
BiMode's loop-exit mispredictions and beat it on every fixed-trip workload,
while TAGE's long-history machinery remains the strongest overall predictor
at similar storage.  The same experiment shows the failure mode is
identifiable and measurable — override precision separates true loops from
look-alike branches — and that branch-prediction improvements translate to
performance only when the mispredicted branch is on the critical path.

## 8. Reproducibility

- All raw stats: `data/raw/{main,size,loop_size,cpu}/<run_id>.stats.txt.gz`
  with a JSON manifest per run (exact command line, params, return code,
  wall time).
- `python3 scripts/run_experiments.py --suite all` regenerates every run;
  `scripts/collect.py` + `analysis/summarize.py` + `analysis/plot.py`
  regenerate all tables and figures.  Benchmarks: `benchmarks/Makefile`
  (deterministic gcc flags; dynamic linking required — glibc's static
  startup executes an instruction gem5's decoder rejects).
- gem5 patch: `gem5/bi_mode_loop.patch` against v26.0.0.0
  (`9d368896ce119c17e1289dcbb18f33624724b843`); build with
  `PYTHONPATH=$PWD/build_tools scons build/ALL/gem5.opt`.
- CoreMark: vendored, checksum-verified, license in
  `benchmarks/coremark/LICENSE.md`, provenance in
  `benchmarks/coremark/README.md`.

## 9. AI-use note

AI assistants (Claude, driven through the pi coding agent) were used for:
gem5 config scaffolding and API debugging (cache ports, `__m5_main__`
entry point), benchmark boilerplate, experiment-runner/plotting code, and
first drafts of this document.  The research design, the loop-exit predictor
mechanism and its parameters, the interpretation of every result, and the
decision to report the regressions as headline findings were made by the
authors.  All quantitative claims derive from gem5 runs whose raw stats and
manifests are committed in `data/raw/`; no numbers were produced or
estimated by an AI model.
