# V30 retains the original ML pre-init and the existing startup sequencer.
include phase4/v29.mk
build/init.o: CFLAGS += -Dboot_pre_init_task=v30_ml_pre_init
build/v10.o: CFLAGS += -DPRISM_5DS_V30
build/v10.o: phase4/early_owner.h
