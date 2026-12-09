# Processed results summary

## Main suite MPKI

| workload | local | bimode | bimode_loop | tournament | tage | ltage |
|---|---|---|---|---|---|---|
| branchmix_random | 19.18 | 19.33 | 19.32 | 19.16 | 19.02 | 19.00 |
| branchmix_biased | 37.86 | 29.75 | 32.22 | 29.75 | 27.59 | 27.90 |
| branchmix_pattern | 22.14 | 9.56 | 9.56 | 0.90 | 0.82 | 0.81 |
| branchmix_phase | 28.42 | 22.01 | 24.13 | 21.86 | 20.52 | 20.69 |
| loop_fixed | 2.86 | 3.04 | 1.19 | 2.85 | 0.89 | 0.89 |
| loop_short | 27.83 | 1.39 | 1.40 | 1.18 | 1.07 | 1.06 |
| loop_variable | 7.17 | 6.89 | 7.54 | 6.63 | 6.23 | 6.23 |
| loop_indep | 2.81 | 2.99 | 1.18 | 2.81 | 0.88 | 0.88 |
| loop_deep | 8.86 | 9.34 | 3.09 | 8.84 | 2.49 | 2.29 |
| coremark | 12.59 | 9.55 | 9.36 | 6.89 | 1.89 | 1.76 |
| ptrchase | 25.13 | 19.25 | 20.98 | 19.03 | 17.86 | 18.14 |

## Main suite IPC

| workload | local | bimode | bimode_loop | tournament | tage | ltage |
|---|---|---|---|---|---|---|
| branchmix_random | 1.280 | 1.278 | 1.279 | 1.281 | 1.283 | 1.283 |
| branchmix_biased | 0.477 | 0.588 | 0.579 | 0.586 | 0.602 | 0.599 |
| branchmix_pattern | 1.544 | 1.827 | 1.827 | 2.150 | 2.154 | 2.154 |
| branchmix_phase | 0.552 | 0.668 | 0.659 | 0.668 | 0.683 | 0.681 |
| loop_fixed | 0.837 | 0.836 | 0.836 | 0.837 | 0.838 | 0.838 |
| loop_short | 0.761 | 0.907 | 0.907 | 0.909 | 0.909 | 0.910 |
| loop_variable | 0.888 | 0.875 | 0.873 | 0.875 | 0.877 | 0.877 |
| loop_indep | 2.637 | 2.628 | 2.746 | 2.640 | 2.762 | 2.767 |
| loop_deep | 0.780 | 0.778 | 0.778 | 0.780 | 0.780 | 0.781 |
| coremark | 1.404 | 1.436 | 1.458 | 1.504 | 1.712 | 1.718 |
| ptrchase | 0.140 | 0.144 | 0.143 | 0.144 | 0.144 | 0.144 |

## Main suite accuracy

| workload | local | bimode | bimode_loop | tournament | tage | ltage |
|---|---|---|---|---|---|---|
| branchmix_random | 0.8432 | 0.8410 | 0.8411 | 0.8416 | 0.8423 | 0.8424 |
| branchmix_biased | 0.9630 | 0.9596 | 0.9561 | 0.9597 | 0.9616 | 0.9615 |
| branchmix_pattern | 0.7815 | 0.8912 | 0.8912 | 0.9886 | 0.9896 | 0.9897 |
| branchmix_phase | 0.9677 | 0.9628 | 0.9594 | 0.9630 | 0.9646 | 0.9646 |
| loop_fixed | 0.9799 | 0.9785 | 0.9911 | 0.9797 | 0.9933 | 0.9933 |
| loop_short | 0.9493 | 0.9906 | 0.9906 | 0.9920 | 0.9928 | 0.9928 |
| loop_variable | 0.9659 | 0.9646 | 0.9615 | 0.9662 | 0.9675 | 0.9676 |
| loop_indep | 0.9796 | 0.9782 | 0.9911 | 0.9794 | 0.9932 | 0.9933 |
| loop_deep | 0.9456 | 0.9420 | 0.9773 | 0.9445 | 0.9815 | 0.9829 |
| coremark | 0.9507 | 0.9593 | 0.9589 | 0.9685 | 0.9892 | 0.9899 |
| ptrchase | 0.9639 | 0.9602 | 0.9571 | 0.9606 | 0.9620 | 0.9618 |

## Main suite squashed insts / kinst

| workload | local | bimode | bimode_loop | tournament | tage | ltage |
|---|---|---|---|---|---|---|
| branchmix_random | 581.98 | 584.55 | 584.19 | 580.20 | 575.60 | 575.15 |
| branchmix_biased | 2196.81 | 2742.12 | 2797.34 | 2751.47 | 2612.87 | 2618.30 |
| branchmix_pattern | 394.10 | 167.84 | 167.92 | 31.41 | 29.19 | 28.99 |
| branchmix_phase | 1712.63 | 1916.91 | 1966.08 | 1913.33 | 1835.58 | 1837.57 |
| loop_fixed | 45.83 | 49.13 | 39.98 | 43.87 | 31.97 | 31.82 |
| loop_short | 3186.77 | 47.38 | 47.51 | 41.22 | 38.28 | 38.09 |
| loop_variable | 141.99 | 277.75 | 284.36 | 288.16 | 264.38 | 267.43 |
| loop_indep | 67.10 | 70.41 | 39.61 | 65.12 | 31.54 | 31.40 |
| loop_deep | 138.57 | 147.36 | 103.01 | 133.50 | 83.09 | 81.80 |
| coremark | 358.61 | 286.88 | 254.07 | 223.78 | 59.11 | 55.70 |
| ptrchase | 1420.74 | 1374.95 | 1448.90 | 1366.24 | 1309.38 | 1322.10 |

## Storage (bits)

- local: 26,624 bits (3.25 KiB)
- bimode: 49,165 bits (6.00 KiB)
- bimode_loop: 70,029 bits (8.55 KiB)
- tournament: 59,403 bits (7.25 KiB)
- tage: 71,168 bits (8.69 KiB)
- ltage: 300,544 bits (36.69 KiB)

## BiMode+Loop vs BiMode (main suite)

| workload | MPKI bimode | MPKI +Loop | Δ% | IPC Δ% |
|---|---|---|---|---|
| branchmix_random | 19.33 | 19.32 | -0.1% | +0.0% |
| branchmix_biased | 29.75 | 32.22 | +8.3% | -1.4% |
| branchmix_pattern | 9.56 | 9.56 | +0.0% | +0.0% |
| branchmix_phase | 22.01 | 24.13 | +9.6% | -1.3% |
| loop_fixed | 3.04 | 1.19 | -60.8% | +0.0% |
| loop_short | 1.39 | 1.40 | +0.2% | +0.0% |
| loop_variable | 6.89 | 7.54 | +9.4% | -0.2% |
| loop_indep | 2.99 | 1.18 | -60.7% | +4.5% |
| loop_deep | 9.34 | 3.09 | -66.9% | +0.0% |
| coremark | 9.55 | 9.36 | -1.9% | +1.5% |
| ptrchase | 19.25 | 20.98 | +9.0% | -0.3% |
