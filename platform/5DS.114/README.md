# EOS 5DS • firmware 1.1.4

Project Prism builds on upstream Magic Lantern. This platform targets the 5DS with stock firmware 1.1.4, model ID 0x80000382. The 5DS R has a separate platform. The diagnostic images are removable SD autoboot experiments. Experimental labels v5 and v6a–c identify loader builds only. The owner observed v5 loader entry twice and could open the Canon menu afterward. Runtime signature validation, the transfer, receiver entry, DryOS hooks, GUI and photographic features await physical evidence.

## Build on the development Mac

From the Magic Lantern repository root, with its Project Prism research checkout alongside it:

```sh
gmake -C platform/5DS.114 prism-diagnostics
gmake -C platform/5DS.114 prism-validate
gmake -C platform/5DS.114 prism-test
```

Use GNU make, Arm GNU 13.3.Rel1, a host C compiler, Python 3 and Ghidra headless with a supported JDK. The Apple Silicon defaults select the Arm installer under /Applications and Homebrew Ghidra under /opt/homebrew. Set ARM_BINPATH, GHIDRA_HEADLESS or PRISM_TREE to absolute paths for a different installation. The local research inputs are research/5ds/roms/1.1.4/ROM1.BIN and research/5ds/artifacts/prism-v5-confirmed.bin. ROM and V5_BASELINE can override them.

The opt-in target stages the current source in a temporary tree and invokes the existing platform compiler, linker, objcopy and xor_chk rules. Five objects form the minimal inner ELF. The target recreates the v5 package byte for byte, then rebuilds each outer loader against the same inner bytes. Files appear under build/prism-v6/. Existing platform build products remain available. Repeating the command performs another clean build and compares every published ELF and binary. PRISM_OUT selects another output directory.

The four optional instrumentation sites in src/reboot.c expand only when the diagnostic build includes the platform LED header for reboot.o. The independently applicable Thumb branch encoder changes live in src/boot-d678.c. The standard build target and release camera list are unchanged. See [the changelog](CHANGELOG.md) for the scope of testing.

## Interpreting a hardware run

Each candidate starts with one short pulse and a dark gap. On separate runs, look for the following second group.

| Build | Second group | Evidence if observed |
|---|---|---|
| v6a-xor | One long | Footer and XOR checks passed |
| v6b-signature | Two short | The ROM signature matched before the copy |
| v6c-handoff | Long, then short | Copy and startup sequence reached the instructions immediately preceding the call to 0x001CC400 |

The handoff build deliberately blanks the LED before its pair and restores the on state afterward. Early stock fallbacks, ordinary Canon card activity and watchdog timing can complicate interpretation. A normal menu or ambiguous later activity does not identify where the code ran. Use the established spare FAT32 setup, keep the prior image available, and finish card writes and eject before removing the card. No boot-flag or FIR installation procedure is part of these experiments.

The companion Prism research repository owns research/5ds/notes/loader-2026-12-10.md (ROM map, fallback analysis and test ledger), research/5ds/artifacts/SHA256SUMS, and research/5ds/ghidra/PrismRelocCheck.java. The validator starts the linked core in a synthetic Ghidra memory model and checks its four generated branches. Camera startup and cache behavior remain untested there. Keep the inner payload pinned until there is hardware evidence at the transfer site.

The diagnostic implementation, validation and notes were developed with AI assistance for this fork. Upstream has specific disclosure and authorship restrictions for contributions. [Contribution guide](../../CONTRIBUTING.md) · [LLM policy](../../LLM_POLICY.md)
