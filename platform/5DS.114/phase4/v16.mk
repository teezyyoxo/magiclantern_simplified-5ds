include phase4/v15.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V16
build/v10.o: phase4/abort_wait.h
