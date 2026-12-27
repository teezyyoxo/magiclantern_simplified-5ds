# Suppress the first menu attempt during power transitions on 5DS.114.
include phase4/v22.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V23
