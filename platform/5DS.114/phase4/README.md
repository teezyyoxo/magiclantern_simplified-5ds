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

Codex assisted with implementation, tests and documentation in the personal fork.
