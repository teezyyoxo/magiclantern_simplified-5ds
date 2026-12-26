include phase4/v13.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V14
build/v10.o: phase4/shutdown_guard.h
