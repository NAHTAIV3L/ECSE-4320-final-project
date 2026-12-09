/*
 * ptrchase: latency-bound pointer-chasing workload with a data-dependent
 * conditional branch.
 *
 * The array is much larger than the modelled L2, so each chase step is a main
 * memory access.  The branch outcome is derived from a pseudo-random key
 * stored in each node, which makes it essentially unpredictable.  This
 * workload is useful as a counter-example: branch-predictor improvements
 * change the misprediction count but barely move IPC/execution time because
 * the loop is limited by memory latency, not by the front end.
 *
 * usage: ptrchase <nodes(log2)> <steps>
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct node
{
    uint64_t next;
    uint64_t key;
    uint64_t pad[6]; /* 64-byte node -> one cache line */
};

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

int
main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s <log2(nodes)> <steps>\n", argv[0]);
        return 1;
    }

    unsigned log_nodes = (unsigned)strtoul(argv[1], NULL, 0);
    uint64_t steps = strtoull(argv[2], NULL, 0);
    if (log_nodes < 8 || log_nodes > 22)
        return 1;

    const uint64_t n = 1ULL << log_nodes;
    struct node *nodes = malloc(n * sizeof(*nodes));
    if (!nodes)
        return 1;

    uint64_t rng = 0x9e3779b97f4a7c15ULL;
    /* Random permutation via a simple Fisher-Yates shuffle of the indices. */
    uint64_t *order = malloc(n * sizeof(*order));
    if (!order)
        return 1;
    for (uint64_t i = 0; i < n; ++i)
        order[i] = i;
    for (uint64_t i = n - 1; i > 0; --i) {
        uint64_t j = xorshift64(&rng) % (i + 1);
        uint64_t t = order[i];
        order[i] = order[j];
        order[j] = t;
    }
    for (uint64_t i = 0; i < n; ++i) {
        struct node *nd = &nodes[order[i]];
        nd->next = order[(i + 1) % n];
        nd->key = xorshift64(&rng);
    }
    free(order);

    uint64_t idx = 0;
    for (uint64_t s = 0; s < steps; ++s) {
        struct node *nd = &nodes[idx];
        /* Unpredictable, data-dependent branch. */
        if (nd->key & 1) {
            sink += nd->key;
        } else {
            sink ^= nd->key;
        }
        idx = nd->next;
    }

    printf("ptrchase nodes=2^%u steps=%llu sink=%llu\n", log_nodes,
           (unsigned long long)steps, (unsigned long long)sink);
    return 0;
}
