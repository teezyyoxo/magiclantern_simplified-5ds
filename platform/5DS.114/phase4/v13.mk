include phase4/v12.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V13
build/v10.o: phase4/idle_shutdown.h
