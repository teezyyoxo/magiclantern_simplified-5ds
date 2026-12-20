# EOS 5DS 1.1.4 · Phase 4 offline task core

This opt-in build uses the existing ML entry, DIGIC 6 startup, cache code, linker script, font and outer loader. It replaces the normal application with one registered `ml_init` worker and one header callback. It has no ML menus, display driver, key handler, card I/O, property requests, modules or task overrides. Only eight firmware symbols are linked in the core. The stock outer loader still includes dual-DIGIC initialization and its error display. The pre-init hook switches off the shared lamp.

**Offline only.** The outer image contains executable startup code. There is no hardware result for this build. Keep both binaries off the card. The V7b startup incident, resource limits, second processor behavior and recovery remain open.

![Playback mode drawn by the ARM worker in emulation](task-preview.png)

The emulator supplied GUI mode 1. This 4× preview shows the 224 × 48 private RAM buffer with light pixels on a dark background. The camera display remains untested.

## Reproduce

Use the [V7 build environment](../README.md#v7b-restart-entry) with LF files, Linux Arm GNU 13.3.Rel1, GNU make, host GCC, Ghidra 12.2 and Python 3. The replay requires Python package `unicorn==2.1.4`. From the ML checkout, with the private Prism checkout beside it, run

```bash
export ARM_BINPATH="$(dirname "$(command -v arm-none-eabi-gcc)")"
export GHIDRA_HEADLESS="$(command -v analyzeHeadless)"
export PRISM_TREE="$(realpath ../prism)"
export ROM="$PRISM_TREE/research/5ds/roms/1.1.4/ROM1.BIN"
make -C platform/5DS.114 prism-phase4
make -C platform/5DS.114 prism-phase4-validate
make -C platform/5DS.114 prism-phase4-test
cd platform/5DS.114
(cd build/prism-phase4 && sha256sum -c SHA256SUMS)
python3 -B phase4/replay.py build/prism-phase4 --preview build/playback.pbm
```

The optional PBM path must be new. The other targets accept `PRISM_PHASE4_OUT` for a separate directory. The build runs in an isolated scratch tree. It verifies the ROM identity, ELF attributes, imports, registration tables, memory bounds, loader, checksum, transfer and Ghidra relocation before publishing. An existing different bundle is refused. A changed payload requires review of the linked code, layout and both pins in `verify.py`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `phase4.bin` | 3,264 | `f6dc6009758a58da2076f5d3fd2f9d3636a7c28e79d88ad3714611aec2699bc0` |
| `prism-phase4-offline.bin` | 7,008 | `a2bfe0d7f6e57a3b2a0929bde5ede7c6c185814a1fe969cc733f6cb3ace2daf6` |

## Interpretation

The ARM replay starts at `my_create_init_task` with a synthetic DryOS descriptor. It checks the 5,120-byte reservation, four original initialization arguments, lamp write and task creation call. It supplies the stock return values, then invokes the worker on a separate stack. It checks all pixels against a host raster of ML's font for playback, Canon menu and an unknown mode. It checks clipping, the final ready store, two simulated failures and an invalid worker argument. Six corruption controls cover both binary pins.

The replay neither executes a Canon scheduler nor predicts actual task timing. The renderer touches only the private buffer. There is no full-system emulation, physical display output or SD readback. The ordinary application build remains incomplete. Its candidate button numbers come from the 5DS.114 Thumb dispatch at `FE2FC7F8` and need physical confirmation. The full build uses `CONFIG_NO_BFNT` to avoid an unverified Canon font pointer.

## Application compile and link status

The standard 5DS.114 application compiles with Arm GNU 13.3.Rel1. In a clean LF checkout, use the environment above and run these commands from the ML root. The compile target builds the same inputs as the normal inner application link. The services test includes `prism-phase4-platform-test` and checks the local ROM. The other tests run isolated ARM fixtures under Unicorn.

```bash
export READELF=arm-none-eabi-readelf
make -C platform/5DS.114 -j4 prism-phase4-compile
make -C platform/5DS.114 prism-phase4-services-test
make -C platform/5DS.114 prism-phase4-io-test
make -C platform/5DS.114 prism-phase4-video-test
make -C platform/5DS.114 -j4 build/autoexec.bin
```

**The last command still fails at link time.** The compile target produced 112 top-level objects and zero compiler errors. The normal build also compiled the outer loader inputs. The linker initially reported 61 undefined names at 239 sites. After the first interface fixes it reported 45 names at 99 sites. File operations reduced that to 33 at 67 sites and memory services to 23 at 37 sites. No full 5DS image was produced. The existing TCC warning about extra memory for `adtg_gui` and the RWX segment warning remain.

| Remaining area | Names | Reported sites |
| --- | ---: | ---: |
| GUI, dialogs and startup keys | 8 | 11 |
| Properties and custom functions | 5 | 8 |
| Shared memory and ENGIO | 3 | 7 |
| Tasks and debug output | 3 | 3 |
| Clock and timers | 2 | 6 |
| Card and partition access | 2 | 2 |
| **Total** | **23** | **37** |

### File and memory tests

The 22 bindings are confined to the ordinary application. [The service table](services.py) pairs each symbol with stock 5DS.114 call sites. The object check verifies 47 new BL or BLX destinations and the Thumb bits or ARM veneers. [The ROM replay](test_services.py) executes the selected wrappers from the pinned local ROM. Lower-level file operations, locks, cache maintenance and resource callbacks are simulated. No card or camera is connected to the test.

- The stock sequence at FE0AEBFA creates, writes, closes, opens, reads, closes and removes the same file. FE4D4110 uses the 64-bit seek wrapper with the offset in R2/R3 and the origin on the stack. The test exercises A and B paths, short transfers, failure returns, file size and directory iteration.
- The stock heap runs on a synthetic 4 KiB arena. The test checks block splitting, exhaustion, accounting and coalescing. The DMA pair at FE0CB92A and FE0CB968 returns a 32-byte-aligned alias and recovers the original allocation for release. The selected allocation path returns zero on failure.
- The suite dispatchers use three slots starting at 5440. Tests check callback arguments, empty and two-chunk lists, and ordinary chunk addresses. Actual allocation ownership, scheduling, concurrent timeout behavior, ring buffers, cache coherence, media integrity and lower-level card access remain open.
- [The ML caller fixture](test_io.c) links the buffered read path and tests the suite logic with synthetic responses. It checks short reads, EOF, errors, invalid counts, failed allocations, empty or undersized chunks, matched release and a callback delivered after a timeout. The shared allocator now bounds the fallback index when SRM is unavailable.

### What the checks establish

- In addition to the file and memory checks, `check_platform.py` compares 18 object symbols, nine ARM veneers, 11 stock call sites, the seven GUI entries and four named VRAM reservations against the pinned firmware and reviewed constants. It also checks the allocator base and the two reporting objects' imports. Deliberate changes to a semaphore address and a VRAM address failed these checks. Calling conventions, buffer ownership and display behavior need independent validation.
- `test_video.c` exercises the real video property handler and recording guard in emulation. It checks the nominal rate and rounded integer for 29.97 and 59.94 fps, Live View and mode changes, null and truncated inputs, invalid rates, recovery and both recording flags. The 5DS build uses nominal property values only. It has no calibrated sensor clock or FPS override.
- The port defers optional work during recording. It leaves AF button reassignment, focus confirmation, HD DMA access, Canon front buffer control, SRM and dynamic range calibration unavailable. The standard application still contains unreviewed calls and inherited addresses. The eight imports and private renderer of the separate task core are unchanged.
- Two fresh task builds reproduced the pinned binaries. Both ELF files matched the earlier files after removing debug information. Use a fresh `PRISM_PHASE4_OUT` to preserve a previous archive if the publisher detects different files. The 80D.103 control linked, the V7k binaries reproduced byte for byte and the 18 V7k checks passed.

### Model references

[Canon's EOS 5DS specifications](https://www.usa.canon.com/support/p/eos-5ds) give the 1/8000 s limit and ±5 EV exposure range. The [Canon Camera Museum](https://global.canon/en/c-museum/product/dslr828.html) lists ±3 EV flash compensation. The [launch announcement](https://www.the-digital-picture.com/Press-Release/Canon-EOS-5Ds-and-5Ds-R.aspx) gives the 150,000-cycle rating. [DPReview's hardware review](https://www.dpreview.com/reviews/3179047006/canon-eos-5ds-sr/) documents the lack of a headphone jack. ML's `src/lens.c` maps 1/8000 s to raw code 160. The daylight matrix comes from model `0x80000382` in `modules/raw_video/mlv_rec/dng/camera_id.h`. The 11 ms sleep floor follows other DIGIC 6 ports and remains unmeasured on the 5DS.

Codex assisted with firmware analysis, implementation, tests and documentation in the personal fork.
