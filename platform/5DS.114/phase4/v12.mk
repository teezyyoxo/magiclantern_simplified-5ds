include phase4/v11.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V12
build/v10.o: phase4/gui_wait.h
