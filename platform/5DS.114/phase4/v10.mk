# Isolated build tree populated by build_v10.py.
ML_SRC_EXTRA_OBJS += $(BUILD_DIR)/v10.o
include Makefile

CFLAGS += -ffile-prefix-map=$(CURDIR)=platform/5DS.114
build/boot-d678.o: CFLAGS += -Dboot_post_init_task=v10_post_init
build/gui.o build/init.o: CFLAGS += -DPRISM_5DS_V10
build/v10.o: phase4/v10.c phase4/static_menu.c build/v10-shoot.inc | build
	$(CC) $(CFLAGS) $(INCLUDE_ARGS) -Ibuild -DPRISM_5DS_V10 -marm -fstack-usage -c $< -o $@
