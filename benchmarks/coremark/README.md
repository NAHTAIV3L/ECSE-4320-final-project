# CoreMark vendoring notes

CoreMark 1.0 source (EEMBC, Apache 2.0 / CoreMark Acceptable Use Agreement,
see `LICENSE.md`) vendored here unmodified for the branch-prediction study.

- Upstream: https://github.com/eembc/coremark (release tarball)
- Downloaded: 2025-12-09
- The five benchmark sources match the official `coremark.md5` checksums:

  ```
  9007fe7861b60ee6f210d156b62974c8  core_list_join.c
  4a9e6dadce1ac3866381021fbe843fc9  core_main.c
  5fa21a0f7c3964167c9691db531ca652  core_matrix.c
  fb49e7605c125306575a83f14f5798ac  core_state.c
  45540ba2145adea1ec7ea2c72a1fbbcb  core_util.c
  8ca974c013b380dc7f0d6d1afb76eb2d  coremark.h
  ```

- `core_portme.c` / `core_portme.h` are the EEMBC POSIX port from the same
  release (used verbatim); `core_portme_posix_overrides.h` contains small
  shims added by this project so the benchmark builds and runs under gem5
  SE mode without host-only headers.
- Built by the top-level `benchmarks/Makefile` with
  `-DITERATIONS=1 -DPERFORMANCE_RUN=1` (one iteration; gem5 measures the
  branch behaviour, not the official CoreMark score).  The gem5 runs use
  `coremark_bin 0 0 0x66 10`.