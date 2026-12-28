# V31 records the source slot on both GUI receive paths.
include phase4/v30.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V31
build/v10.o: phase4/stop_records.h
