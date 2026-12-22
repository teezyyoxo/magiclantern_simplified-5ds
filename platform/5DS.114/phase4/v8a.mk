# Used only in the isolated staging directory. Keep PRISM_TASK_CORE
# off reboot.o so the ordinary product and exact firmware guard is present.
V8_PROFILE ?= v8a
BUILD_DATE := $(V8_PROFILE)
ifeq ($(V8_PROFILE),v8b)
build/v8b.o: CFLAGS += -DPRISM_V8B
endif
CFLAGS += -ffile-prefix-map=$(CURDIR)=platform/5DS.114
build/stubs.o: AFLAGS += -DPRISM_TASK_CORE -DMAIN_FIRMWARE_ADDR=$(MAIN_FIRMWARE_ADDR)
build/$(V8_PROFILE).o: phase4/v8a.c | build
	$(CC) $(CFLAGS) $(INCLUDE_ARGS) -DPRISM_TASK_CORE -marm -c $< -o $@

v8_objects := build/entry.o build/boot-d678.o build/stubs.o build/cache.o build/$(V8_PROFILE).o
build/$(V8_PROFILE).elf: build/magiclantern.lds $(v8_objects)
	$(LD) -N -e _start -T $< $(v8_objects) -Map=build/$(V8_PROFILE).map -o $@
build/$(V8_PROFILE).bin: build/$(V8_PROFILE).elf
	$(OBJCOPY) -O binary $< $@
