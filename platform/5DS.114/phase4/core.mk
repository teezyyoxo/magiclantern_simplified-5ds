# Invoked in a fresh temporary tree only, after the platform Makefile.
BUILD_DATE := phase4
CFLAGS += -DPRISM_TASK_CORE -ffile-prefix-map=$(CURDIR)=platform/5DS.114
build/stubs.o: AFLAGS += -DPRISM_TASK_CORE -DMAIN_FIRMWARE_ADDR=$(MAIN_FIRMWARE_ADDR)
build/phase4.o: phase4/core.c | build
	$(CC) $(CFLAGS) $(INCLUDE_ARGS) -marm -c $< -o $@

# The inner image supplies its own RAM-only disp_set_pixel. The outer
# wrapper links the original error display implementation separately.
phase4_objects := build/entry.o build/boot-d678.o build/stubs.o build/cache.o \
                  build/phase4.o build/font_direct.o build/strlen.o build/gcc-libgcc.a
build/phase4.elf: build/magiclantern.lds $(phase4_objects)
	$(LD) -N -e _start -T $< $(phase4_objects) -Map=build/phase4.map -o $@
build/phase4.bin: build/phase4.elf
	$(OBJCOPY) -O binary $< $@
