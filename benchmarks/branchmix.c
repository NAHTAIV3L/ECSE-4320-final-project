/*
 * branchmix: a controllable conditional-branch microbenchmark.
 *
 * Modes:
 *   random   - 50/50 unpredictable outcome
 *   biased   - p% taken (default 90), easy for any 2-bit counter
 *   pattern  - a repeating 8-bit pattern; 2-bit counters cannot learn it,
 *              global-history predictors can
 *   phase    - alternates between 5% and 95% taken every quarter
 *
 * Each iteration executes exactly one data-dependent conditional branch.  The
 * two paths call noinline functions so that the compiler cannot turn the
 * branch into a cmov.  All work is folded into a volatile sink.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

volatile uint64_t sink;

enum mode { MODE_RANDOM, MODE_BIASED, MODE_PATTERN, MODE_PHASE };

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

__attribute__((noinline)) static void
path_a(uint64_t v)
{
    sink = (sink * 33u) ^ (v + 0x9e3779b97f4a7c15ULL);
}

__attribute__((noinline)) static void
path_b(uint64_t v)
{
    sink = (sink * 31u) + (v ^ 0xd6e8feb86659fd93ULL);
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

static int
parse_mode(const char *s, enum mode *out)
{
    if (strcmp(s, "random") == 0) {
        *out = MODE_RANDOM;
    } else if (strcmp(s, "biased") == 0) {
        *out = MODE_BIASED;
    } else if (strcmp(s, "pattern") == 0) {
        *out = MODE_PATTERN;
    } else if (strcmp(s, "phase") == 0) {
        *out = MODE_PHASE;
    } else {
        return 0;
    }
    return 1;
}

int
main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr,
                "usage: %s <random|biased|pattern|phase> <iterations> "
                "[bias_percent] [seed]\n", argv[0]);
        return 1;
    }

    enum mode mode;
    uint64_t iters, bias = 90, seed = 0x123456789abcdefULL;
    if (!parse_mode(argv[1], &mode))
        return 1;
    if (!parse_u64(argv[2], &iters))
        return 1;
    if (argc > 3)
        parse_u64(argv[3], &bias);
    if (argc > 4)
        parse_u64(argv[4], &seed);

    /* 00110101 repeated: 4 transitions per 8 branches. */
    const unsigned pattern = 0x35u;
    uint64_t rng = seed;
    uint64_t phase_len = iters / 4 + 1;

    /* The mode dispatch is outside the hot loop so that the loop contains
     * exactly one intentional conditional branch plus the loop-backedge. */
#define RUN_LOOP(EXPR)                                                     \
    do {                                                                   \
        for (uint64_t i = 0; i < iters; ++i) {                             \
            uint64_t r = xorshift64(&rng);                                 \
            int cond = (EXPR);                                             \
            if (cond)                                                      \
                path_a(r);                                                 \
            else                                                           \
                path_b(r);                                                 \
        }                                                                  \
    } while (0)

    switch (mode) {
      case MODE_RANDOM:
        RUN_LOOP((int)(r & 1));
        break;
      case MODE_BIASED:
        RUN_LOOP((int)((r % 100u) < bias));
        break;
      case MODE_PATTERN:
        RUN_LOOP((int)((pattern >> (i & 7u)) & 1u));
        break;
      case MODE_PHASE: {
        RUN_LOOP((int)((r % 100u) < (((i / phase_len) & 1u) ? 5u : 95u)));
        break;
      }
      default:
        return 1;
    }
#undef RUN_LOOP

    printf("branchmix mode=%s iters=%llu bias=%llu sink=%llu\n",
           argv[1], (unsigned long long)iters, (unsigned long long)bias,
           (unsigned long long)sink);
    return 0;
}
