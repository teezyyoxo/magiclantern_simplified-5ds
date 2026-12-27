# Keep retirement after the first draw exclusive to the V24 profile.
include phase4/v23.mk
build/v10.o: CFLAGS += -DPRISM_5DS_V24
