# EOS 5DS • firmware 1.1.4

Project Prism builds on upstream Magic Lantern. This platform targets the 5DS with stock firmware 1.1.4, model ID 0x80000382. The 5DS R has a separate platform. The diagnostic images are removable SD autoboot experiments. V5 and V6a–c are experimental diagnostic identifiers independent of Magic Lantern release versions. The owner observed v5 loader entry twice and could open the Canon menu afterward. V6 is complete through the outer pre-transfer checkpoint. Inner execution, DryOS hooks, GUI and photographic features await physical evidence.

## Build on the development Mac

Run these checks from the Magic Lantern root against the existing `platform/5DS.114/build/prism-v6/` outputs and the adjacent Prism checkout. Neither command rebuilds the images.

```sh
gmake -C platform/5DS.114 prism-validate
gmake -C platform/5DS.114 prism-test
```

For a separate clean reproduction, the opt-in build command is `gmake -C platform/5DS.114 prism-diagnostics`. Keep the read-only hardware archive outside all build and output directories.

Use GNU make, Arm GNU 13.3.Rel1, a host C compiler, Python 3 and Ghidra headless with a supported JDK. The Apple Silicon defaults select the Arm installer under /Applications and Homebrew Ghidra under /opt/homebrew. Set ARM_BINPATH, GHIDRA_HEADLESS or PRISM_TREE to absolute paths for a different installation. The local research inputs are research/5ds/roms/1.1.4/ROM1.BIN and research/5ds/artifacts/prism-v5-confirmed.bin. Set `ROM` to override the ROM path for validation and tests. The build also accepts `V5_BASELINE` for the reference package.

The opt-in target stages the current source in a temporary tree and invokes the existing platform compiler, linker, objcopy and xor_chk rules. Five objects form the minimal inner ELF. The target recreates the v5 package byte for byte, then rebuilds each outer loader against the same inner bytes. Files appear under build/prism-v6/. Existing platform build products remain available. Repeating the command performs another clean build and compares every published ELF and binary. PRISM_OUT selects another output directory.

The validator checks the ROM identity, ELF entries, package contents, footer/XOR and placement of the outer markers. Ghidra executes the linked patcher in synthetic RAM and checks the four relocated branch targets. It stops at the first cache synchronization call. Physical cache behavior and subsequent camera startup are outside this test. The six regressions exercise malformed ROM and ELF inputs, inner payload identity, XOR corruption, XOR-neutral package changes and Thumb BLX alignment.

The four optional instrumentation sites in src/reboot.c expand only when the diagnostic build includes the platform LED header for reboot.o. The independently applicable Thumb branch encoder changes live in src/boot-d678.c. The standard build target and release camera list are unchanged. See [the changelog](CHANGELOG.md) for the scope of testing.

## Interpreting a hardware run

Each candidate starts with one short pulse and a dark gap. The owner reported PASS and normal Canon boot for each of the three tests on December 10, 2026.

| Build | Second group | Confirmed checkpoint | Owner video |
|---|---|---|---|
| v6a-xor | One long | Footer and XOR checks passed | `IMG_6786.MOV` |
| v6b-signature | Two short | The ROM signature matched before the copy | `IMG_6787.MOV` |
| v6c-handoff | Long, then short | Copy and startup sequence reached the instructions immediately preceding the call to `0x001CC400` | `IMG_6788.MOV` |

The handoff build deliberately blanks the LED before its pair and restores the on state afterward. Early stock fallbacks, ordinary Canon card activity and watchdog timing can complicate interpretation. A normal menu or ambiguous later activity does not identify where the code ran. Use the established spare FAT32 setup, keep the prior image available, and finish card writes and eject before removing the card. No boot-flag or FIR installation procedure is part of these experiments.

The companion Prism research repository owns research/5ds/notes/loader-2026-12-10.md (ROM map, fallback analysis and test ledger), research/5ds/artifacts/SHA256SUMS, and research/5ds/ghidra/PrismRelocCheck.java. All three V6 images embed the same 1,344-byte inner payload as V5. V6c emits its marker in the caller. The linked code then loads the destination into R3 and issues `BLX r3`. The marker alone establishes neither execution of that call nor arrival at the destination. The next planned diagnostic, V7a, requires a distinguishable marker from the inner payload’s linked `_start` at `0x001CC400`.

The diagnostic implementation, validation and notes were developed with AI assistance for this fork. Upstream has specific disclosure and authorship restrictions for contributions. [Contribution guide](../../CONTRIBUTING.md) · [LLM policy](../../LLM_POLICY.md)
