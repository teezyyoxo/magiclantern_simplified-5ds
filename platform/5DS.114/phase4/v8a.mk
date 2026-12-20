# Used only in the isolated staging directory. Keep PRISM_TASK_CORE
# off reboot.o so the ordinary product and exact firmware guard is present.
BUILD_DATE := v8a
CFLAGS += -ffile-prefix-map=$(CURDIR)=platform/5DS.114
build/stubs.o: AFLAGS += -DPRISM_TASK_CORE -DMAIN_FIRMWARE_ADDR=$(MAIN_FIRMWARE_ADDR)
build/v8a.o: phase4/v8a.c | build
	$(CC) $(CFLAGS) $(INCLUDE_ARGS) -DPRISM_TASK_CORE -marm -c $< -o $@

v8a_objects := build/entry.o build/boot-d678.o build/stubs.o build/cache.o build/v8a.o
build/v8a.elf: build/magiclantern.lds $(v8a_objects)
	$(LD) -N -e _start -T $< $(v8a_objects) -Map=build/v8a.map -o $@
build/v8a.bin: build/v8a.elf
	$(OBJCOPY) -O binary $< $@
