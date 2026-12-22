include phase4/v10.mk
build/v10.o: CFLAGS += -DPRISM_5DS_PASSIVE
build/v10.o: phase4/passive.h
