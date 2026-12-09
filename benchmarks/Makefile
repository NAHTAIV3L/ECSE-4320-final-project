CC ?= gcc
CFLAGS ?= -O2 -g -march=x86-64 -mtune=generic -fno-if-conversion -fno-if-conversion2 \
          -fno-tree-loop-if-convert -fno-unroll-loops
# Dynamic linking: glibc's *static* startup path executes an instruction
# (0f3a38) that gem5's x86 decoder rejects, so the benchmarks are linked
# dynamically.  gem5 SE mode emulates the dynamic loader fine.
LDFLAGS ?=

BINS := branchmix loopmix ptrchase
COREMARK_SRC := $(wildcard coremark/core_*.c)
COREMARK_OBJ := $(COREMARK_SRC:.c=.o)

all: $(BINS) coremark_bin

branchmix: branchmix.c
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $<

loopmix: loopmix.c
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $<

ptrchase: ptrchase.c
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $<

COREMARK_DEFS := -DITERATIONS=1 -DPERFORMANCE_RUN=1 \
                 -DFLAGS_STR='"-O2 static"'

coremark/%.o: coremark/%.c
	$(CC) $(CFLAGS) $(COREMARK_DEFS) -Icoremark -c -o $@ $<

coremark_bin: $(COREMARK_OBJ)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(COREMARK_OBJ)

clean:
	rm -f $(BINS) coremark_bin $(COREMARK_OBJ)

.PHONY: all clean
