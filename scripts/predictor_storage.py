"""Approximate on-chip storage for each predictor configuration.

The numbers are *bit budgets for the main prediction tables* and are meant as
a complexity proxy, not as a silicon-accurate model.  Tag widths, history
registers and replacement metadata are approximated from the gem5
configuration; the assumptions are documented in the report.  The important
comparison is the marginal cost of the loop-exit extension, which is modelled
from the fields actually present in ``BiModeBP::LoopExitEntry``.
"""

from __future__ import annotations

import math


def _pow2_floor(value):
    return 1 << (max(1, int(round(value))).bit_length() - 1)


def _ceil_log2(n):
    return max(0, int(math.ceil(math.log2(max(1, n)))))


def _scaled(base, scale):
    return max(16, _pow2_floor(base * scale))


def local_bits(scale):
    size = _scaled(2048, scale)
    hist_bits = _ceil_log2(size)
    # local history table + 2-bit local counters
    return size * hist_bits + size * 2


def bimode_bits(scale, loop_scale=0.0):
    entries = _scaled(8192, scale)
    # taken + not-taken tables, choice table, global history register
    base = 2 * entries * 2 + entries * 2 + 13
    loop_entries = _scaled(128, loop_scale) if loop_scale > 0 else 0
    if loop_entries:
        # full PC tag (64) + speculative iteration counter (32) +
        # committed run length (16) + learned run length (16) +
        # phase (32) + confidence (2 used of 8 allocated) + valid (1)
        per_entry = 64 + 32 + 16 + 16 + 32 + 2 + 1
        base += loop_entries * per_entry
    return base, loop_entries


def tournament_bits(scale):
    local_size = _scaled(2048, scale)
    local_hist_bits = _ceil_log2(local_size)
    global_size = _scaled(8192, scale)
    choice_size = _scaled(8192, scale)
    return (local_size * local_hist_bits + local_size * 2 +
            global_size * 2 + choice_size * 2 + local_hist_bits)


def tage_bits(scale):
    # Mirrors the table list in configs/bp_se.py.
    if scale == 1.0:
        logs = [13, 9, 9, 9, 9, 9, 9, 9]
    elif scale < 0.5:
        logs = [11, 7, 7, 7, 7, 7, 7, 7]
    elif scale < 1.0:
        logs = [12, 8, 8, 8, 8, 8, 8, 8]
    else:
        logs = [14, 10, 10, 10, 10, 10, 10, 10]
    tag_widths = [0, 9, 9, 10, 10, 11, 11, 12]
    bits = 2 ** logs[0] * 2  # bimodal counters
    for i in range(1, len(logs)):
        bits += 2 ** logs[i] * (tag_widths[i] + 3 + 2)  # tag + ctr + u
    return bits


def ltage_bits():
    logs = [14, 10, 10, 11, 11, 11, 11, 10, 10, 10, 10, 9, 9]
    tags = [0, 7, 7, 8, 8, 9, 10, 11, 12, 12, 13, 14, 15]
    bits = 2 ** logs[0] * 2
    for i in range(1, len(logs)):
        bits += 2 ** logs[i] * (tags[i] + 3 + 2)
    # default gem5 LoopPredictor: 256 sets x 4 ways
    loop_entry_bits = 14 + 14 + 2 + 8 + 2
    bits += 256 * 4 * loop_entry_bits
    return bits


def predictor_storage_bits(predictor, scale, loop_scale):
    if predictor == "local":
        bits, _ = local_bits(scale), 0
        return bits
    if predictor == "bimode":
        return bimode_bits(scale)[0]
    if predictor == "bimode_loop":
        return bimode_bits(scale, loop_scale)[0]
    if predictor == "tournament":
        return tournament_bits(scale)
    if predictor == "tage":
        return tage_bits(scale)
    if predictor == "ltage":
        return ltage_bits()
    raise ValueError(predictor)


def loop_entries(loop_scale):
    return _scaled(128, loop_scale)
