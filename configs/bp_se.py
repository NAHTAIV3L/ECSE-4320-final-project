#!/usr/bin/env python3
"""Minimal gem5 SE-mode configuration for the branch-prediction study.

This script intentionally avoids the deprecated ``configs/deprecated``
infrastructure so that every parameter used in the experiments is explicit in
one file.  It supports one x86 O3 CPU, a private L1I/L1D, a shared L2 and
DDR4 main memory.  The conditional predictor is selected with ``--predictor``.

Example:
    gem5.opt -d runs/hello configs/bp_se.py --predictor=tournament \
        --binary=/path/to/benchmark --options="random 5000000"
"""

import argparse
import os
import sys

import m5
from m5.objects import *

# Reuse gem5's cache hierarchy helpers.  GEM5_ROOT can be overridden when the
# simulator checkout is not in the default location.
GEM5_ROOT = os.environ.get(
    "GEM5_ROOT", os.path.expanduser("~/opt/gem5")
)
sys.path.insert(0, os.path.join(GEM5_ROOT, "configs"))
from common.Caches import L1_ICache, L1_DCache, L2Cache  # noqa: E402


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", required=True)
    parser.add_argument("--options", default="")
    parser.add_argument(
        "--predictor",
        default="tournament",
        choices=[
            "local",
            "bimode",
            "bimode_loop",
            "tournament",
            "tage",
            "ltage",
        ],
    )
    parser.add_argument(
        "--bp-scale",
        type=float,
        default=1.0,
        help="Scale factor for predictor table entry counts.",
    )
    parser.add_argument("--loop-scale", type=float, default=1.0)
    parser.add_argument("--width", type=int, default=4)
    parser.add_argument("--rob", type=int, default=192)
    parser.add_argument("--maxinsts", type=int, default=0)
    parser.add_argument("--clock", default="2GHz")
    return parser.parse_args()


def scaled_pow2(value, scale):
    result = int(round(value * scale))
    result = max(16, result)
    # Keep gem5 predictor size checks happy: all tables must be powers of 2.
    return 1 << (result.bit_length() - 1)


def make_predictor(args):
    scale = args.bp_scale
    if args.predictor == "local":
        return LocalBP(
            localPredictorSize=scaled_pow2(2048, scale),
            localCtrBits=2,
        )
    if args.predictor == "bimode":
        return BiModeBP(
            globalPredictorSize=scaled_pow2(8192, scale),
            choicePredictorSize=scaled_pow2(8192, scale),
        )
    if args.predictor == "bimode_loop":
        return BiModeBP(
            globalPredictorSize=scaled_pow2(8192, scale),
            choicePredictorSize=scaled_pow2(8192, scale),
            loopExitEntries=scaled_pow2(128, args.loop_scale),
            loopExitConfBits=2,
        )
    if args.predictor == "tournament":
        return TournamentBP(
            localPredictorSize=scaled_pow2(2048, scale),
            localHistoryTableSize=scaled_pow2(2048, scale),
            globalPredictorSize=scaled_pow2(8192, scale),
            choicePredictorSize=scaled_pow2(8192, scale),
        )
    if args.predictor == "tage":
        return TAGE(
            tage=TAGEBase(
                logTagTableSizes=[
                    13 if scale == 1.0 else
                    (11 if scale < 0.5 else 12 if scale < 1.0 else 14),
                    9 if scale == 1.0 else
                    (7 if scale < 0.5 else 8 if scale < 1.0 else 10),
                    9 if scale == 1.0 else
                    (7 if scale < 0.5 else 8 if scale < 1.0 else 10),
                    9 if scale == 1.0 else
                    (7 if scale < 0.5 else 8 if scale < 1.0 else 10),
                    9 if scale == 1.0 else
                    (7 if scale < 0.5 else 8 if scale < 1.0 else 10),
                    9 if scale == 1.0 else
                    (7 if scale < 0.5 else 8 if scale < 1.0 else 10),
                    9 if scale == 1.0 else
                    (7 if scale < 0.5 else 8 if scale < 1.0 else 10),
                    9 if scale == 1.0 else
                    (7 if scale < 0.5 else 8 if scale < 1.0 else 10),
                ]
            )
        )
    if args.predictor == "ltage":
        return LTAGE()
    raise ValueError(args.predictor)


def main():
    args = parse_args()
    binary = os.path.abspath(args.binary)

    system = System()
    system.clk_domain = SrcClockDomain(
        clock=args.clock, voltage_domain=VoltageDomain()
    )
    system.mem_mode = "timing"
    system.mem_ranges = [AddrRange("2GiB")]

    system.cpu = X86O3CPU()
    if args.width != 4:
        system.cpu.fetchWidth = args.width
        system.cpu.decodeWidth = args.width
        system.cpu.renameWidth = args.width
        system.cpu.issueWidth = args.width
        system.cpu.wbWidth = args.width
        system.cpu.commitWidth = args.width
    if args.rob != 192:
        system.cpu.numROBEntries = args.rob
    # gem5's default O3 inter-stage time buffers (5 entries) are too small for
    # a 2-wide machine with a large ROB; the simulator panics with a
    # TimeBuffer out-of-bounds assertion.  Widen them only for that corner.
    if args.width <= 2:
        system.cpu.backComSize = 8
        system.cpu.forwardComSize = 8
    system.cpu.branchPred.conditionalBranchPred = make_predictor(args)
    if args.maxinsts:
        system.cpu.max_insts_any_thread = args.maxinsts

    system.cpu.icache = L1_ICache(size="32KiB", assoc=8)
    system.cpu.dcache = L1_DCache(size="32KiB", assoc=8)
    system.cpu.icache.cpu_side = system.cpu.icache_port
    system.cpu.dcache.cpu_side = system.cpu.dcache_port

    system.l2bus = L2XBar()
    system.cpu.icache.mem_side = system.l2bus.cpu_side_ports
    system.cpu.dcache.mem_side = system.l2bus.cpu_side_ports

    system.l2cache = L2Cache(size="256KiB", assoc=8)
    system.l2cache.cpu_side = system.l2bus.mem_side_ports
    system.membus = SystemXBar()
    system.l2cache.mem_side = system.membus.cpu_side_ports

    system.cpu.createInterruptController()
    system.cpu.interrupts[0].pio = system.membus.mem_side_ports
    system.cpu.interrupts[0].int_requestor = system.membus.cpu_side_ports
    system.cpu.interrupts[0].int_responder = system.membus.mem_side_ports
    system.system_port = system.membus.cpu_side_ports

    system.mem_ctrl = MemCtrl()
    system.mem_ctrl.dram = DDR4_2400_8x8()
    system.mem_ctrl.dram.range = system.mem_ranges[0]
    system.mem_ctrl.port = system.membus.mem_side_ports

    system.workload = SEWorkload.init_compatible(binary)
    process = Process()
    process.cmd = [binary] + args.options.split()
    process.cwd = os.getcwd()
    system.cpu.workload = process
    system.cpu.createThreads()

    root = Root(full_system=False, system=system)
    print("Instantiating...", flush=True)
    m5.instantiate()
    print("Beginning simulation!", flush=True)
    exit_event = m5.simulate()
    print(
        f"Exiting @ tick {m5.curTick()} because {exit_event.getCause()}",
        flush=True,
    )


main()
