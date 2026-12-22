# Only used in a private build tree by build_v9.py.
ML_SRC_EXTRA_OBJS += $(BUILD_DIR)/v9.o
include Makefile

CFLAGS += -ffile-prefix-map=$(CURDIR)=platform/5DS.114
build/boot-d678.o: CFLAGS += -Dboot_pre_init_task=v9_pre_init -Dboot_post_init_task=v9_post_init
build/v9.o: phase4/v9.c | build
	$(CC) $(CFLAGS) $(INCLUDE_ARGS) -DPRISM_V9 -marm -c $< -o $@
