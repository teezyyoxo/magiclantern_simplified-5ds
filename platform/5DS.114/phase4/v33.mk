# V33 measures the untracked stock path with V32 application behavior.
include phase4/v32.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V33
