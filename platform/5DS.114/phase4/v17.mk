include phase4/v16.mk
build/v10.o build/gui.o: CFLAGS += -DPRISM_5DS_V17
build/v10.o: phase4/media_hold.h
