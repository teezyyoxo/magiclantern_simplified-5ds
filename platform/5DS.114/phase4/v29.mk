# V29 normal callback ownership, limited to this application profile.
include phase4/v28.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V29
build/v10.o: phase4/callback_owner.h
