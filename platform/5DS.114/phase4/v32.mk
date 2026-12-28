# V32 leaves the GUI to Canon after an incomplete property manager start.
include phase4/v31.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V32
