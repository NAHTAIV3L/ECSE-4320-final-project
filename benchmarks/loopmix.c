/*
 * loopmix: loop-backedge microbenchmarks.
 *
 * Modes:
 *   fixed    - fixed inner trip count (64)
 *   short    - very short inner loops (4 iterations)
 *   variable - data-dependent inner trip count (8..64), which defeats a
 *              fixed-iteration-count loop predictor
 *   deep     - three nested loops with fixed trip counts
 *   indep    - fixed-trip inner loop with four independent accumulator
 *              chains, so the loop-exit misprediction is not hidden behind a
 *              loop-carried dependency
 *
 * The loop body is only arithmetic plus a volatile store, so the conditional
 * branches in the dynamic instruction stream are dominated by loop backedges.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

volatile uint64_t sink;

static inline uint64_t
xorshift64(uint64_t *s)
{
    uint64_t x = *s;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    *s = x;
    return x;
}

static int
parse_u64(const char *s, uint64_t *out)
{
    char *end;
    unsigned long long v = strtoull(s, &end, 0);
    if (*s == '\0' || *end != '\0')
        return 0;
    *out = v;
    return 1;
}

int
main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s <fixed|short|variable|deep> "
                        "<outer_iterations> [seed]\n", argv[0]);
        return 1;
    }

    const char *mode = argv[1];
    uint64_t outer, seed = 0x123456789abcdefULL;
    if (!parse_u64(argv[2], &outer))
        return 1;
    if (argc > 3)
        parse_u64(argv[3], &seed);
    uint64_t rng = seed;

    if (strcmp(mode, "fixed") == 0) {
        for (uint64_t o = 0; o < outer; ++o) {
            for (uint64_t i = 0; i < 64; ++i) {
                sink = sink * 6364136223846793005ULL + i + o;
            }
        }
    } else if (strcmp(mode, "short") == 0) {
        for (uint64_t o = 0; o < outer; ++o) {
            for (uint64_t i = 0; i < 4; ++i) {
                sink = sink * 6364136223846793005ULL + i + o;
            }
        }
    } else if (strcmp(mode, "variable") == 0) {
        for (uint64_t o = 0; o < outer; ++o) {
            uint64_t trips = 8 + (xorshift64(&rng) % 57u);
            for (uint64_t i = 0; i < trips; ++i) {
                sink = sink * 6364136223846793005ULL + i + o;
            }
        }
    } else if (strcmp(mode, "indep") == 0) {
        uint64_t a = 0, b = 1, c = 2, d = 3;
        for (uint64_t o = 0; o < outer; ++o) {
            for (uint64_t i = 0; i < 64; ++i) {
                /* Four independent accumulator chains: the loop backedge is
                 * the only serialising operation. */
                a += i + o;
                b ^= i * 2654435761u;
                c += (i << 3) ^ o;
                d -= i * 40503u;
            }
            sink = a + b + c + d;
        }
    } else if (strcmp(mode, "deep") == 0) {
        for (uint64_t a = 0; a < outer; ++a) {
            for (uint64_t b = 0; b < 32; ++b) {
                for (uint64_t c = 0; c < 16; ++c) {
                    sink = sink * 6364136223846793005ULL + a + b + c;
                }
            }
        }
    } else {
        fprintf(stderr, "unknown mode: %s\n", mode);
        return 1;
    }

    printf("loopmix mode=%s outer=%llu sink=%llu\n", mode,
           (unsigned long long)outer, (unsigned long long)sink);
    return 0;
}
