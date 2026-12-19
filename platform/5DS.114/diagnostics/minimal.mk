# Included after the platform/5DS.114/Makefile, in a fresh staging tree.
build/reboot.o: CFLAGS += -include diagnostics/loader-led.h -DPRISM_STAGE=$(STAGE)
ifeq ($(STAGE),4)
build/entry.o: AFLAGS += -march=armv7-r -marm -I. -DCONFIG_$(MODEL)_$(FW_VERSION)=1 -include diagnostics/inner-entry.h
else ifneq ($(filter 5 6 7 8 9 10 11 12 13 14,$(STAGE)),)
build/boot-d678.o: CFLAGS += -marm -include diagnostics/loader-led.h -DPRISM_STAGE=$(STAGE)
endif
BUILD_DATE := 2026-12-10
CFLAGS += -fdebug-prefix-map=$(CURDIR)=platform/5DS.114
.PHONY: diagnostic
diagnostic: build/autoexec.bin

ifneq ($(filter 13 14,$(STAGE)),)
build/boot_hooks.o: private hook_flags := -I. -DCONFIG_$(MODEL)_$(FW_VERSION)=1 -include diagnostics/loader-led.h -DPRISM_STAGE=$(STAGE)
endif
build/boot_hooks.o: diagnostics/boot_hooks.c | build
	$(CC) -Os -march=armv7-r -marm $(hook_flags) -c $< -o $@

inner_objects := build/entry.o build/boot-d678.o build/stubs.o build/cache.o build/boot_hooks.o
build/prism-core.elf: build/magiclantern.lds $(inner_objects)
	$(LD) -N -e _start -T $< $(inner_objects) -Map=build/prism-core.map -o $@

# This is a separate makefile in an isolated checkout. The caller suppresses
# the full application dependency and explicitly builds this minimal flat image.
build/prism-core.bin: build/prism-core.elf
	$(OBJCOPY) -O binary $< $@
