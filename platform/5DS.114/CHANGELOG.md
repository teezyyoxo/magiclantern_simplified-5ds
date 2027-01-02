# EOS 5DS 1.1.4 port history

## 2026-12-09 • Acquisition

The owner ran a third-party SD dumper and obtained a 32 MiB ROM1 image. Prism's acquisition record identifies its provenance and digest.

## 2026-12-10 • Minimal boot and hardware entry

- v1 linked an isolated boot ELF. The port records the Canon entry at 0xFE0A0000, the 0x001CC400 restart region, the signature 0x3CD7C83B, the early cstart and init-task addresses, and the bzero32, create_init_task, msleep and task_create veneers. Other inherited stub names still need individual verification.
- v2 corrected the aligned Thumb-to-ARM BLX displacement. v3 preserved the cstart B.W and used two volatile halfword stores at each patch site. These shared encoder changes have offline coverage on 5DS.114. Cross-camera runtime behavior is unverified.
- v4 packaged the minimal inner payload with post-init diagnostics. Hardware results were inconclusive.
- v5 produced the programmed five-flash outer-entry pattern twice, as reported from the owner's video. The camera booted normally and the Canon menu opened. Later activity could not be attributed to the post-init hook.
- v6a, v6b and v6c isolate XOR success, ROM signature success and the pre-transfer checkpoint respectively. The three candidates retain the identical v5 inner image.
- Added isolated build, offline ELF/package and branch checks, clean-build comparison and six validator regressions. The diagnostic-only target scopes the LED instructions to this platform. An earlier exFAT preparation failed with a missing exfat_sum tool. Uppercase filename effects remain undetermined. Broader camera regression coverage remains open.

## 2026-12-11 • V6 outer-loader closeout

The owner confirmed the December 10 runs on the EOS 5DS with stock firmware 1.1.4. V6a passed the footer and XOR checks, V6b passed the firmware signature check, and V6c reached the pre-transfer marker. Canon booted normally after each run. The [platform README](README.md#interpreting-a-hardware-run) identifies the videos. Prism maintains the permanent archive manifest and hardware ledger.

V6c emits its marker before the address load and indirect call targeting `0x001CC400`. Execution at that address and successful ML initialization remain unconfirmed. The next planned experiment is V7a at inner `_start`.

## 2026-12-11 • V7a inner entry (offline)

- Added an opt-in [V7a build and validation path](README.md#v7a-inner-entry) for this fork. Only the isolated diagnostic entry object receives the platform assembly macro. The outer handoff site contains a label without a pulse sequence.
- Verified two clean builds, the synthetic ARM handoff and relocated branches, six new regressions and the V5/V6 package identities. The host checksum helper still warns about its error-message format and the linked images have RWX load segments.
- This fork’s assembly, tooling, checks and documentation were produced with AI assistance under the disclosure in the platform README.

## 2026-12-11 • V7a hardware pass

The owner recorded the inner entry pair at card insertion (`IMG_6803.MOV`) and at power-on with the SD installed (`IMG_6804.MOV`). Canon sensor cleaning and menu access followed. The SD file matched the reviewed V7a package byte for byte. The marker confirms execution at ARM `_start` before the branch to `copy_and_restart()`. Later ML initialization remains unconfirmed.

## 2026-12-18 • V7b restart entry

- Added [opt-in V7b targets](README.md#v7b-restart-entry) with an ARM marker in the naked destination before BSS initialization. Preserved the V7a path and the stage 4 outer pulse.
- Added linked validation, synthetic and package regressions, and a local integrity manifest. Four clean Arm GNU builds reproduced both binaries, ELFs, maps and SHA256SUMS. All 14 V7b, six V6, six V7a and 13 Prism tests passed with Ghidra 12.2.
- The linked V7b image puts the reservation word before the relocation buffer. Updated the BSS and relocation checks and pinned both reviewed digests. The marker precedes the first zero store. The owner subsequently reported a sustained red lamp and failure to boot with the SD installed. Hardware tests are suspended. The recorded short–long–short group ends four frames before sustained red. The SD file still lacks an independent readback. The linked review found no V7b-specific fault. See the Prism hardware ledger.
- Non-diagnostic boot objects matched after stripping debug information. The ordinary loader with fixed banner and V5 core was identical before and after the change. The full application still fails on undefined `PLAY_MODE` in console compilation on both trees. RWX linker warnings remain.
- AI-assisted code, tests and documentation for this fork. Follow the upstream LLM policy before proposing any contribution.

## 2026-12-18 • V7c BSS completion

- Moved the [opt-in marker](README.md#v7c-bss-completion) past the last BSS store for stage 6. The new long–short–short group keeps the V7b delay, core size, BSS bounds and relocation base. V7b remains a separate target.
- Three clean builds matched. All 53 tests passed including 14 V7c tests. The retained V5 through V7b packages matched. A separate Ghidra negative control rejected marker entry after just 127 stores. The ordinary application retains the existing `PLAY_MODE` error.
- The owner recorded two long–short–short groups of 31, 11 and 11 lit frames each, followed by Canon sensor cleaning and responsive menus at power-on. The owner confirmed normal shutdown without battery removal. Independent SD readback and post-init attribution remain open.
- AI-assisted diagnostics, tests, video analysis and documentation for this fork.

## 2026-12-18 • V7d startup copies

- Added the [opt-in V7d marker](README.md#v7d-startup-copies) after both copies. The memory layout, total delay and stage 4 outer loader are unchanged.
- Three clean builds matched, and all 67 tests passed. A shortened first copy and a skipped second copy were rejected in separate emulator checks. V5 through V7c binaries matched.
- The recording shows two short–short–long groups with 11, 11 and 31 lit frames each and nine dark frames after each pulse. The lamp cleared and Canon reached sensor cleaning and SET UP4. The owner confirmed normal shutdown without battery removal.
- Independent card readback and hardware confirmation of the later branch edits and post-init hook remain open. The V7b incident remains unresolved.
- AI-assisted diagnostics, tests, video analysis and documentation for this fork.

## 2026-12-19 • V7e branch patching

- Added an [opt-in long–short–long marker](README.md#v7e-branch-patching) after all four RAM branch edits and before inner cache synchronization. The marker size, total delay and memory layout remain the same as V7d.
- Three builds matched. All 81 offline tests passed, including 14 V7e checks. Validation rejected temporary copies with missing calls or an incorrect destination. V6 through V7d packages were unchanged.
- The owner recorded long–short–long twice, with 32/11/39 and 31/11/39 lit frames. Each gap lasted nine frames. The last pulse ran longer than the first both times despite equal programmed delays. The lamp cleared, Canon menus responded and the shutdown sequence looked normal. The owner confirmed a pass. No separate readback record was supplied.
- AI-assisted source, tests, video analysis and documentation. The V7b incident remains open.

## 2026-12-19 • V7f cache return

- Added an [opt-in short–long–long marker](README.md#v7f-cache-return) immediately after the inner cache call. No changes to the default boot objects after stripping debug data or to the fixed-input loader.
- Three clean builds matched. All 95 tests across Prism and the ML diagnostics passed. Five additional Ghidra controls rejected missed calls, incomplete cache processing and an incorrect Thumb destination. V5–V7e packages reproduced.
- The ordinary application build still fails on undefined `PLAY_MODE`. Further missing definitions include button events and bitmap font tables. The diagnostic does not link the full application.
- Observed short–long–long after insertion, with 11, 31 and 31 lit frames. The last light cleared at 9.053 s. The owner did not test power-on, shutdown or SD readback for V7f.
- AI-assisted code, tests, video analysis and documentation.

## 2026-12-19 • V7g relocated startup

- Added the [long–long–short diagnostic](README.md#v7g-relocated-startup) at the existing call from relocated startup. The marker avoids stack writes. The linker moved the relocation buffer four bytes earlier within the same BSS bounds.
- Three clean builds matched and all 109 tests passed. Five additional emulator controls rejected missing or incorrect calls, lost Thumb state and register corruption. Older packages reproduced. Ordinary boot objects matched after stripping debug data.
- V7g passed. Video shows long–long–short at insertion with 31, 31 and 11 lit frames. The lamp cleared at 7.670 s. The owner separately confirmed normal power-on, shutdown and successful SD readback. No independent card comparison was available.
- The full application still stops on undefined `PLAY_MODE`. AI-assisted source, tests, video analysis and documentation.

## 2026-12-19 • V7h task creation wrapper

- Added an opt-in [four-pulse marker](README.md#v7h-task-creation-wrapper) before the first memory check in `my_create_init_task()`. It preserves all three arguments and uses no stack.
- Three clean builds matched and all 125 tests passed, including 15 V7h tests. Six additional emulator controls rejected altered copies. Earlier packages and ordinary boot objects reproduced.
- V7h passed. The four insertion pulses lasted 11, 11, 11 and 31 frames. The lamp cleared at 8.903 s. The owner confirmed power-on and shooting, with familiar startup lights and delay. Shutdown and SD readback remain unverified.
- The full application remains blocked by undefined `PLAY_MODE`. AI-assisted implementation, tests, video analysis and documentation.

## 2026-12-19 • V7i initialization task entry

- Added the opt-in [short–short–long–short marker](README.md#v7i-initialization-task-entry) inside `my_init_task()`. Halved the programmed wait unit and left the final lamp state OFF.
- Verified four-argument preservation, the unchanged memory reservation and the pre-hook path under synthetic dispatch. Three builds matched and all 141 tests passed, including 16 V7i tests. Six altered ELF copies failed as expected. Earlier packages and ordinary boot objects reproduced.
- V7i passed at insertion. The marker lasted 0.767 s with 6, 6, 16 and 6 lit frames. The lamp cleared at 7.820 s. Power-on, shooting, shutdown and SD readback remain unverified.
- The full build still stops at undefined `PLAY_MODE`. AI-assisted implementation, validation, video analysis and documentation.

## 2026-12-19 • V7j pre-init hook

- Added an opt-in [short–long–short–short marker](README.md#v7j-pre-init-hook) after the pre-init stage store. Added one dark wait after the fourth pulse to improve separation from later lamp activity.
- Verified the stage write, hook return, memory reservation and all four forwarded arguments under synthetic dispatch. Three builds matched, all 158 tests passed including 17 V7j tests, and eight altered ELF copies failed as expected. Earlier packages and ordinary boot objects reproduced.
- V7j passed at insertion. The marker lasted 0.767 s with 6, 16, 6 and 6 lit frames. The dark gap before later light increased from one frame on V7i to six on V7j. The lamp cleared at 6.437 s. Power-on, shooting, shutdown and SD readback remain unverified.
- The full build still stops at undefined `PLAY_MODE`. AI-assisted implementation, validation, video analysis and documentation.

## 2026-12-19 • V7k post-init hook

- Moved the opt-in [four-pulse marker](README.md#v7k-post-init-hook) to the post-init stage before the three-flash loop. The long pulse comes first.
- Verified the call order, stages, six sleep requests and preserved task result with simulated returns. Three builds matched, all 176 tests passed including 18 V7k tests, and ten altered ELF copies failed as expected. Earlier packages and ordinary boot objects reproduced.
- V7k passed at insertion. Its 16 / 6 / 6 / 6 frame pattern supports entry to the diagnostic post-hook after Canon initialization returned. The lamp cleared at 7.087 s. The video leaves hook completion unconfirmed.
- The owner confirmed normal startup, shooting, Canon menu access, reviewing captured photos with the Play button, and shutdown. Startup lights were also reported at power-on. SD readback remains unverified.
- This closes the planned V7 marker observations. The V7b incident remains open. The full application build still stops at undefined `PLAY_MODE`. AI-assisted implementation, validation, video analysis and documentation.

## 2026-12-19 • Phase 4 offline task core

- Added a [separate task build](phase4/README.md) with a restricted set of firmware imports and a private RAM renderer. Two clean builds matched. Ghidra checked the four relocated calls and branches. Unicorn exercised both wrappers and the ML worker with synthetic stock returns and dispatch.
- Traced the active GUI mode and candidate button events in 5DS.114. Selected the no-BFNT path and disabled unreviewed file and monitoring features. Guarded config-only variables in `src/config.c`. The full 5DS application still fails to compile. The 80D.103 control linked.
- Rebuilt both V7k binaries byte for byte and passed all 18 V7k tests. No new physical tests. Codex assisted with analysis, implementation, validation and documentation.

## 2026-12-19 • Phase 4 application compilation

- Cleared the remaining 40 distinct compiler diagnostics. Added [compile, platform and ARM replay checks](phase4/README.md#application-compile-and-link-status). The ordinary application link now stops on 45 undefined names at 99 sites, down from 61 names at 239 sites.
- Traced the allocator, GUI task, synchronization and display candidates against 5DS.114. Corrected both memory report addresses. Used read-only video reporting and disabled unsupported operations. No full camera image or new hardware test.
- Verified the pinned task binaries and preview, V7k regression checks and 80D.103 control build. Codex assisted with analysis, implementation, testing and documentation.

## 2026-12-19 • Phase 4 file interfaces

- Bound 12 FileIO wrappers using the native create, readback and removal sequence, the 64-bit seek ABI and the directory scan loop in 5DS.114. The new `prism-phase4-services-test` checks the compiled symbols and replays the wrappers against synthetic backends with Unicorn.
- The ordinary build now has 33 unresolved names at 67 sites, down from 45 at 99. No physical I/O was attempted. Codex assisted with tracing, code, tests and documentation.

## 2026-12-19 • Phase 4 memory interfaces

- Bound the heap, fallible DMA path, resource manager and chunk accessors. The offline test ran the stock heap routines on a synthetic 4 KiB arena and checked exhaustion, accounting and coalescing. It also checked the DMA alias, matching release and allocation failure with simulated system services.
- Verified the callback slots and a synthetic two-chunk list. Scheduling, callback lifetime and ring buffers still need validation. The separate SRM allocator stays disabled.
- The ordinary link now has 23 unresolved names at 37 sites. No new hardware result. Codex assisted with tracing, implementation, tests and documentation.

## 2026-12-19 • Buffered reads and allocation failure handling

- ML now copies only initialized bytes after a buffered read. Both suite request paths handle a missing allocation or callback result. An empty or undersized contiguous result is released. A null release returns without waiting. Bounded the allocator fallback for configurations without SRM.
- The [ARM caller fixture](phase4/test_io.c) passed. Separate altered builds failed when the read copied the entire requested length and when a chunk lacked room for its header. The 5DS application compiled, 80D.103 linked, the offline task binaries matched and all 18 V7k tests passed. Codex assisted with these changes and offline checks.

## 2026-12-19 • Phase 4 startup key and GUI queue

- Made the ML startup SET flag available independently of preset menus. Bound GUI_Control from stock BL and B.W callers. The replay follows the producer to a simulated queue and a synthetic SET record to the button dispatcher.
- Checked the 16-byte event layout, ring wrap, queue count and type-zero dispatch under ARM emulation. The ordinary link is down to 21 missing names at 33 sites. Codex assisted with analysis, code, tests and documentation.

## 2026-12-19 • Phase 4 dialog and controller checks

- Bound the controller manager, Live View slot, three dialog handlers and redraw routine. Corrected the 5DS.114 controller size to 24 bytes and checked dialog ownership before reading the current handler. Skip Live View redraw on failed creation or a mismatched object.
- [Offline tests](phase4/README.md#gui-and-dialog-tests) reproduced dispatch, removal and a creation error in the Live View slot. Two deliberately altered builds failed their checks. The ordinary application compiles with 15 names still missing at 26 link sites. The pinned task and V7k checks passed and 80D.103 linked. No hardware test was performed. Codex assisted with analysis, code, tests and documentation.

## 2026-12-19 • Phase 4 read-only property registration

- Added the two Thumb bindings and checked six BL callers and two cleanup tail calls against ROM1. The platform check rejects a property-write binding. Run `make prism-phase4-property-test` with the same environment as the GUI test.
- Replayed a stock subscriber through registration, token delivery, value delivery and acknowledgement. Inactive cleanup posted no event. The clean application link now has 13 undefined names at 24 sites. Codex assisted with analysis, code, tests and documentation.

## 2026-12-19 • Phase 4 read-only settings

- Added [Auto Lighting Optimizer, Highlight Tone Priority and mirror lockup](phase4/README.md#properties-and-custom-functions) from the 5DS menu tables and display handlers. ML declines automatic release on an unknown or active mirror setting. Property writes remain disabled.
- The clean compile passed. Ten linker names remain at 18 sites. The ROM replay and ML fixture passed, and four deliberately altered builds failed. V7k, the task preview, 80D.103 and the previous service fixtures passed their offline checks. No camera test took place. Codex assisted with analysis, implementation, testing and documentation.

## 2026-12-19 • Phase 4 calendar read

- Bound the single-argument reader at FE460FA0. The new `prism-phase4-clock-test` runs a compiled ML caller through the cached and queued ROM paths. Both passed the 40-byte layout, leap-day and guard checks.
- The clean application link has nine missing names at 13 sites. The RTC, scheduler and semaphore responses were simulated. Codex assisted with analysis, code, tests and documentation.

## 2026-12-19 • Phase 4 menu date timer

- Bound CancelDateTimer and corrected the inherited SetTimerAfter and CancelTimer entries. Under emulation the stock menu routine scheduled its own callback and canceled only that handle, preserving another timer in the same hash bucket. Checks covered repeated cancellation, an empty pool and the zero-delay callback.
- The clean application link is down to eight missing names at 12 sites. Both inherited high-precision timer bindings still require correction. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 high-precision timers

- Corrected both timer entries used by ML's startup fade. Replayed the 20-bit counter, fifth argument, overrun callbacks, queue insertion and channel assignment. The timer register and hardware programming call were simulated.
- All six deliberately changed clock or timer bindings failed the platform check. A caller using the wrong month failed the calendar replay. The remaining link count is unchanged. Codex assisted with analysis, code, tests and documentation.

## 2026-12-19 • Phase 4 startup timer overrun

- The 5DS application fade starts on the lit interval, stops on a missed deadline without rescheduling and clears the lamp on completion or scheduling failure. The ARM test caught an altered callback that could re-enter the scheduler.
- [Clock and timer tests](phase4/README.md#clock-and-timers), prior offline fixtures, V7k and the 80D.103 control passed. The separate task binaries and RAM preview matched. The full build still needs eight linker symbols at 12 sites. No hardware test took place. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 task dispatch

- Bound the 5DS.114 dispatch slot and Thumb trampoline in the ordinary application. Preserve an occupied slot and require an intact initial task frame before changing its entry.
- The offline ARM replay ran the stock task constructor, selected switch path, compiled ML hook and trampoline with a synthetic GUI mapping. Six undefined symbols remain at ten sites. No hardware test took place. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 debug output

- Traced `uart_printf` to the stock console and verified the bounded formatting veneer. Skip the backtrace append when the 5DS assertion fills its buffer. The [ARM replay](phase4/README.md#debug-output) checks formatted bytes, argument order, truncation and failed writes. Physical serial output remains unverified.
- Four wrong bindings and three altered task or assertion checks failed offline. The previous fixtures, pinned task binaries, preview, 18 V7k tests and 80D.103 control passed. Five undefined names remain at nine sites. No camera or card was used. Codex assisted with analysis, implementation, testing and documentation.

## 2026-12-19 • Phase 4 card and partition access

- Excluded the optional bootblock writer on 5DS.114. The two missing raw symbols belonged only to this object. The SD controller handle at 1344C cannot serve as a second device pointer. Ordinary FileIO remains linked into the application object list.
- [Offline card tests](phase4/README.md#card-and-partition-access) covered the SD constructor, CF and SD partition reads, invalid sectors and an out-of-range warning. Five altered configurations failed as expected. A stale writer object stayed out of the link. Three names remain at seven sites. No camera or card was used. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 dual-slot routing

- Removed the ineffective preferred-card setting from the 5DS application. Ignore malformed shooting-card selections and bound the DCIM suffix copy by the payload and destination sizes.
- The [ARM path fixture](phase4/README.md#card-and-partition-access) passed CF, SD, ambiguous and missing-card cases and rejected three altered builds. The earlier fixtures and 18 V7k tests passed. Both task binaries, both V7k binaries and the RAM preview matched. The 80D.103 reference linked. Physical card behavior remains unverified. Three symbols still block the full 5DS link at seven sites. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 event dispatcher

- Corrected the inherited `call` binding. FE465806 is inside semaphore setup. Canon calls the variadic Thumb wrapper at FE4658AE for DisablePowerSave at FE112176, the same event requested by ML startup.
- The platform checks and service replay passed. A simulated registry miss exercised the stock failure return. A synthetic handler received register and stack arguments and returned a sentinel. No actual event ran. Three unresolved names remain at seven sites. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 engine mirror

- Selected a 5DS reader for the named ENGINE_MIRROR allocation. It checks the window, alignment and installed pointer before reading. Only flags, start address and packed length from the two matching EDMAC banks are exposed. This excludes the generic live reads and speculative connection and geometry helpers.
- All 78 cached fields matched the Canon Thumb reader under Unicorn. Bad pointers, holes, unsupported banks and out-of-range offsets failed closed. The application compiled with two unresolved write symbols at two sites. No live register or card access took place. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • First ordinary 5DS.114 application link

- Excluded ENGIO write wrappers and image adjustments on this port. Retained gain conversion with unity reporting. Passed the firmware base to the normal assembler and removed six unavailable forced module exports from the 5DS link. The export control produced identical core bytes and a real missing call still failed.
- [Application checks](phase4/README.md#ordinary-application-checks) verified both ELFs with zero undefined symbols, the 258,408-byte payload and the 262,272-byte package. Unicorn replayed the linked entry through relocation, then exercised the initialization wrappers separately through the request for `ml_init`. No real scheduler, main worker or display ran.
- Eight altered application checks and four unsupported configurations failed as expected. All prior fixtures, pinned task images, RAM preview, 18 V7k tests and the 80D.103 reference passed. This is an offline milestone. No camera or card was used. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 startup prerequisites

- Bound the 5DS display wait and distinguish the GUI task starting from its first button event. Skip ML on a different dispatch hook, missing GUI or missing display. Treat zero or odd task creation results as failures. Disabled dispatch ignores new tasks.
- The [linked application replay](phase4/README.md#ordinary-application-checks) passed eleven cases including descriptor loss and task errors 3 and 5. The timeout is an offline policy choice. No hardware test took place. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 main worker, memory and card checks

- Check the 5DS task table before startup and again before launching the registered tasks. Stop on failed task creation. Already launched tasks may continue.
- Check memory semaphore creation and locks, reject invalid free-space reports and defer use of the shooting pool until ML starts. Skip ML when card discovery finds no ML directory or cannot break a tie.
- The [worker replay](phase4/README.md#ordinary-application-checks) passed 27 scenarios with simulated services, callbacks and task creation. A separate allocation and release test restored a private Canon heap. All twelve wrapper cases and the card fixture passed. No hardware test took place. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 startup fonts and failure cleanup

- Require the five bundled RBF fonts on 5DS, use the large font for fallback and skip unverified BFNT data. Validate table bounds and short reads. Handle failed allocations, close open files and release staged fonts. Delay the 5DS DisablePowerSave request until all task launches succeed.
- The [worker tests](phase4/README.md#ordinary-application-checks) passed 28 isolated cases, two full font sets through the worker and 18 font failures. The allocator replay checked DMA failure and release in addition to the private stock heap. Simulated calls cannot establish live behavior.
- Verified a 258,280-byte core and a 262,144-byte package with zero undefined symbols. Eight application controls and four unsupported configurations were rejected. Ten fixture images, both pinned task binaries, six task controls, the RAM preview, both V7k binaries, 18 V7k tests and the 80D.103 reference passed. No camera or card was used. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 read-only settings and module discovery

- Replace the generic module loader on 5DS with bounded directory inspection. The previous loader could write a lock file before loading modules. Exclude TCC and conditionalize two RAW callback sites that depended on module support.
- Load two menu preferences from a bounded optional magic.cfg. Skip presets, menu flag restoration and autosave. Reject ML FileIO mutation requests. Audit application objects for low-level writer imports.
- The [settings replay](phase4/README.md#ordinary-application-checks) passed with valid and malformed inputs, allocation and transfer failures, both drives, the directory cap and disabled writes. Wrapper, worker and font replays passed. No camera or card was used. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 partial task launch

- Gate each 5DS registered task body until the batch succeeds. Shutdown or an invalid creation result leaves the gate closed. Accepted wrappers return on cancellation. Continue acknowledging property events after ML is disabled without dispatching their handlers.
- The [worker replay](phase4/README.md#ordinary-application-checks) tested all 15 failure positions, two shutdown points and an early task that either cancels or forwards a nonzero argument. The expanded property fixture passed with a 20,000-instruction ceiling. Actual scheduling and task reclamation remain untested. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-19 • Phase 4 linked initialization callbacks

- Stop the worker on failed callback resources, including invalid semaphores, the display lock, the vsync queue, missing menu nodes and failed allocations. Return the first allocation when its paired callback pool or display buffer fails. Avoid the prior display retry loop and the null patch submenu access.
- The [callback replay](phase4/README.md#ordinary-application-checks) ran 21 bodies in order, observed 101 unique property IDs and reached 15 gated task requests. All 41 injected faults stopped before launches. Three memory budgets exercised the linked allocator with a private stock heap. Published resources may persist after failure.
- The 218,240-byte core and 222,080-byte package passed offline audits. Ten altered inputs and six unsupported configurations were rejected. The other application replays, ten interface fixtures, task bundle, RAM preview, V7k diagnostics and 80D.103 reference passed. No hardware test took place. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-20 • Phase 4 queue ownership and waits

- Create menu and shooting redraw queues and the shooting lock during initialization. Prevent posts before task release and during shutdown. Keep the capture lock free during receives and handle error returns. Omit the unused vsync queue on this timed-wait port.
- The [queue replay](phase4/README.md#task-synchronization) exercised the ROM veneers with synthetic kernel replies. All 43 callback failures and three simulated memory budgets passed. No device was used. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-20 • Phase 4 task bodies and GUI delivery

- Exercise all 15 linked tasks with distinct stacks, two shared redraw queues and three signals. Guard menu, focus and notification requests during startup and shutdown. Exit idle Live View waits on shutdown and release the shooting lock when shutdown arrives during acquisition. Skip unverified audio meter reads on the 5DS.
- Check Canon GUI readiness against the queue handle. Retry failed receives without forwarding stale events or decrementing the pending count.
- The [cooperative replay](phase4/README.md#task-synchronization) passed, including duplicate posts, wait errors, cancellation, timer wrap and shutdown. The 219,072-byte core and 222,912-byte package passed offline audits. Ten altered inputs and six unsupported configurations were rejected. The other application tests, ten interface fixtures, separate task preview, 18 V7k tests and 80D.103 build passed. Preemption and hardware remain untested. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-20 • Phase 4 Canon display ownership

- Replayed the [stock screen lifecycle](phase4/README.md#display-ownership) from allocation to teardown, including two YUV target changes and a failed compositor message allocation. The descriptor slots can survive teardown. No physical display ran. Codex assisted with analysis, tests and documentation.

## 2026-12-20 • Phase 4 private display refresh

- Validate the stock screen state and MARV layout. Keep the indexed drawing surface and RGBA output in ML memory. Exclude the stock compositor and YUV slots from application imports. Clip fills and glyph writes to the canvas. Keep the preferred allocator reserve and exclude shooting pools for the optional frame.
- Replayed redraw and notification tasks with bundled fonts. The [display checks](phase4/README.md#display-ownership) cover all 518,400 pixels, allocation and lock failures, replacement during conversion, clearing, display loss and shutdown. The 219,648-byte core and 223,488-byte package linked with no undefined symbols. Twelve altered inputs and six unsupported configurations were rejected. The application and interface suites, pinned task and V7k images, 18 V7k tests and 80D.103 reference passed. Hardware scanout remains unverified. Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-20 • Phase 4 linked property delivery

- Replayed registration, cached and pending updates through the linked 5DS callbacks and stock manager code. Verified the cleanup token and completion of a pending request. The event queue and record contents are synthetic.
- Codex assisted with analysis, tests and documentation.

## 2026-12-20 • Phase 4 property delivery during private redraw

- Coalesce each selected display notification into one refresh after its handlers. Preserve cancellation during conversion and publication. Drop the synthetic GUI event and avoid audio reconfiguration on the 5DS. Shutdown and abort signal cancellation and leave frame retirement to the renderer. Late updates still receive their acknowledgement.
- The [delivery replay](phase4/README.md#property-delivery-during-redraw) checked 12 display properties across 28 handlers, malformed data, a burst, retry and shutdown. The prior build reproduced stale publication, a GUI call and LED writes on both stop paths. The new 219,968-byte core and 223,808-byte package linked with zero undefined symbols. Application and interface tests, build rejection controls, both pinned task and V7k image pairs, 18 V7k tests and the 80D.103 reference passed. The notification PNG matched the previous one. Scheduling and physical output remain unverified.
- Codex assisted with analysis, implementation, testing and documentation.

## 2026-12-20 • Phase 4 menu replay

- Started the ordinary menu tasks with the linked RBF metrics. Kept queue posts separate from property refresh observations. Replayed shutdown with entry pending. Display, delivery and pending-menu tests passed. Codex assisted with analysis, tests and documentation.

## 2026-12-20 • Phase 4 private menu entry and exit

- Queue the latest requested menu state. Defer canvas changes to the paint task and withhold stale frames on entry or exit. Avoid the date timer, card LED and synthetic GUI redraw. Replayed busy and failed locks, a full queue, blocked paint, cancellation, dismissal and shutdown with separate task stacks.
- The [menu gallery](phase4/README.md#menu-frames) records six visible frames, the transparent return and a separate transparency grid. The 220,288-byte core and 224,128-byte package linked with zero undefined symbols. The application and interface suites, twelve modified inputs, six configuration controls, pinned task and V7k images, 18 V7k tests and the 80D.103 reference passed. Physical input and display remain unverified.
- Codex assisted with analysis, implementation, replay, frame export and documentation.

## 2026-12-20 • Phase 4 · Resource teardown

The [shutdown test](phase4/test_teardown.py) ran all 15 task bodies with the menu open, both queues full and three pending signals. Shutdown and abort drained pending work in opposite task orders. The redraw owner released its private frame. Each run acknowledged 16 late properties without dispatch. Canon GUI forwarding continued. The worker now admits one launch per boot and leaves the stock power policy intact.

Published allocations, locks, queues and the subscription token stay valid through shutdown. Never delete a shared handle or detach a token while a peer can still use it. Physical reclamation on reset and live scheduling remain unknown.

Codex assisted with the offline review and documentation for item 1.

## 2026-12-20 • Phase 4 · Platform constants and identity

Pin the 5DS.114 build layout and check model and exact firmware text at ordinary loader entry. [Identity replay](phase4/test_identity.py) passed both matching entry modes and rejected ten mutations including the 5DS R product word and a non-terminated version. Seven build overrides failed as expected. The archived task probe and V7k still match. The 18 diagnostic tests and 80D.103 reference build passed.

ROM literal checks cover five state locations. GUI codes, physical limits and live behavior still require independent observations. See [scope](phase4/README.md#platform-identity).

Codex assisted with the offline review and documentation for item 2.

## 2026-12-20 • Phase 4 · Display handoff and restoration boundaries

[Stock replay](phase4/test_screen.py) now runs the output update through the three command paths, checks both pixel pairs, and replays the paired callbacks independently. Fifteen commands across five refresh attempts passed. The selected buffer advances even on injected wait failure. Old messages can retain invalid addresses after teardown. [Private output tests](phase4/test_display.py) passed with protected stock surfaces.

Physical presentation and restoration remain open. The observed semaphore paths cannot prove layer ownership or scanout. The application still has no submission path.

Codex assisted with the offline review and documentation for item 3.

## 2026-12-20 • Phase 4 · Startup and task creation

[Integrated replay](phase4/test_integration.py) retains the application state from relocation through worker launch and first waits. Checked 16 constructor frames and low stack guards with synthetic allocation and scheduling. The initialization and callback suites also passed, including 43 fault cases. This establishes descriptor compatibility for the exercised fields. It does not measure the camera's free task slots, peak stack use or scheduler timing.

Codex assisted with the offline review and documentation for item 4.

## 2026-12-20 • Phase 4 · Queued input and card interfaces

[Interface replay](phase4/test_interfaces.py) passed. A single linked GUI loop consumed two erase events, opened and cleared the private frame, filtered invalid input and forwarded playback once. Two memory-backed file round trips and twelve fault cases passed. No live event, physical display or real card was involved. The application still excludes file writers.

Codex assisted with the offline review and documentation for item 5.

## 2026-12-20 • Phase 4 · Isolated dispatch test after shutdown changes

The full fixture build caught an undefined shutdown flag in the isolated hook test. Provide the missing test-owned integer in [the fixture](phase4/test_dispatch.c). The rebuilt dispatch ELF linked and passed task frame, occupied hook, invalid context and argument checks. No application changes.

Codex assisted with the offline review and documentation for item 1b.

## 2026-12-20 • Phase 4 · Dual DIGIC startup dependency

[Stock and loader comparison](phase4/test_dual.py) passed six cases. Both send 00020040 only after status bit 4 becomes ready. Neither advanced in the bounded absent-ready test. Any real peer response and the behavior of an indefinitely busy link remain unknown. The clean application audit rejected three injected RPC symbols. Build guards exclude incompatible processor configurations. [Scope and gates](phase4/README.md#dual-digic-dependency).

Codex assisted with the offline review and documentation for item 6.

## 2026-12-20 • Phase 4 · QEMU and processor coupling

[Pinned source audit](phase4/check_qemu.py) confirmed the lack of a 5DS profile in the inspected EOS paths. DIGIC 6 defaults to one CPU and the D0034020 case returns random data. The historical SD selection report cannot establish coupled execution. See [coverage](phase4/README.md#qemu-scope). No emulator tree changes or camera ROM boot.

Codex assisted with the offline review and documentation for item 7.

## 2026-12-20 • Phase 4 · Cold starts, shutdown and handoff

[Cycle replay](phase4/test_cycles.py) passed six independent starts and five interrupted starts, with 90 balanced task returns. All 16 build manifest entries matched. The ordinary core and package link without undefined symbols. The ten interface fixtures, pinned task and V7k pairs, six task controls, 18 diagnostic tests and 80D.103 reference build passed. Fresh menu images match the [gallery](phase4/README.md#menu-frames) outside build stamps.

See [remaining checks](phase4/README.md#cold-starts-and-remaining-checks) for required live evidence. The loader still waits for the peer, shared registrations persist through shutdown and no physical layer release is established. Do not deploy these builds. No on-camera work was performed.

Codex assisted with the offline review and documentation for item 8.

## 2026-12-20 • V8a · Single worker and lamp marker

Add an isolated [V8a worker](phase4/v8a.c) and [minimal link](phase4/v8a.mk). The first build produced a 1,664-byte core and a 5,472-byte package. Only the worker emits short, short, long, long, short. There are no menu hooks, property subscriptions, file operations or other registered tasks in the core. The outer loader keeps the ordinary exact identity guard. Initial compile only. Linked validation and camera evidence are separate.

Codex assisted with implementation and offline validation for V8a step 1.

## 2026-12-20 • V8a · Pinned package and worker replay

[Build verification](phase4/verify_v8a.py) checks the reviewed ROM and exact ELF, import, task and package layout. [Replay](phase4/test_v8a.py) checks startup, rejection, the task constructor, scheduled worker, lamp sequence and return. The V8a core and complete image matched across three isolated builds. Two validated output directories had identical six-file manifests. The original Phase 4 task pair and V7k pair still match their pins. All 18 V7k tests passed. No camera test yet.

Codex assisted with implementation and offline validation for V8a step 2.

## 2026-12-20 • V8a · Review and camera evidence boundary

Recorded the [single-task candidate](README.md#v8a-single-worker-candidate), isolated build commands, expected lamp timing and limits. The complete 5,472-byte file matched both the pinned digest and a second build byte for byte. The V8a experiment has no camera result yet. The V7k marker remains the last confirmed hardware checkpoint.

Codex assisted with implementation and offline validation for V8a step 3.

## 2026-12-22 • V8b · Delayed worker signal

V8a showed three lit intervals at insertion and four at power-on. SD readback was skipped. The power-on timing partially matched the request but two expected gaps remained lit. Worker execution is unresolved.

[Version V8b](README.md#v8b-delayed-worker) adds a single 4,500 ms worker sleep after the original 500 ms check and successful claim. The five-pulse table, gaps, one-task limit, loader checks and error paths remain intact. Versioned build and replay targets keep outputs separate. Independent builds matched. Normal and early scheduling, missed publication, rejected creation, duplicate calls and package corruption checks passed offline. V8a, V7k and the Phase 4 task binaries retained their pinned hashes. The later owner recording showed the full marker at power-on. Both Windows SD readbacks matched.

Codex assisted with implementation, validation and documentation.

## 2026-12-22 • V9 staged application

[Implementation and tests](phase4/README.md#v9-staged-application) at `9cb892d9e`. Linked the actual application with separate guarded calls before and after Canon init. Shared the admission check with the normal worker. Verified the 225,120-byte package across clean builds, executed relocated cstart and exercised both sample windows with injected failures. The emulator separately exercised the ordinary startup, task orders, menu and shutdown. V7k, V8a and V8b pairs reproduced, and the normal build still uses its own hooks.

No V9 hardware result. No physical display submission. Codex assisted with implementation, validation and documentation.

## 2026-12-22 • Offline LCD and V7b follow-up

The [new replay](phase4/README.md#offline-lcd-packet-replay) compares V7b with V7c at the shared restart path. It also checks an isolated second layer against the ROM setters and follows the V9 menu through the ARM queue. Prism replays selected display processor routines using the exported records. Physical delivery and the cause of the V7b incident remain open. No camera target changed.

Codex assisted with analysis, implementation and testing.

## 2026-12-22 • LCD composition and image lifetime

[Host-only fixtures](phase4/README.md#composition-and-reuse) now compose the six real V9 screens over a synthetic background. The normal single input avoids a layer-order dependency. Matched each frame to five Xtensa tile waits with modeled status. Replayed cancellation, stale replies, aliases, the final partial tile and an immutable Shoot image over six alternating refreshes. The camera target still has no physical output integration.

Codex assisted with analysis, implementation and tests.

## 2026-12-22 • Static menu on GUI initialization

[Offline ARM replay](phase4/README.md#static-shoot-at-gui-startup) follows the original type-5 handler through its completion callback and models a single call on the V9 GUI stack. The static Shoot window uses the existing screen input. Verified partial redisplay, an occluded root repaint, cache-clean order and stock window removal. Camera startup, the real GUI task registration and the V9 package remain unchanged.

Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-22 • V10 static Shoot at startup

The [isolated V10 profile](phase4/README.md#v10-static-menu-package) integrates the painter with the GUI task override. It attempts one window after the original type-5 handler returns and forwards the original events. It keeps the ordinary worker batch dormant. The linked package reached the paint callback and resumed receiving events in the offline replay. Suspend and abort removed the window without a new frame. Withholding a peer reply blocked the stock sender. Two clean builds matched across the eight local bundle files. No card or camera test was performed.

Codex assisted with analysis, implementation, tests and documentation.

## 2026-12-22 • V11 passive Shoot and shutdown replay

The [V11 opt-in profile](phase4/README.md#v11-passive-static-menu) removes the extra synchronous display requests at window opening and dismissal. A full-screen stock redraw composited the background and Shoot in a single refresh during replay. With the display queue and pixels inaccessible, the GUI released the window once and submitted both Canon lifecycle notifications. A lost reply during Canon's own refresh still blocked its sender. Two clean builds matched. No card or camera was used.

Codex assisted with implementation, analysis, tests and documentation.

## 2026-12-22 • V12 GUI shutdown during a display wait

[V12](phase4/README.md#v12-cooperative-gui-wait) temporarily changes the wait callback during eligible GUI dispatches. With peer replies withheld, the packaged GUI forwarded real queued lifecycle events without advancing the display consumer index. The replay also covered a missed wake, late completion, deferred keys, a foreign callback and pre-ready shutdown. The sender remains blocked on a permanently lost reply. Two builds matched across all eight files. No hardware test. The V10, V11 and V12 sections now include captures from their respective emulated CPU surfaces.

Codex produced the V12 implementation, tests, captures and documentation with owner direction.

## 2026-12-22 • V13 idle shutdown with a silent display

[V13](phase4/README.md#v13-idle-shutdown) adds a guarded GUI completion path during a stalled stock refresh. The replay reached Canon's final transfer and sequencer exit for shutdown and abort with both display commands unanswered in separate runs. The simulator also reproduced the stock display-off waits, card dependency and independent transfer failure. Two fresh builds matched. Two CPU surface captures are included. Physical shutdown is unverified. No card or camera was used.

Codex produced the V13 implementation, tests, captures and documentation with owner direction.

## 2026-12-26 • V14 shutdown timing and transfer readiness

[V14](phase4/README.md#v14-shutdown-timing-and-transfer-readiness) rechecks a watched shutdown request after cancellation, defers to Canon's abort timer and checks transmission readiness before the idle GUI shortcut. Offline runs covered the timer, clock wrap, cancellation during lock acquisition and display recovery, stale semaphore state and interrupt timing. A permanently lost transfer interrupt still leads to the sender's termination request in the replay. Two builds matched across all eight files. The port includes both simulator captures. No SD or camera test.

Codex produced the V14 changes, tests and documentation with owner direction.

## 2026-12-26 • V15 shutdown scheduling and abort lifetime

[V15](phase4/README.md#v15-shutdown-scheduling-and-abort-lifetime) defers task dispatch through the normal idle shutdown post and mutex release. It checks a watched queue's generation and scans from the oldest GUI slot even with a backlog above 64. A delayed V14 abort timer read retired state in replay. V15 leaves abort completion to Canon. The replay covers a pending file manager callback, a late timer, a waiting receiver and a buffered post. A missing transfer interrupt remains unresolved. Offline only.

Codex produced the V15 changes, tests, captures and documentation with owner direction.

## 2026-12-26 • V16 abort replies during a stalled display

[V16](phase4/README.md#v16-abort-replies-during-a-stalled-display) keeps the published abort queued during a display stall. Two V15 replay controls reached released memory after a delayed callback. The V16 recovery path checks the receiver, queue, media and timer before forwarding. A delayed GUI timer completed one transfer. Missing replies and recovery during media activity can still leave shutdown pending. Four builds matched across all eight files. Offline only.

Codex produced the V16 changes, tests, captures and documentation with owner direction.

## 2026-12-27 • V17 shutdown after media returns

[V17](phase4/README.md#v17-shutdown-after-media-returns) preserves one abort request across a recovered display while media work finishes. All 20 tested recovery schedules reached one transfer and task exit. The timer controls cover removal before and after the first observation. The extended offline suite includes V14–V17 packages, startup readiness, damaged copies and captured frames. Separate V16 and V17 checks preserve both pinned firmware hashes. Missing replies and physical shutdown remain unresolved.

Codex produced the V17 changes, tests, captures and documentation with owner direction.

## 2026-12-27 • V18 startup and shutdown before Shoot

[V18](phase4/README.md#v18-startup-and-shutdown-before-shoot) carries the loader's copied application into the offline GUI replay. Six status schedules ran from both entry modes. Three display waits exposed a period before the menu where direct callbacks could still reach the simulated shutdown services. The 24 early shutdown cases distinguish task exit from a missing transfer interrupt. Five builds matched across all eight files. The extended V14–V18 suite checks 21 simulator captures. No new hardware test.

Codex produced the V18 package, tests, captures and documentation with owner direction.

## 2026-12-27 • V19 startup service availability

[V19](phase4/README.md#v19-startup-service-availability) follows the Canon startup sequencer through file service creation, shutdown registration and GUI startup. The tests distinguish a queued registration from a delivered token and exercise 72 early power events. The immediate file callback left the busy flag set in replay. The V14–V19 suite verifies 40 simulator screenshots. The camera-side behavior remains unchanged from V18.

Codex produced the V19 package, tests, captures and documentation under owner direction.

## 2026-12-27 • V20 file callbacks and cached shutdown requests

[V20](phase4/README.md#v20-file-callbacks-and-cached-shutdown-requests) adds 148 offline cases and 25 simulator captures. The file worker cleared busy after its callback. An inline reply left it set through exit. Registration delivered an already cached request. The GUI released a deferred abort on its next wake after the timer reply. The application retains V19 behavior.

Codex assisted with the V20 package, tests, captures and documentation under owner direction.

## 2026-12-27 • V21 power requests and blank display checks

[V21](phase4/README.md#v21-power-requests-around-registration) adds 312 offline cases. Starting from empty property lists, the subscriber received one initial request per schedule. The request task sent state 2. Only a separate modeled state 3 update started execution. [The same GUI](phase4/README.md#from-a-blank-frame-to-shoot-in-the-same-run) reached Shoot after a delayed display reply, even with failed shutdown registration. The suite now flags unpainted surfaces in a Markdown report and rejects blank Shoot captures. The camera-side behavior remains unchanged.

Codex assisted with the V21 package, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V22 display recovery during shutdown

[V22](phase4/README.md#v22-display-recovery-during-shutdown) adds 354 offline cases and 45 simulator captures. Shoot could open after the shutdown handler had answered the GUI stage. A later queued abort released the window while the Shoot pixels remained on the CPU surface. The [V14–V22 suite](phase4/README.md#running-v22) flags 59 blank frames among 141 captures. The camera application retains V21 behavior.

Codex assisted with the V22 implementation, offline tests, captures and documentation under owner direction.

## 2026-12-27 • V23 first menu attempt during shutdown

[V23](phase4/README.md#v23-first-menu-attempt-during-shutdown) defers the first menu attempt during a normal shutdown request and suppresses it during execute or abort. All 282 shutdown overlaps kept the menu closed. In the [timing cases](phase4/README.md#power-changes-during-window-creation) a power change at the first pixel store still allowed the paint to finish. The [annotated index](phase4/replay/v23-blank-frames.md) explains 89 blanks among 189 captures.

Codex assisted with the V23 implementation, tests, captures and documentation under owner direction.

## 2026-12-27 • V24 shutdown during painting and window retirement

[V24](phase4/README.md#v24-shutdown-during-painting-and-window-retirement) lets the first paint return before releasing a linked window on execute or abort. Dismissal skips restoration when shutdown is already visible. The 432 additional schedules include [64 cancellations](phase4/README.md#cancellation-with-a-queued-stop) where a previously queued stop still reached the controller notification. The [display index](phase4/replay/v24-display-observations.md) explains 120 blank and five partial frames among 253 captures.

Codex assisted with the V24 implementation, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V25 registered shutdown ordering

[V25](phase4/README.md#v25-shutdown-after-cancellation) retains V24 behavior with new version labels. The 204 additional cases cover the idle controller and registered property manager. The receive handler logged a diagnostic and forwarded a cancellation while the earlier property was active. In 24 registered replacement cases the old notification advanced the newer request. The simulated peer supplied those messages. Physical timing remains unknown.

The [display index](phase4/replay/v25-display-observations.md) explains 151 blank and 10 partial observations in the 329-image regression. See the [camera test checklist](phase4/README.md#camera-test-checklist) before considering hardware work.

Codex assisted with the V25 tests, builds, screenshots and documentation under owner direction.

## 2026-12-27 • V26 property delivery and replies

[V26](phase4/README.md#v26-shutdown-delivery-before-manager-dispatch) retains V25 application behavior. The local receiver accepted a new input with the first request active. The 320 additional schedules distinguish pending receives, subscriber completions and actual local transmit entries. The physical peer remains outside the replay. The [display index](phase4/replay/v26-display-observations.md) explains 182 blank and 15 partial images among 419 captures.

Codex assisted with the V26 builds, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V27 shutdown timing and sender defaults

[V27](phase4/README.md#v27-sender-state-during-normal-shutdown) retains V26 application behavior. In 248 new offline schedules the initial sender value allowed a local reply. An old GUI notification advanced 64 early replacements. All 16 late replacements waited for their own event. The physical peer’s ordering remains unknown. Four builds matched and the [display index](phase4/replay/v27-display-observations.md) explains 213 blank and 20 partial captures among 526 images.

Codex assisted with the V27 builds, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V28 shutdown timing on the peer link

[V28](phase4/README.md#v28-shutdown-timing-on-the-peer-link) preserves the V27 application with updated version labels. The local serial interrupt handlers accepted the modeled early sequence. Waiting for cancellation acknowledgement alone still allowed an old GUI notification to advance the replacement. The actual 5DS peer timing is unknown. The 160 new runs include three GUI schedules with identical serial data words. The [display index](phase4/replay/v28-display-observations.md) explains 244 blank and 25 partial frames across 649 captures.

Codex assisted with the V28 builds, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V29 ownership of normal shutdown callbacks

[V29](phase4/README.md#v29-ownership-of-normal-shutdown-callbacks) assigns normal stop numbers after the GUI observes a complete, idle power subscription. Cancellation revokes the number. Each outstanding controller notification retains its own record. The callback checks ownership again under a dispatch hold before calling Canon. All 256 tracked replacements waited for their own reply. The 32 early controls on V29 still showed incorrect advancement before binding. Exhausting the available records stalls shutdown.

The [display index](phase4/replay/v29-display-observations.md) pairs each blank or partial frame with a rendered comparison. Four builds agreed across all eight package files. V29 remains offline. Transfer loss after submission, startup, preemption, media and physical display and power behavior remain open.

Codex assisted with the V29 implementation, builds, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V30 ownership at registration

[V30](phase4/README.md#v30-ownership-at-registration) follows the existing startup registration. When the stage, state machine and packet match, tracking begins in the token publisher before the first subscriber link. The code returns the original action table to the manager before the initial property callbacks. V29’s later GUI check remains available.

All 256 early replacement schedules kept the replacement waiting for its own callback. The offline review covered 660 new V30 cases, 16 V29 comparisons and [185 V30 screenshots](phase4/replay/v30-display-observations.md). Unmatched startup state can still leave a request untracked. Queue delivery, physical scheduling, callback capacity, transfer loss, media activity, LCD presentation and power-off need more evidence. No camera or SD operations were performed.

Codex assisted with the V30 implementation, builds, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V31 startup and GUI delivery order

[V31](phase4/README.md#v31-startup-and-gui-delivery-order) identifies normal shutdown events by their original GUI record. An old, repeated or reordered event cannot supply a later event’s identity in the tracked cases. A missing current event, ambiguous record or previously tagged slot can leave shutdown waiting.

The successful stock caller published the property manager before stage zero in all 48 constructor schedules. Twelve additional failure controls still posted that stage. Later behavior on those paths remains open. The simulator exercised 336 V31 schedules plus 80 V30 comparisons. The [219 screenshots and anomaly index](phase4/replay/v31-display-observations.md) include 33 dark and five partial CPU frames. Camera and SD testing remain on hold.

Codex assisted with V31 implementation, builds, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V32 incomplete manager startup and shutdown

[V32](phase4/README.md#v32-incomplete-manager-startup-and-shutdown) checks the constructor’s completion callback and mask before drawing or taking callback ownership. It leaves events with the original handlers when startup evidence is incomplete. Manager allocation failure reached the stock assertion. Task and buffer failures reached a send assertion or waited for a missing completion in the modeled runs.

A working stock subscriber finished individual shutdown sequences when completion was supplied. In 16 deliberately overlapping control cases an old callback advanced the replacement with its own GUI record still queued. Hardware reachability remains unknown. The [capture index](phase4/replay/v32-display-observations.md) explains all 46 dark and five partial observations among 247 images. The offline investigation covered 384 new V32 schedules and 76 V31 comparisons. No camera or SD testing took place.

Codex assisted with the V32 implementation, builds, tests, screenshots and documentation under owner direction.

## 2026-12-27 • V33 sender and controller timing

[V33](phase4/README.md#v33-shutdown-requests-without-callback-tracking) keeps V32 application behavior and adds 144 controller and 96 sender tests. The original callback could advance a replacement even after a local acknowledgment of cancellation. The tracked path waited for the current callback. An actual peer trace is missing. The simulated manager and state-change packet now have separate storage.

The [capture index](phase4/replay/v33-display-observations.md) records 268 current images and explains 67 blank and five partial frames. The local package matched across four builds. Camera testing remains on hold.

Codex assisted with the V33 simulator, builds, tests, screenshots and documentation under owner direction.

## 2026-12-28 · V34 startup ownership and recovery

- Extended the [host tests](phase4/README.md#v34-startup-ownership-and-recovery) to execute the stock heap constructors, allocator, manager worker, registration callbacks and linked V33 tracking logic. Existing constructor fixtures now require a cold manager slot.
- Checked 80 completed starts, 16 refused stage posts and 20 nested assertions. Ten [CPU captures](phase4/replay/v34-display-observations.md) matched the known Shoot frame. No firmware code, bootable package or camera milestone changed.
- Codex assisted with the host-side implementation, analysis, testing, images and documentation for this personal fork.

## 2026-12-28 · V35 startup queue and task suspension

- Reproduced the V34 results and extended the [startup tests](phase4/README.md#v35-startup-queue-and-task-suspension) through stock queue creation, direct delivery, queue pressure and task switching. A full queue returned 13. A duplicate stage appeared only in a forced notification overlap.
- Checked 144 queue cases, 64 notification overlaps and 20 suspensions. All [14 screenshots](phase4/replay/v35-display-observations.md) matched on repeat. No camera trial or firmware change.
- Codex assisted with the offline tests, analysis, screenshots and documentation for the personal fork.

## 2026-12-28 · V36 serial notifications and recovery

- Traced both group-2 notifications through listener registration, serial setup and the IRQ vector in the [startup replay](phase4/README.md#v36-serial-notifications-and-recovery). All 144 pairs delivered stage one once.
- Followed 20 nested assertions beyond a forced resume. Four reached a missing manager and 16 suspended twice more with the modeled send failure still present.
- Added [12 simulator screenshots](phase4/replay/v36-display-observations.md) and an [updated checklist](phase4/README.md#v36-camera-checklist). The V33 application is unchanged. Camera testing remains on hold.
- Codex assisted with the host tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V37 alternate notifications and recovery

- Extended the [host replay](phase4/README.md#v37-alternate-notifications-and-recovery) to interrupt the second client and resume its saved context. All 160 schedules posted stage one once, including 80 with active interrupt logging.
- Checked 60 reboot and exception cases and eight registered error controls. The tested paths left the sequencer suspended. A hardware watchdog remains unverified.
- Documented the [updated checklist](phase4/README.md#v37-camera-checklist) and [ten simulator screenshots](phase4/replay/v37-display-observations.md). The V33 package and hardware milestone remain unchanged.
- Codex assisted with the host tests, analysis, validation, captures and documentation for the personal fork.

## 2026-12-28 · V38 resource worker and timer scheduling

- Traced the [resource manager and clock](phase4/README.md#v38-resource-worker-and-timer-scheduling) through 448 worker visits and 288 timer expiries. All 160 starts delivered stage one once.
- Checked 20 suspensions through 9,180 timer interrupts with deadline and panic controls. Independent hardware recovery remains unverified.
- Added the [updated checklist](phase4/README.md#v38-camera-checklist) and [ten simulator screenshots](phase4/replay/v38-display-observations.md). The V33 package is unchanged and camera tests remain on hold.
- Codex assisted with the host tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V39 resource events and worker wake-up

- Checked [eight event schedules](phase4/README.md#v39-resource-events-and-worker-wake-up), both nonempty side queues and 128 direct worker handoffs. All 256 starts completed with the supplied inputs.
- Followed 32 early arrivals through 5,910 quiet ticks and 96 wake-ups without progress. A forced second-side request worked, but its file-service registration followed stage-one delivery.
- Added the [updated checklist](phase4/README.md#v39-camera-checklist) and [16 simulator screenshots](phase4/replay/v39-display-observations.md). The V33 package is unchanged and camera tests remain on hold.
- Codex assisted with the host tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V40 startup request and peer timing

- Checked [eight request schedules](phase4/README.md#v40-startup-request-and-peer-timing) across 256 starts. The receive interrupt queued event 29 first in 96 cases with supplied early traffic.
- Traced 32 transfer completions. The resource callback remained pending until a separate notification arrived. Natural peer timing and retries remain open.
- Added the [updated checklist](phase4/README.md#v40-camera-checklist) and [16 simulator screenshots](phase4/replay/v40-display-observations.md). The V33 package is unchanged and camera tests remain on hold.
- Codex assisted with the host tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V41 resource notifications

- Exercised two inactive [notification paths](phase4/README.md#v41-resource-notifications) in 16 isolated fixtures. A change in the number of free slots prompted a send in one. Repeated direct calls to the other produced identical messages.
- Passed captured words into 256 primary startup replays. The final word determined whether the handler was registered and which event arrived first. The replay supplies all arrivals and repeats.
- Updated the [checklist](phase4/README.md#v41-camera-checklist) and added [16 simulator screenshots](phase4/replay/v41-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline analysis, tests, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V42 notification triggers and timing

- Compared [12 startup schedules](phase4/README.md#v42-notification-triggers-and-timing) across 192 starts. Both transfer orders and the declined allocation left the primary waiting for a separate count notification.
- Ran 1,152 queued slot changes, 16 isolated count controls and 16 busy and ready controls. The real peer trigger, timing and retries remain open.
- Updated the [checklist](phase4/README.md#v42-camera-checklist) and added [24 simulator screenshots](phase4/replay/v42-display-observations.md). The V33 package is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V43 resource calculation and callback ownership

- Traced [ten resource cases](phase4/README.md#v43-resource-calculation-and-callback-ownership) through property submission and completion in 160 starts. A later update changed the counts without invoking the callback again.
- Compared 48 single and 16 forced duplicate stage-one dispatches. The same file manager kept its callbacks. Two registrations and both task messages repeated under a different pending mask.
- Updated the [checklist](phase4/README.md#v43-camera-checklist) and added [20 simulator screenshots](phase4/replay/v43-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V44 file and property workers

- Traced [FileMgr delivery and repeated registrations](phase4/README.md#v44-file-and-property-workers) in 96 starts. Checked both subscriber calls and the acknowledgements from two sampled properties.
- Replayed 192 stage-two starts. ShootCapture delivered `0x400` in a worker and ShootBlack delivered `0x800` during construction. Checked both orders, held delivery and declined allocations.
- Updated the [checklist](phase4/README.md#v44-camera-checklist) and added [8 simulator screenshots](phase4/replay/v44-display-observations.md). Natural timing and independent recovery remain open. The V33 package is unchanged.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V45 task queues and FileMgr readiness

- Checked [priorities and worker dispatch](phase4/README.md#queues-and-priorities) in 80 starts. The waiting property worker completed all four registrations before the file pair. Only the deliberately delayed schedule left `0x80` pending in this comparison.
- Traced [23 defaults](phase4/README.md#file-defaults-and-the-original-completion), counts 9,999 and 10,000, corrected delivery and [drive events](phase4/README.md#drive-events-and-outstanding-bits) in 176 starts.
- Updated the [checklist](phase4/README.md#v45-camera-checklist) and added [12 simulator screenshots](phase4/replay/v45-display-observations.md). Physical timing and independent recovery remain open. V33 is unchanged.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V46 worker startup and property delivery

- Followed [task activation and queue traffic](phase4/README.md#first-dispatch-and-queue-traffic) in 80 starts, including one buffered message and three controlled dispatch delays.
- Replayed [lookup and correction](phase4/README.md#stored-values-and-correction-delivery) in 80 starts using private RAM copies of 16 candidate records. An accepted correction queued another FileMgr message.
- Checked [drive events](phase4/README.md#drive-event-sources) in 128 starts and 16 alternate calls. Drive status distinguished success from error even when both completed the startup wait.
- Updated the [checklist](phase4/README.md#v46-camera-checklist) and added [6 simulator screenshots](phase4/replay/v46-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V47 property selection and drive startup

- Replayed [record selection and key 2](phase4/README.md#record-selection-and-key-2) across 128 starts. Checked group-zero callback order, the field FileMgr consumes and a missing provider.
- Followed [initial presence and device selection](phase4/README.md#drive-presence-and-device-types) across 96 starts. Checked the first handler through immediate readiness, retry, timeout and held work.
- Compared [interrupt masking and dispatch holds](phase4/README.md#dispatch-timing) across 80 starts. The earlier startup hold ended before sequencer creation.
- Updated the [checklist](phase4/README.md#v47-camera-checklist) and added [8 simulator screenshots](phase4/replay/v47-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V48 incoming properties and dual drives

- Traced [incoming IPC records](phase4/README.md#incoming-property-records) through both group-zero callbacks and the deferred manager job across 96 starts.
- Ran [serial presence and drive completion](phase4/README.md#serial-presence-and-drive-completion) across 80 starts. FileMgr waited for both present drives, including a second drive returning an error.
- Tested [registration waits and retry](phase4/README.md#registration-waits-and-retry) across 80 starts. A supplied full queue caused a blocking retry. The ordinary replay had spare capacity.
- Updated the [checklist](phase4/README.md#v48-camera-checklist) and added [8 simulator screenshots](phase4/replay/v48-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V49 startup requests and completion

- Traced [local sends](phase4/README.md#external-inputs-and-local-sends) through the serial ring and event 35. External timing is still open.
- Checked the [initialization poll](phase4/README.md#device-poll-and-semaphore) at both boundaries and [queue pressure](phase4/README.md#filemgr-queue-pressure) with eight additional owners.
- Separated the [later FileMgr wait and shutdown callbacks](phase4/README.md#which-wait-receives-0x80) from the earlier count. Across 432 starts, 336 reached verified menus and 96 retained the expected wait.
- Updated the [checklist](phase4/README.md#v49-camera-checklist) and added [8 simulator screenshots](phase4/replay/v49-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V50 worker deadline and FileMgr delivery

- Traced [worker returns](phase4/README.md#worker-return-and-cleanup) on both sides of timeout and semaphore deletion. The test stops at the diagnostic entry.
- Checked [repeated publications](phase4/README.md#registration-and-repeated-publications), [eleven kind-13 fields](phase4/README.md#kind-13-and-queue-depth) and [the stage-three owner](phase4/README.md#the-last-property-owner).
- Verified 400 starts per run with 336 menus, 32 expected waits and 32 diagnostic stops. Updated the [checklist](phase4/README.md#v50-camera-checklist) and added [8 simulator screenshots](phase4/replay/v50-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-28 · V51 device waits and diagnostic delivery

- Tested [DryOS scheduling](phase4/README.md#which-task-runs-at-the-deadline) and [the first transaction](phase4/README.md#the-longer-device-wait) on the same timer list as the startup wait.
- Traced [worker suspension and the abort request](phase4/README.md#worker-suspension-and-the-abort-request). Compared [drive values during delivery](phase4/README.md#drive-values-during-delivery).
- Checked 304 starts per run. The transfer tests stopped at 64 timing observations and the other 240 starts reached verified menus. Updated the [checklist](phase4/README.md#v51-camera-checklist) and added [8 simulator screenshots](phase4/replay/v51-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, screenshots and documentation for the personal fork.

## 2026-12-29 · V52 transfer timing and drive readiness

- Followed [19 queued requests](phase4/README.md#who-completes-the-device-request) through the transfer task and compared [three simultaneous waits](phase4/README.md#three-waits-on-one-timer-list).
- Checked [local abort transmission](phase4/README.md#what-the-abort-sender-finishes) and [drive skip flags with media present](phase4/README.md#when-filemgr-clears-the-skip-flags).
- Repeated 336 offline starts with 176 verified menus, 64 timing observations and 96 pending drive replies per run. Updated the [checklist](phase4/README.md#v52-camera-checklist) and added [8 simulator screenshots](phase4/replay/v52-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V53 startup timing and drive replies

- Traced [startup and device work on one clock](phase4/README.md#startup-and-device-work-on-one-clock), including the final 100 ms wait and interrupt 186.
- Checked [the first follow-up sample](phase4/README.md#what-the-first-follow-up-sample-measures) through local retries and [FileMgr replies](phase4/README.md#which-drive-replies-release-filemgr) in both orders.
- Repeated 384 offline starts with 112 verified menus per run. Updated the [checklist](phase4/README.md#v53-camera-checklist) and added [8 simulator screenshots](phase4/replay/v53-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V54 sample selection and queued work

- Followed [the sample sweep and alignment checks](phase4/README.md#how-the-sweep-selects-a-position) through success, no selection and retry exhaustion.
- Checked [request service after event bit 32 clears](phase4/README.md#when-queued-requests-resume) and [the effect of interrupt status on the next sample](phase4/README.md#how-an-error-affects-the-next-sample).
- Repeated 200 offline starts with 128 verified menus per run. Updated the [checklist](phase4/README.md#v54-camera-checklist) and added [8 simulator screenshots](phase4/replay/v54-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V55 error clearing and request scheduling

- Traced [three error clears](phase4/README.md#what-clears-the-sample-error) and [diagnostic calls on the next sweep](phase4/README.md#what-reads-the-alignment-marker).
- Followed [requests queued during sampling](phase4/README.md#how-requests-wait-during-sampling) through both row queues, including a prior sample error reaching a synchronous caller.
- Repeated 206 offline starts with 96 verified menus per run. Updated the [checklist](phase4/README.md#v55-camera-checklist) and added [8 simulator screenshots](phase4/replay/v55-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V56 sector retries and repeated sampling

- Checked [sector caller decisions](phase4/README.md#how-the-caller-handles-a-row-error), [the queued mode 4 retry](phase4/README.md#from-the-last-sample-to-the-retry) and [drive worker retries](phase4/README.md#drive-worker-retries).
- Compared [repeat requests during and after sampling](phase4/README.md#what-requests-another-sweep) and [marker lifetime across local restart and startup](phase4/README.md#what-resets-the-alignment-marker).
- Repeated 288 offline starts with 272 verified menus per run. Updated the [checklist](phase4/README.md#v56-camera-checklist) and added [8 simulator screenshots](phase4/replay/v56-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V57 sector recovery and read completion

- Traced [recovery through identification](phase4/README.md#recovery-after-the-third-failure) and [the failure-word clear](phase4/README.md#what-clears-the-failure-word). Setup can clear the word and still fail.
- Followed [short reads](phase4/README.md#how-callers-consume-sector-counts) and [FileMgr error completion](phase4/README.md#from-a-failed-read-to-filemgr). Checked [later activity and idle service](phase4/README.md#outstanding-activity-and-idle-service).
- Repeated 308 offline starts with 304 verified menus per run. Updated the [checklist](phase4/README.md#v57-camera-checklist) and added [8 simulator screenshots](phase4/replay/v57-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V58 sampling, drive reuse and idle recovery

- Connected [the worker and FileMgr](phase4/README.md#two-initializer-calls) and traced [named sampling requests](phase4/README.md#named-sampling-requests). A second startup call skipped setup in all 80 ordered starts. A second sample post after timeout remains unverified.
- Followed [one drive object across commands](phase4/README.md#drive-object-reuse), [work after idle](phase4/README.md#activity-after-idle) and [sector contents](phase4/README.md#sector-data-after-readiness-misses) under controlled responses.
- Repeated 184 offline starts with 144 verified menus per run. Updated the [checklist](phase4/README.md#v58-camera-checklist) and added [8 simulator screenshots](phase4/replay/v58-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V59 concurrent sampling and sector consumers

- Ran [both startup callers on one clock](phase4/README.md#two-startup-posts-on-one-clock). Traced [activity release](phase4/README.md#when-activity-is-released) across the event clear and timer changes. The timing on a camera remains unknown.
- Tracked [drive enable](phase4/README.md#drive-enable-through-release-and-setup), [DMA allocation](phase4/README.md#dma-allocation-and-cache-operations), [partition selection](phase4/README.md#which-partition-entry-is-used) and [the next two sectors](phase4/README.md#the-relative-two-sector-check) with simulated responses.
- Repeated 106 offline starts with 64 verified menus per run. Updated the [checklist](phase4/README.md#v59-camera-checklist) and added [8 simulator screenshots](phase4/replay/v59-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V60 duplicate workers and controller timing

- Verified [same-name tasks and repeat registrations](phase4/README.md#what-the-second-setup-registers), including two resource controls and the interrupt enable stores.
- Compared the [GPIO delay](phase4/README.md#timing-without-an-added-filemgr-delay), [shared controller waits](phase4/README.md#controller-wait-order), [queued requests](phase4/README.md#serialization-through-the-worker) and [later activity](phase4/README.md#outstanding-activity-after-sampling). The controller timings are supplied.
- Repeated 94 starts with 64 verified menus per pass. Updated the [checklist](phase4/README.md#v60-camera-checklist) and added [8 simulator screenshots](phase4/replay/v60-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with host tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V61 property delivery and DMA worker waits

- Traced [single and duplicate subscriptions](phase4/README.md#drive-property-delivery) through all four keys, including the FileMgr and power callbacks on the shared key.
- Followed the [queued diagnostic](phase4/README.md#queued-request-after-the-deadline), [remaining controller waiter](phase4/README.md#remaining-controller-waiter) and [both DMA workers](phase4/README.md#filemgr-and-the-two-workers). The original event post was a separate control.
- Repeated 106 starts with 68 verified menus per pass. Updated the [checklist](phase4/README.md#v61-camera-checklist) and added [8 simulator screenshots](phase4/replay/v61-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V62 property queues and FileMgr resumption

- Traced the [power change and worker queues](phase4/README.md#property-request-and-queue-order) with one and two drive registrations. Added owner, transmit gate and ring wrap checks.
- Followed [two controller waits](phase4/README.md#the-next-controller-completions), the [idle callback and explicit FileMgr resume](phase4/README.md#filemgr-after-the-late-completion) and a [later tuning request](phase4/README.md#activity-after-another-sweep).
- Repeated 108 starts with 76 verified menus per pass. Updated the [checklist](phase4/README.md#v62-camera-checklist) and added [8 simulator screenshots](phase4/replay/v62-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V63 drive reports and resumed sampling

- Compared [two drive reports and the group-four owner](phase4/README.md#drive-publication-and-serial-output) through both queues and serial interrupts.
- Followed [FileMgr after an explicit resume](phase4/README.md#filemgr-after-the-explicit-resume) and [two bit-16 producers](phase4/README.md#other-wake-and-resume-paths). An outstanding count survived both signals.
- Repeated 82 starts including 68 verified menus per pass. Updated the [checklist](phase4/README.md#v63-camera-checklist) and added [8 simulator screenshots](phase4/replay/v63-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V64 grouped reports and USB driver signals

- Traced [all 26 fields](phase4/README.md#all-26-fields-of-the-grouped-report) and compared drive report order before and after the serial clocks.
- Checked [full, partial and unchanged samples](phase4/README.md#data-after-readiness-misses) and followed [USB driver signals and idle timer suppression](phase4/README.md#usb-driver-and-conditional-signals).
- Added six host tests covering 92 starts per pass, including 72 verified menus. Updated the [checklist](phase4/README.md#v64-camera-checklist) and added [8 simulator screenshots](phase4/replay/v64-display-observations.md). V33 remains unchanged and camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, simulator captures and documentation for the personal fork.

## 2026-12-29 · V65 USB completion and recovery

- Connected the [USB request and worker](phase4/README.md#usb-requests-and-waits) and checked [both orders at the deadline](phase4/README.md#two-orders-at-the-same-deadline).
- Followed the [second end](phase4/README.md#cleanup-and-the-second-end-call) and the [timer callback](phase4/README.md#what-the-callback-delivers). Recovery remains open.
- Added five host tests covering 84 starts per pass, with 64 verified menus. Added the Prism progress chart and updated the [checklist](phase4/README.md#v65-camera-checklist) and [8 simulator screenshots](phase4/replay/v65-display-observations.md). V33 is unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, simulator captures, progress tracking and documentation for the personal fork.

## 2026-12-30 · V66 callback decisions and late completions

- Traced the [selector and event wait](phase4/README.md#selector-2-and-the-three-second-wait), [callback target](phase4/README.md#manager-messages-and-the-registered-callback) and [paired channel delivery](phase4/README.md#paired-channel-delivery).
- Compared [four orderings around sender suspension and cleanup](phase4/README.md#late-completion-and-cleanup). The sender needed an explicit resume in the replay. Independent recovery remains open.
- Added five host tests with 92 starts per pass and a separate test of 172 altered observations. Shared the V65 manager fixture. Updated the [checklist](phase4/README.md#v66-camera-checklist), README progress chart and [eight simulator screenshots](phase4/replay/v66-display-observations.md). V33 remains unchanged. Camera tests remain on hold.
- Codex assisted with offline tests, analysis, validation, simulator captures, progress tracking and documentation for the personal fork.

## 2026-12-30 · V67 selector registration and reply matching

- All three group lists include the selector reply. In the replay a status-zero reply completed the wait even when its low word described the opposite operation.
- Added [offline tests](phase4/README.md#v67-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v67-camera-checklist), progress chart and [eight screenshots](phase4/replay/v67-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V68 callback gates and output state

- A callback saved zero while its output stayed at one. Clearing the first gate left the next identical delivery silent. A fresh saved value allowed the change through.
- Added [offline tests](phase4/README.md#v68-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v68-camera-checklist), progress chart and [eight screenshots](phase4/replay/v68-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V69 USB completion reuse and mode selection

- The next USB selection could use a completion left by cleanup. With the same new reply of 1, the sender selected mode 2 when it ran first and mode 1 when the worker ran first.
- Added [offline tests](phase4/README.md#v69-validation) with 78 starts per pass. Updated the [checklist](phase4/README.md#v69-camera-checklist), progress chart and [eight screenshots](phase4/replay/v69-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V70 property producers and independent resumption

- Two property lists overlap. A separate helper requests a one-second pause between channel changes. In the replay, timer checks and a DMA wake left the USB sender suspended.
- Added [offline tests](phase4/README.md#v70-validation) with 72 starts per pass. Updated the [checklist](phase4/README.md#v70-camera-checklist), progress chart and [eight screenshots](phase4/replay/v70-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V71 channel record ownership and initial delivery

- Registration immediately delivers current values to the first matching slot. Repeating the same mask leaves the old callback and context in place. Removing the first match transfers the next notification to the next matching slot.
- Added [offline tests](phase4/README.md#v71-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v71-camera-checklist), progress chart and [eight screenshots](phase4/replay/v71-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V72 queued property delivery and acknowledgment

- The active property key gates acknowledgment. Both paths pass the last stored handle when the key matches. Path 5 updates channel state and path 6 calls the first registered owner.
- Added [offline tests](phase4/README.md#v72-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v72-camera-checklist), progress chart and [eight screenshots](phase4/replay/v72-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V73 Ceres request and completion timing

- The direct channel change belongs to a Ceres job completion. Submitting the job leaves it pending. With a matching record, explicit completion sends two pairs of manager messages around a sleep request.
- Added [offline tests](phase4/README.md#v73-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v73-camera-checklist), progress chart and [eight screenshots](phase4/replay/v73-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V74 channel delivery during a USB wait

- Four channel messages could queue while the USB sender held the manager lock. A timely USB completion let the manager drain them. After suspension, the same messages and a late completion left the sender stopped until explicit resume.
- Added [offline tests](phase4/README.md#v74-validation) with 80 starts per pass. Updated the [checklist](phase4/README.md#v74-camera-checklist), progress chart and [eight screenshots](phase4/replay/v74-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V75 nested USB register waits

- A successful USB sample needs at least 12 separate register waits. One rejected status followed by a valid reply needs 24. Each wait has its own five-second limit.
- Added [offline tests](phase4/README.md#v75-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v75-camera-checklist), progress chart and [eight screenshots](phase4/replay/v75-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V76 USB transfers through the controller worker

- The controller waits one second per transfer. A missing interrupt still led to a callback in replay. Retaining the previous halfword forced a second status attempt.
- Added [offline tests](phase4/README.md#v76-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v76-camera-checklist), progress chart and [eight screenshots](phase4/replay/v76-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V77 USB deadlines during successful transfers

- A pending USB setup timed out in replay while every controller transfer succeeded. At exactly 15 seconds, the order of completion and timer service determined the outcome.
- Added [offline tests](phase4/README.md#v77-validation) with 88 starts per pass. Updated the [checklist](phase4/README.md#v77-camera-checklist), progress chart and [eight screenshots](phase4/replay/v77-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V78 diagnostic queue progress and camera readiness

- Freeing a diagnostic queue slot let the report finish. The USB caller then suspended. Draining the report and advancing the scheduler did not release setup.
- Added [offline tests](phase4/README.md#v78-validation) with 76 starts per pass. Updated the [checklist](phase4/README.md#v78-camera-checklist), progress chart and [eight screenshots](phase4/replay/v78-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V79 USB flag readers and writebacks

- Eight command paths read bit 0x4000 before writing it back. The reply paths read 0x2000 separately. None of the tested writes established what first raised either flag.
- Added [offline tests](phase4/README.md#v79-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v79-camera-checklist), progress chart and [eight screenshots](phase4/replay/v79-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V80 USB scan and interrupt timing

- The startup scan rereads the reply flag before posting message 21. An interrupt can post the same message during a status request. The worker checks the flag again when it handles the message.
- Added [offline tests](phase4/README.md#v80-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v80-camera-checklist), progress chart and [eight screenshots](phase4/replay/v80-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V81 diagnostic processing after the sleep request

- After the sleep service returned, the diagnostic worker merged records from two buffers and went back to receive another message. The tested path issued no USB resume.
- Added [offline tests](phase4/README.md#v81-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v81-camera-checklist), progress chart and [eight screenshots](phase4/replay/v81-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V82 diagnostic wake and USB recovery

- The diagnostic worker processed four records and returned to its queue after both normal and early wakes. The USB setup caller stayed suspended in all 12 worker runs.
- Added [offline tests](phase4/README.md#v82-validation) with 76 starts per pass. Updated the [checklist](phase4/README.md#v82-camera-checklist), progress chart and [eight screenshots](phase4/replay/v82-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V83 USB setup wait batches

- One setup wait can request 500 sleeps of 20 ms before returning failure. The full replay counted five million register reads and 10 seconds of requested sleep.
- Added [offline tests](phase4/README.md#v83-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v83-camera-checklist), progress chart and [eight screenshots](phase4/replay/v83-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V84 USB transmit readiness and block waits

- Transmit uses two different polling rules. The first rejected a match on read 10,000. The next still accepted a match on read 10,006.
- Added [offline tests](phase4/README.md#v84-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v84-camera-checklist), progress chart and [eight screenshots](phase4/replay/v84-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V85 USB receive limits and reply stride

- Both receive checks accepted a match on read 9,999 and returned failure on read 10,000. Register 14 supplied the receive stride.
- Added [offline tests](phase4/README.md#v85-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v85-camera-checklist), progress chart and [eight screenshots](phase4/replay/v85-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V86 USB setup transfer results and final status

- The full setup replay requested 295 block services and 335 register accesses. A valid final status still signaled completion after any one of three controlled transfer stops.
- Added [offline tests](phase4/README.md#v86-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v86-camera-checklist), progress chart and [eight screenshots](phase4/replay/v86-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V87 USB block queues and callback waits

- Both setup block wrappers used the same queue and event bit. The receive wait requested 60,000 ms and the transmit wait passed zero. Neither callback signaled the manager directly.
- Added [offline tests](phase4/README.md#v87-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v87-camera-checklist), progress chart and [eight screenshots](phase4/replay/v87-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V88 USB flag samples and controller history

- With the simulated return port held unchanged across missed interrupts, both USB flag checks could pass on an earlier register 13 value. The hardware source of either flag remains open.
- Added [offline tests](phase4/README.md#v88-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v88-camera-checklist), progress chart and [eight screenshots](phase4/replay/v88-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V89 USB setup sleep totals across two channel waits

- Two exhausted channel waits requested 20,040 ms of sleep in one setup. This exceeds the outer 15-second wait even with no assigned cost for the ten million register reads.
- Added [offline tests](phase4/README.md#v89-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v89-camera-checklist), progress chart and [eight screenshots](phase4/replay/v89-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V90 USB setup deadlines and independent wake checks

- The setup timer expired during the second channel wait in replay. A late completion and separate task wakes left the caller suspended. Startup also selected different inputs for channel readiness and final status.
- Added [offline tests](phase4/README.md#v90-validation) with 72 starts per pass. Updated the [checklist](phase4/README.md#v90-camera-checklist), progress chart and [eight screenshots](phase4/replay/v90-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V91 immediate USB caller dispatch

- Dispatching the caller at 15 seconds produced the timeout report before the driver signaled. Completion at 20,040 ms left an unused token and the caller stayed suspended.
- Added [offline tests](phase4/README.md#v91-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v91-camera-checklist), progress chart and [eight screenshots](phase4/replay/v91-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V92 USB input registration and startup event

- Startup signaled mask 0x4000 on first and repeat calls. The USB ready and reply checks still depended on separate register reads.
- Added [offline tests](phase4/README.md#v92-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v92-camera-checklist), progress chart and [eight screenshots](phase4/replay/v92-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V93 USB status samples at the retry limits

- Dropping both inputs after the ready read did not cancel a valid reply. A retried reply had ten times the initial poll limit and no final diagnostic sample.
- Added [offline tests](phase4/README.md#v93-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v93-camera-checklist), progress chart and [eight screenshots](phase4/replay/v93-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V94 USB return port sample timing

- The flag poll saw the value present at the controller load. A change before the callback but after that load did not change the result.
- Added [offline tests](phase4/README.md#v94-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v94-camera-checklist), progress chart and [eight screenshots](phase4/replay/v94-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V95 late controller interrupts and flag delivery

- An interrupt before the return-port load could still change the reported flag after the wait failed. A later error could leave the controller error word set.
- Added [offline tests](phase4/README.md#v95-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v95-camera-checklist), progress chart and [eight screenshots](phase4/replay/v95-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V96 notification reply timing after a missed flag

- After 10,001 misses the notification handler read the reply words if the registered input stayed high. A low input at the recheck stopped that read.
- Added [offline tests](phase4/README.md#v96-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v96-camera-checklist), progress chart and [eight screenshots](phase4/replay/v96-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V97 USB reply routing and local updates

- Two reply types selected callbacks, one stored a combined word and two sent driver messages. No direct route in the tested table sent driver command 2.
- Added [offline tests](phase4/README.md#v97-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v97-camera-checklist), progress chart and [eight screenshots](phase4/replay/v97-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V98 USB callback registration and cleanup

- Registration installed two reply handlers. Reply 13 cleared two client words even with an inactive owner. Cleanup restored both default handlers.
- Added [offline tests](phase4/README.md#v98-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v98-camera-checklist), progress chart and [eight screenshots](phase4/replay/v98-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V99 USB client messages after a reply

- With selector 2, reply 1 incremented a counter and sent client message 10. A failed post used a second service with the same buffer. Reply 13 reset the counter.
- Added [offline tests](phase4/README.md#v99-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v99-camera-checklist), progress chart and [eight screenshots](phase4/replay/v99-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V100 Late USB completion and client waits

- Two client waits took the late setup signal with their own commands still queued. The original setup caller stayed suspended until explicit resume.
- Added [offline tests](phase4/README.md#v100-validation) with 76 starts per pass. Updated the [checklist](phase4/README.md#v100-camera-checklist), progress chart and [eight screenshots](phase4/replay/v100-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V101 USB client startup object check

- Client messages 10 and 11 were ignored without a matching object. Message 2 reached the open sequence with no object present.
- Added [offline tests](phase4/README.md#v101-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v101-camera-checklist), progress chart and [eight screenshots](phase4/replay/v101-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V102 USB client object publication

- Message 2 built and published a marked client object. Both later message types reached dispatch after the enable call returned.
- Added [offline tests](phase4/README.md#v102-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v102-camera-checklist), progress chart and [eight screenshots](phase4/replay/v102-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V103 USB enable wait before commands 26 and 27

- The first enable posted command 22 and waited on the setup handle. An already active driver skipped this earlier wait.
- Added [offline tests](phase4/README.md#v103-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v103-camera-checklist), progress chart and [eight screenshots](phase4/replay/v103-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V104 Initial USB client packets from both drivers

- Startup registered the same callback with two drivers. Both called it immediately. Two zero states produced two close packets and no open request.
- Added [offline tests](phase4/README.md#v104-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v104-camera-checklist), progress chart and [eight screenshots](phase4/replay/v104-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V105 USB setup status and the open callback

- The late status write left both initial packets unchanged. Only the returning caller posted an open for status 2. Status 1 sent driver command 27 instead.
- Added [offline tests](phase4/README.md#v105-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v105-camera-checklist), progress chart and [eight screenshots](phase4/replay/v105-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V106 Cold USB registration from initialized data

- Both driver states started at zero and remained zero through registration. The two immediate callbacks produced close packets. Neither opened the client.
- Added [offline tests](phase4/README.md#v106-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v106-camera-checklist), progress chart and [eight screenshots](phase4/replay/v106-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V107 USB command 26 and client status timing

- When command 26 ran first, the client saw status 1 and sent command 27. When the wait returned early, the client used the previous status 2 and kept that decision after the update.
- Added [offline tests](phase4/README.md#v107-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v107-camera-checklist), progress chart and [eight screenshots](phase4/replay/v107-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V108 USB command 27 and the client close request

- Command 27 signaled on either input level. A successful client wait led to message 3 even when the worker ran later. The setup status stayed at 2.
- Added [offline tests](phase4/README.md#v108-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v108-camera-checklist), progress chart and [eight screenshots](phase4/replay/v108-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V109 USB state delivery across a suspended caller

- With both callbacks installed before timeout, the two initial close packets were the only client posts until explicit resume. The late completion stayed pending.
- Added [offline tests](phase4/README.md#v109-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v109-camera-checklist), progress chart and [eight screenshots](phase4/replay/v109-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V110 USB completion reuse and startup recovery

- Cold startup did not reproduce signal reuse. With delayed registration, command 22 took the pending signal only after explicit resume. In separate controls, commands 26 and 27 each left another signal without waking the original caller.
- Added [offline tests](phase4/README.md#v110-validation) with 76 starts per pass. Updated the [checklist](phase4/README.md#v110-camera-checklist), progress chart and [eight screenshots](phase4/replay/v110-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V111 USB selector and mode releases

- The release paths cleared the published mode but retained the selector. A separate setter wrote the selector alone.
- Added [offline tests](phase4/README.md#v111-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v111-camera-checklist), progress chart and [eight screenshots](phase4/replay/v111-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V112 USB selector publication and cleanup

- Both setup wrappers selected 2 only after reading status 2 with the gate enabled. Manager cleanup cleared the mode and retained that selection.
- Added [offline tests](phase4/README.md#v112-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v112-camera-checklist), progress chart and [eight screenshots](phase4/replay/v112-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V113 USB client close and direct selector update

- A marked client closing with a pending switch to driver 2 wrote selector 2 and posted another open. The current mode remained zero.
- Added [offline tests](phase4/README.md#v113-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v113-camera-checklist), progress chart and [eight screenshots](phase4/replay/v113-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V114 USB callback teardown before reopen

- All three closes restored the default callbacks before releasing the object. The queued reopen reached construction after both old buffers had been overwritten.
- Added [offline tests](phase4/README.md#v114-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v114-camera-checklist), progress chart and [eight screenshots](phase4/replay/v114-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V115 USB driver retention across client reopen

- The reconstructed client skipped command 22 when the driver stayed active. Clearing the active word before the same reopen added a post and wait.
- Added [offline tests](phase4/README.md#v115-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v115-camera-checklist), progress chart and [eight screenshots](phase4/replay/v115-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V116 USB enable after a failed post or wait

- Enable marked the driver active before posting 22. A second call skipped the post in all four service outcomes.
- Added [offline tests](phase4/README.md#v116-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v116-camera-checklist), progress chart and [eight screenshots](phase4/replay/v116-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V117 USB command 22 worker and completion

- Command 22 read register 24 twice. With the final bit clear the worker called the registration service and gave the driver signal even on a nonzero registration result.
- Added [offline tests](phase4/README.md#v117-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v117-camera-checklist), progress chart and [eight screenshots](phase4/replay/v117-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V118 USB notice order during command 22

- The final reply bit caused a command 21 post before interrupt registration. A failed notice send still allowed the enable completion.
- Added [offline tests](phase4/README.md#v118-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v118-camera-checklist), progress chart and [eight screenshots](phase4/replay/v118-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V119 USB reply timing at the enable return

- Only a reply still present after the client returned from enable reached its queue as message 10.
- Added [offline tests](phase4/README.md#v119-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v119-camera-checklist), progress chart and [eight screenshots](phase4/replay/v119-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V120 USB scan reply through command 27

- The reply that reached the enabled client led to command 27 and a new close packet with target 1 at both pin levels.
- Added [offline tests](phase4/README.md#v120-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v120-camera-checklist), progress chart and [eight screenshots](phase4/replay/v120-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V121 USB stop on the switch to selector 1

- An active driver posted command 23 before the client changed the selector from 2 to 1. The inactive comparison skipped that wait.
- Added [offline tests](phase4/README.md#v121-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v121-camera-checklist), progress chart and [eight screenshots](phase4/replay/v121-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V122 USB alternate driver open source

- Alternate initialization set its state to 1 and invoked the registered client callback. It posted an open in both first and repeated initialization.
- Added [offline tests](phase4/README.md#v122-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v122-camera-checklist), progress chart and [eight screenshots](phase4/replay/v122-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V123 USB alternate callback and message selection

- The alternate open installed the type 1 callback. Invoking it with the carried count of 1 posted client message 11.
- Added [offline tests](phase4/README.md#v123-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v123-camera-checklist), progress chart and [eight screenshots](phase4/replay/v123-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V124 USB return request from command 26

- Status 2 caused the alternate state callback to queue close 3. Status 1 led to command 27 and kept the alternate client.
- Added [offline tests](phase4/README.md#v124-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v124-camera-checklist), progress chart and [eight screenshots](phase4/replay/v124-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V125 USB selector round trip and second enable

- The client reached selector 2 again through a posted close and open. It issued a new command 22 because stopping USB had cleared its active word.
- Added [offline tests](phase4/README.md#v125-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v125-camera-checklist), progress chart and [eight screenshots](phase4/replay/v125-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V126 USB command 22 completion after setup reuse

- After enable took the late setup signal the worker processed 22 and left a new signal on the same semaphore.
- Added [offline tests](phase4/README.md#v126-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v126-camera-checklist), progress chart and [eight screenshots](phase4/replay/v126-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V127 USB notice with a pending enable signal

- Command 21 forwarded message 10 behind a duplicate open while the command 22 signal stayed pending.
- Added [offline tests](phase4/README.md#v127-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v127-camera-checklist), progress chart and [eight screenshots](phase4/replay/v127-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V128 USB command 27 takes the enable signal

- The duplicate open made no additional wait. Message 10 then led to a command 27 wait that consumed the pending enable signal before 27 ran.
- Added [offline tests](phase4/README.md#v128-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v128-camera-checklist), progress chart and [eight screenshots](phase4/replay/v128-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V129 USB enable and wake while setup stays suspended

- The isolated enable completed and both tasks recorded a wake. The original sender stayed suspended until the explicit resume control.
- Added [offline tests](phase4/README.md#v129-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v129-camera-checklist), progress chart and [eight screenshots](phase4/replay/v129-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V130 USB selector and independent recovery

- The selected client completed enable while the original setup caller stayed suspended. Only the explicit resume control produced the additional open.
- Added [offline tests](phase4/README.md#v130-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v130-camera-checklist), progress chart and [eight screenshots](phase4/replay/v130-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V131 Alternate USB state edges

- Two entries set and clear the alternate state. Only a change invokes the registered listener.
- Added [offline tests](phase4/README.md#v131-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v131-camera-checklist), progress chart and [eight screenshots](phase4/replay/v131-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V132 Alternate USB table registration

- The fifth table registers five events and one state. The packet pool appears only after all five tables accept their initial selection.
- Added [offline tests](phase4/README.md#v132-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v132-camera-checklist), progress chart and [eight screenshots](phase4/replay/v132-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V133 Alternate USB packet routing

- Group 4 used the larger channel. The worker selected the fifth handle from the record and released that record after dispatch.
- Added [offline tests](phase4/README.md#v133-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v133-camera-checklist), progress chart and [eight screenshots](phase4/replay/v133-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V134 Alternate USB queue ownership

- A rejected send released the 16-byte wrapper. The separate 28-byte record remained with the caller at the return boundary.
- Added [offline tests](phase4/README.md#v134-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v134-camera-checklist), progress chart and [eight screenshots](phase4/replay/v134-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V135 Alternate USB interrupt event selection

- The top byte of the pending word selects events 0 through 3. Bit 28 produces group 4 event 2 before the client notifications.
- Added [offline tests](phase4/README.md#v135-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v135-camera-checklist), progress chart and [eight screenshots](phase4/replay/v135-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V136 Alternate USB interrupt masking

- The interrupt handler acknowledged unmasked bit 28 and set its inhibit bit before posting event 2. A masked bit stayed pending in the replay.
- Added [offline tests](phase4/README.md#v136-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v136-camera-checklist), progress chart and [eight screenshots](phase4/replay/v136-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V137 Alternate USB worker delivery

- The worker copied the envelope fields before freeing it. With the channel active it dispatched the body and returned it to the packet pool.
- Added [offline tests](phase4/README.md#v137-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v137-camera-checklist), progress chart and [eight screenshots](phase4/replay/v137-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V138 Alternate USB state machine delivery

- The copied dispatcher reached the alternate event handler through the fifth table. Both controls returned the body to the pool.
- Added [offline tests](phase4/README.md#v138-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v138-camera-checklist), progress chart and [eight screenshots](phase4/replay/v138-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V139 Alternate USB re-enable after dispatch

- The worker restored eligibility for bit 28 after its callback. Bit 16 selected one of two register pairs.
- Added [offline tests](phase4/README.md#v139-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v139-camera-checklist), progress chart and [eight screenshots](phase4/replay/v139-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V140 Alternate USB repeated delivery

- A second pending bit survived the simulated mask interval and produced another message 11 when the interrupt ran again. Withdrawing it prevented the repeat.
- Added [offline tests](phase4/README.md#v140-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v140-camera-checklist), progress chart and [eight screenshots](phase4/replay/v140-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V141 Duplicate USB open service ownership

- The second open published a different object and four new service handles. Both objects reported the same driver.
- Added [offline tests](phase4/README.md#v141-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v141-camera-checklist), progress chart and [eight screenshots](phase4/replay/v141-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V142 Duplicate USB client close selection

- The ordinary close retired the currently published object and its services. After two opens the first object retained its marker and original service fields.
- Added [offline tests](phase4/README.md#v142-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v142-camera-checklist), progress chart and [eight screenshots](phase4/replay/v142-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V143 USB close helper and published client

- The close helper accepted a marked earlier object when explicitly given that pointer. It restored shared callbacks while the published client pointer stayed unchanged.
- Added [offline tests](phase4/README.md#v143-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v143-camera-checklist), progress chart and [eight screenshots](phase4/replay/v143-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V144 USB driver registration on duplicate open

- Both callback rows were replaced on the second open. The client objects held the same driver pointer.
- Added [offline tests](phase4/README.md#v144-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v144-camera-checklist), progress chart and [eight screenshots](phase4/replay/v144-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V145 USB callback delivery after replacement

- Both installed rows sent message 5 with the supplied argument. Clearing the owner gate suppressed delivery.
- Added [offline tests](phase4/README.md#v145-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v145-camera-checklist), progress chart and [eight screenshots](phase4/replay/v145-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V146 USB callback rows during ordinary close

- The ordinary close restored the completion callback and row 1. Row 2 remained unchanged at the observed return.
- Added [offline tests](phase4/README.md#v146-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v146-camera-checklist), progress chart and [eight screenshots](phase4/replay/v146-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V147 USB callback ownership across command 23

- The command 23 worker completed before client cleanup. Neither registered row changed during that worker turn.
- Added [offline tests](phase4/README.md#v147-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v147-camera-checklist), progress chart and [eight screenshots](phase4/replay/v147-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V148 USB registration after a completed stop

- The next open used a new client, installed both rows and issued command 22 after either preceding close sequence.
- Added [offline tests](phase4/README.md#v148-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v148-camera-checklist), progress chart and [eight screenshots](phase4/replay/v148-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V149 USB delayed client reuse

- Only client field 40 equal to 1 took the 200 ms sleep and reused the current object. Both other inputs replaced it.
- Added [offline tests](phase4/README.md#v149-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v149-camera-checklist), progress chart and [eight screenshots](phase4/replay/v149-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V150 USB close before delayed reuse

- When reuse was requested, close retained the object. Only service output 1 kept the reuse request for the next open.
- Added [offline tests](phase4/README.md#v150-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v150-camera-checklist), progress chart and [eight screenshots](phase4/replay/v150-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V151 USB stop and the pending command 27 signal

- A direct stop posted command 23, cleared active state and consumed the existing command 27 signal. Repeating stop added no work.
- Added [offline tests](phase4/README.md#v151-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v151-camera-checklist), progress chart and [eight screenshots](phase4/replay/v151-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V152 USB worker completion after stop returns

- Command 23 ran once, set the stop marker and signalled the same completion the caller had just taken.
- Added [offline tests](phase4/README.md#v152-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v152-camera-checklist), progress chart and [eight screenshots](phase4/replay/v152-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V153 USB client stop from the posted close

- The client consumed packet five and took the command 27 signal with command 23 still queued. The stop worker left a new signal.
- Added [offline tests](phase4/README.md#v153-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v153-camera-checklist), progress chart and [eight screenshots](phase4/replay/v153-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V154 USB stop worker before the client wait

- The command 23 signal returned zero with one completion already pending. The count stayed at one. The next take emptied it.
- Added [offline tests](phase4/README.md#v154-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v154-camera-checklist), progress chart and [eight screenshots](phase4/replay/v154-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V155 USB stop rejection and repeat calls

- Stop cleared activity before the send. A rejection freed the message and still reached the wait. A repeat stop skipped the post in all four comparisons.
- Added [offline tests](phase4/README.md#v155-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v155-camera-checklist), progress chart and [eight screenshots](phase4/replay/v155-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V156 USB client state at the stop diagnostic

- The stop diagnostic saw USB selected and the client still published with driver activity already clear. Both post outcomes reached the same boundary.
- Added [offline tests](phase4/README.md#v156-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v156-camera-checklist), progress chart and [eight screenshots](phase4/replay/v156-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V157 USB alternate selection after a stop report

- With a returning stop diagnostic, both post outcomes allowed cleanup and alternate selection. Dispatching a delayed accepted stop preserved the new selection.
- Added [offline tests](phase4/README.md#v157-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v157-camera-checklist), progress chart and [eight screenshots](phase4/replay/v157-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V158 USB stop with the setup caller suspended

- Enable and stop completed with the selector still zero. Wake requests and four scheduler checks left the setup caller suspended.
- Added [offline tests](phase4/README.md#v158-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v158-camera-checklist), progress chart and [eight screenshots](phase4/replay/v158-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V159 USB reactivation before setup resumes

- Re-enabling took the pending stop signal. The next active call skipped the wait, and the suspended setup caller still required explicit resume in this replay.
- Added [offline tests](phase4/README.md#v159-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v159-camera-checklist), progress chart and [eight screenshots](phase4/replay/v159-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V160 USB client stop before setup resumes

- With selector 2 supplied, the posted client requests reached stop while setup was suspended. Two wakes and four scheduler checks produced no independent continuation.
- Added [offline tests](phase4/README.md#v160-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v160-camera-checklist), progress chart and [eight screenshots](phase4/replay/v160-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V161 Cold USB callback order

- Both initial callbacks ran with all four selector fields zero. The first ran before USB replaced its default handler.
- Added [offline tests](phase4/README.md#v161-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v161-camera-checklist), progress chart and [eight screenshots](phase4/replay/v161-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V162 Startup event after cold USB registration

- The caller posted event 0x4000 with the selector still zero on both success and error paths.
- Added [offline tests](phase4/README.md#v162-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v162-camera-checklist), progress chart and [eight screenshots](phase4/replay/v162-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V163 Repeated startup with a retained selector

- Re-entering startup after event publication posted the event again without changing the selector or repeating callback registration.
- Added [offline tests](phase4/README.md#v163-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v163-camera-checklist), progress chart and [eight screenshots](phase4/replay/v163-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V164 USB status readback and selection gate

- Status 2 could return while the selector and current mode remained zero. A zero gate published the alternate selection.
- Added [offline tests](phase4/README.md#v164-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v164-camera-checklist), progress chart and [eight screenshots](phase4/replay/v164-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V165 Repeated USB startup at stage four

- A repeated event cleared only the USB bit. The stage posted when that bit was the last outstanding one.
- Added [offline tests](phase4/README.md#v165-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v165-camera-checklist), progress chart and [eight screenshots](phase4/replay/v165-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V166 File and USB event ordering

- Both orders posted stage 4 exactly once. A duplicate of either bit returned 3.
- Added [offline tests](phase4/README.md#v166-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v166-camera-checklist), progress chart and [eight screenshots](phase4/replay/v166-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V167 Stage completion after a rejected post

- When the post returned 9 the pending mask stayed empty. Repeating either event returned 3 without another post.
- Added [offline tests](phase4/README.md#v167-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v167-camera-checklist), progress chart and [eight screenshots](phase4/replay/v167-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V168 Stage four dispatch after USB registration

- Both completion orders selected the same handler with the next mask already installed.
- Added [offline tests](phase4/README.md#v168-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v168-camera-checklist), progress chart and [eight screenshots](phase4/replay/v168-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V169 Stage four callback preparation

- The selected handler reached callback setup after a service error and, conditionally, after an allocation report.
- Added [offline tests](phase4/README.md#v169-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v169-camera-checklist), progress chart and [eight screenshots](phase4/replay/v169-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V170 Stage five callback values

- The callback cleared 0x200000 for 0 and 256. Value 255 left it pending.
- Added [offline tests](phase4/README.md#v170-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v170-camera-checklist), progress chart and [eight screenshots](phase4/replay/v170-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V171 Final startup event order

- Every permutation posted index 5 only after all three pending bits cleared. The selector stayed zero.
- Added [offline tests](phase4/README.md#v171-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v171-camera-checklist), progress chart and [eight screenshots](phase4/replay/v171-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V172 Final startup worker dispatch

- The sequencer advanced to index 6 before reaching the final handler services. Both optional paths left the selection words zero.
- Added [offline tests](phase4/README.md#v172-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v172-camera-checklist), progress chart and [eight screenshots](phase4/replay/v172-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V173 Final startup sequence release

- The worker requested queue deletion and sequence release with the USB selector and mode still zero.
- Added [offline tests](phase4/README.md#v173-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v173-camera-checklist), progress chart and [eight screenshots](phase4/replay/v173-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V174 Manager row selection

- The active index selected one of three pairs of settings. An unset index logged twice and supplied two zeroes.
- Added [offline tests](phase4/README.md#v174-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v174-camera-checklist), progress chart and [eight screenshots](phase4/replay/v174-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V175 Setup configuration filters

- Bit 4 of the first configuration field or a second field equal to 4, 6, 7 or 8 returned early before preparation.
- Added [offline tests](phase4/README.md#v175-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v175-camera-checklist), progress chart and [eight screenshots](phase4/replay/v175-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V176 Manager row conditions

- Two odd settings bypassed the optional sample when the configuration word was zero. Other pairs ran the sample first.
- Added [offline tests](phase4/README.md#v176-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v176-camera-checklist), progress chart and [eight screenshots](phase4/replay/v176-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V177 Manager sample provider

- The sampled word controlled the request. Only a sample of 1 and a transition reply of 1 deferred preparation.
- Added [offline tests](phase4/README.md#v177-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v177-camera-checklist), progress chart and [eight screenshots](phase4/replay/v177-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V178 Deferred setup with an unset configuration

- Four local conditions deferred setup when the setting was all ones. A zero setting bypassed them.
- Added [offline tests](phase4/README.md#v178-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v178-camera-checklist), progress chart and [eight screenshots](phase4/replay/v178-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V179 Setup transition request and reversal

- A transition result of 1 deferred preparation. With other results only a nonzero manager request ran the reverse transition.
- Added [offline tests](phase4/README.md#v179-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v179-camera-checklist), progress chart and [eight screenshots](phase4/replay/v179-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V180 Setup preparation and timer ownership

- Configuration value 3 skipped choice and retained the old timer slot. The other values reached the timer only after choice returned.
- Added [offline tests](phase4/README.md#v180-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v180-camera-checklist), progress chart and [eight screenshots](phase4/replay/v180-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V181 USB publication with an active driver

- With the driver already active and status 2 retained, the manager published USB without posting command 24. Configuration value 3 skipped publication.
- Added [offline tests](phase4/README.md#v181-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v181-camera-checklist), progress chart and [eight screenshots](phase4/replay/v181-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V182 USB open before selector publication

- The registered USB callback posted an open after the two cold closes while selector and mode were still zero. The timer call came later.
- Added [offline tests](phase4/README.md#v182-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v182-camera-checklist), progress chart and [eight screenshots](phase4/replay/v182-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V183 Client dispatch before driver release

- Running the client before driver release reached diagnostic 0x52C with no published object. Continuing the manager then published 2.
- Added [offline tests](phase4/README.md#v183-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v183-camera-checklist), progress chart and [eight screenshots](phase4/replay/v183-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V184 Client dispatch after publication

- The same packets opened a USB client and posted command 22 after selector publication and before timer registration.
- Added [offline tests](phase4/README.md#v184-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v184-camera-checklist), progress chart and [eight screenshots](phase4/replay/v184-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V185 Client dispatch between publication stores

- The selector alone allowed the client to open. Client enable and the returning manager both published mode 2.
- Added [offline tests](phase4/README.md#v185-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v185-camera-checklist), progress chart and [eight screenshots](phase4/replay/v185-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V186 Client cleanup during suspended setup

- Releasing the client restored the default callbacks. The selector stayed 2 with mode and USB progress zero, and setup remained suspended.
- Added [offline tests](phase4/README.md#v186-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v186-camera-checklist), progress chart and [eight screenshots](phase4/replay/v186-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V187 Alternate selection during suspended setup

- The close reached alternate mode 1 and left one USB completion pending. Neither suspended task continued before explicit resume.
- Added [offline tests](phase4/README.md#v187-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v187-camera-checklist), progress chart and [eight screenshots](phase4/replay/v187-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V188 Alternate open before setup resumes

- The retained alternate driver posted an open before resume. Explicitly resuming setup posted a second open.
- Added [offline tests](phase4/README.md#v188-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v188-camera-checklist), progress chart and [eight screenshots](phase4/replay/v188-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V189 Alternate driver construction

- The constructor copied a 92-byte template and replaced two service fields. The published driver slot did not change during construction.
- Added [offline tests](phase4/README.md#v189-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v189-camera-checklist), progress chart and [eight screenshots](phase4/replay/v189-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V190 Alternate client callback installation

- The alternate open installed the current client in event rows 1 and 2 and retained row 0.
- Added [offline tests](phase4/README.md#v190-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v190-camera-checklist), progress chart and [eight screenshots](phase4/replay/v190-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V191 Alternate callback delivery

- Both registrations forwarded message 5 with the supplied token. The inactive owner made no further posts.
- Added [offline tests](phase4/README.md#v191-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v191-camera-checklist), progress chart and [eight screenshots](phase4/replay/v191-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V192 Alternate registrations at client release

- The alternate close helper restored the completion slot and row 1. Row 2 retained its values at release and return.
- Added [offline tests](phase4/README.md#v192-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v192-camera-checklist), progress chart and [eight screenshots](phase4/replay/v192-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V193 Second alternate client open

- The second alternate open replaced both registered contexts while using the same driver and completion routine.
- Added [offline tests](phase4/README.md#v193-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v193-camera-checklist), progress chart and [eight screenshots](phase4/replay/v193-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V194 Alternate client enable during suspension

- The client consumed the alternate open and enabled its driver. Setup stayed suspended through both wake requests and four scheduler checks.
- Added [offline tests](phase4/README.md#v194-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v194-camera-checklist), progress chart and [eight screenshots](phase4/replay/v194-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V195 Manager timer at the first timeout

- Command 24 reached its expiry diagnostic with no open posted or timer registered. The timer appeared after a supplied return.
- Added [offline tests](phase4/README.md#v195-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v195-camera-checklist), progress chart and [eight screenshots](phase4/replay/v195-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V196 Manager timer at the second timeout

- Status 1 led to a second wait on the same handle. Neither expiry had a new manager timer available.
- Added [offline tests](phase4/README.md#v196-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v196-camera-checklist), progress chart and [eight screenshots](phase4/replay/v196-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V197 Timer message delivery under queue pressure

- When the first send failed, the timer path released the first envelope and submitted a replacement around the same message 8 payload.
- Added [offline tests](phase4/README.md#v197-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v197-camera-checklist), progress chart and [eight screenshots](phase4/replay/v197-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V198 Manager state during the timer retry

- Message 8 checked the manager state after the requested 100 ms sleep. Only final state 2 led to a repost.
- Added [offline tests](phase4/README.md#v198-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v198-camera-checklist), progress chart and [eight screenshots](phase4/replay/v198-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V199 USB selection and timer registration after resume

- The alternate client ran while setup stayed suspended. Only the explicit resume reached the next open, USB selection and timer registration.
- Added [offline tests](phase4/README.md#v199-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v199-camera-checklist), progress chart and [eight screenshots](phase4/replay/v199-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V200 Cold manager priority

- The manager and client both requested priority 25. Two close packets preceded the manager request.
- Added [offline tests](phase4/README.md#v200-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v200-camera-checklist), progress chart and [eight screenshots](phase4/replay/v200-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V201 Manager queue and task creation

- The manager requested a 1200 entry queue and a second store before creating the worker at priority 25.
- Added [offline tests](phase4/README.md#v201-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v201-camera-checklist), progress chart and [eight screenshots](phase4/replay/v201-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V202 Manager storage before task creation

- Secondary storage had 1200 entries and two empty cursors when task creation was requested. Manager publication came later.
- Added [offline tests](phase4/README.md#v202-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v202-camera-checklist), progress chart and [eight screenshots](phase4/replay/v202-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V203 Worker creation cleanup

- Five supplied construction failures released the acquired worker resources in reverse order. The manager still recorded result 5.
- Added [offline tests](phase4/README.md#v203-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v203-camera-checklist), progress chart and [eight screenshots](phase4/replay/v203-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V204 Task priority forwarding

- Both task wrappers passed the requested priority to the kernel without changing it.
- Added [offline tests](phase4/README.md#v204-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v204-camera-checklist), progress chart and [eight screenshots](phase4/replay/v204-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V205 Ready list tie breaking

- At equal priority the scheduler picked the first task inserted. Reversing insertion reversed the result.
- Added [offline tests](phase4/README.md#v205-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v205-camera-checklist), progress chart and [eight screenshots](phase4/replay/v205-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V206 Client queue blocking

- A blocking receive removed the client from the equal priority list and selected the manager.
- Added [offline tests](phase4/README.md#v206-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v206-camera-checklist), progress chart and [eight screenshots](phase4/replay/v206-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V207 Client delivery and scheduling

- Direct delivery woke the client at the end of the ready list. Four further scheduler checks retained the manager.
- Added [offline tests](phase4/README.md#v207-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v207-camera-checklist), progress chart and [eight screenshots](phase4/replay/v207-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V208 Manager callback with a blocked client

- The registered callback delivered its open at selector zero. The manager stayed current through USB publication and timer registration.
- Added [offline tests](phase4/README.md#v208-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v208-camera-checklist), progress chart and [eight screenshots](phase4/replay/v208-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V209 First receive after manager blocking

- The manager blocked on a second empty queue. The selected client returned from its receive with the open and selector 2.
- Added [offline tests](phase4/README.md#v209-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v209-camera-checklist), progress chart and [eight screenshots](phase4/replay/v209-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V210 Cold closes before the waiting open

- The client drained two close packets without constructing an object. Its next receive selected the manager.
- Added [offline tests](phase4/README.md#v210-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v210-camera-checklist), progress chart and [eight screenshots](phase4/replay/v210-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V211 Command 22 after equal priority delivery

- The manager retained its turn after the open. The client posted command 22 after timer registration when the manager blocked.
- Added [offline tests](phase4/README.md#v211-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v211-camera-checklist), progress chart and [eight screenshots](phase4/replay/v211-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V212 Higher priority client comparison

- Changing the blocked client to priority 24 selected it inside the open post. The early open reached report 0x52C.
- Added [offline tests](phase4/README.md#v212-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v212-camera-checklist), progress chart and [eight screenshots](phase4/replay/v212-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V213 Equal priority rotation before release

- An explicit rotation put the newly ready client first at priority 25. Its open reached line 0x52C.
- Added [offline tests](phase4/README.md#v213-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v213-camera-checklist), progress chart and [eight screenshots](phase4/replay/v213-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V214 Rotation after the selector store

- Rotating the priority 25 row one store later gave the client a USB handle and command 22 before the timer.
- Added [offline tests](phase4/README.md#v214-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v214-camera-checklist), progress chart and [eight screenshots](phase4/replay/v214-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V215 Sixth packet on the alternate client stack

- The sixth packet requested another command 22. A prior completion was available before the new wait.
- Added [offline tests](phase4/README.md#v215-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v215-camera-checklist), progress chart and [eight screenshots](phase4/replay/v215-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V216 Callback owners during the sixth open

- The USB record acquired two new event contexts while both alternate contexts still referred to the previous client.
- Added [offline tests](phase4/README.md#v216-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v216-camera-checklist), progress chart and [eight screenshots](phase4/replay/v216-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V217 Alternate shutdown before USB enable

- The alternate level cleared before the driver sent its notification. USB enable was still inactive.
- Added [offline tests](phase4/README.md#v217-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v217-camera-checklist), progress chart and [eight screenshots](phase4/replay/v217-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V218 Close notification during USB handoff

- The falling alternate level posted a close to the shared client before the lock release and USB enable.
- Added [offline tests](phase4/README.md#v218-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v218-camera-checklist), progress chart and [eight screenshots](phase4/replay/v218-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V219 Shared owner gate on alternate notification

- The active owner posted a close for all three alternate service results. Clearing the owner flag suppressed each post.
- Added [offline tests](phase4/README.md#v219-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v219-camera-checklist), progress chart and [eight screenshots](phase4/replay/v219-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V220 Pending close across USB enable

- The alternate close packet survived the successful USB enable wait with the new client still installed.
- Added [offline tests](phase4/README.md#v220-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v220-camera-checklist), progress chart and [eight screenshots](phase4/replay/v220-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V221 Close from the inactive alternate level

- The client decoded its pending close and entered alternate stop with both enable flags still set.
- Added [offline tests](phase4/README.md#v221-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v221-camera-checklist), progress chart and [eight screenshots](phase4/replay/v221-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V222 Stop order across two active drivers

- The close requested alternate event 4 and then USB command 23. Both enable flags were clear at the USB wait.
- Added [offline tests](phase4/README.md#v222-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v222-camera-checklist), progress chart and [eight screenshots](phase4/replay/v222-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V223 Client ownership at stop expiry

- At the stop expiry report both drivers were inactive and the USB client was still published.
- Added [offline tests](phase4/README.md#v223-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v223-camera-checklist), progress chart and [eight screenshots](phase4/replay/v223-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V224 Client release after two stops

- A successful stop wait released the new client. The alternate event contexts and USB row 2 retained their values at return.
- Added [offline tests](phase4/README.md#v224-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v224-camera-checklist), progress chart and [eight screenshots](phase4/replay/v224-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V225 Reopen after the stop report control

- A supplied report return allowed cleanup. A subsequent open installed a third object in both USB rows without changing the alternate rows.
- Added [offline tests](phase4/README.md#v225-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v225-camera-checklist), progress chart and [eight screenshots](phase4/replay/v225-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V226 Reuse during the USB handoff

- With reuse set, the client requested a 200 ms delay and kept the alternate object through entry to shutdown.
- Added [offline tests](phase4/README.md#v226-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v226-camera-checklist), progress chart and [eight screenshots](phase4/replay/v226-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V227 Generated close on the resumed client

- The sixth open generated a seventh packet, a close. Its enable wait took the prior stop signal while command 22 was still queued.
- Added [offline tests](phase4/README.md#v227-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v227-camera-checklist), progress chart and [eight screenshots](phase4/replay/v227-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V228 Seventh packet stop and completion

- The new command 22 worker supplied a signal. The seventh packet consumed it in the stop wait with command 23 still queued.
- Added [offline tests](phase4/README.md#v228-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v228-camera-checklist), progress chart and [eight screenshots](phase4/replay/v228-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V229 End of the seven packet sequence

- After all seven packets the client and driver queues had no outstanding messages. One signal remained available.
- Added [offline tests](phase4/README.md#v229-validation) with 68 starts per pass. Updated the [checklist](phase4/README.md#v229-camera-checklist), progress chart and [eight screenshots](phase4/replay/v229-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V230 Requests to rotate the ready list

- The current row and explicit row 25 both rotated. A request for the empty row 24 succeeded without moving either task.
- Added [offline tests](phase4/README.md#v230-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v230-camera-checklist), progress chart and [eight screenshots](phase4/replay/v230-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V231 Nested dispatch holds

- The inner release left the manager running. The outer release selected the client.
- Added [offline tests](phase4/README.md#v231-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v231-camera-checklist), progress chart and [eight screenshots](phase4/replay/v231-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V232 Interrupt return with two tasks ready

- Interrupt return kept the manager current unless the replay requested rotation first.
- Added [offline tests](phase4/README.md#v232-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v232-camera-checklist), progress chart and [eight screenshots](phase4/replay/v232-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V233 Clock service with an empty timer list

- The manager stayed first at all five supplied clock values with an empty timer list.
- Added [offline tests](phase4/README.md#v233-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v233-camera-checklist), progress chart and [eight screenshots](phase4/replay/v233-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V234 Zero delay and one millisecond sleep

- A zero delay left the manager running. One millisecond put the manager on the timer list and selected the client.
- Added [offline tests](phase4/README.md#v234-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v234-camera-checklist), progress chart and [eight screenshots](phase4/replay/v234-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V235 Manager wake at the sleep deadline

- At 20 ms the manager rejoined the ready list behind the running client.
- Added [offline tests](phase4/README.md#v235-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v235-camera-checklist), progress chart and [eight screenshots](phase4/replay/v235-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V236 Return after the client blocks

- A manager whose 200 ms delay expired resumed when the client blocked on an empty queue.
- Added [offline tests](phase4/README.md#v236-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v236-camera-checklist), progress chart and [eight screenshots](phase4/replay/v236-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V237 Driver lock release without a waiter

- With an empty lock wait list the manager published selector 2 and the client then reached command 22.
- Added [offline tests](phase4/README.md#v237-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v237-camera-checklist), progress chart and [eight screenshots](phase4/replay/v237-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V238 Order after waking a lock waiter

- An equal priority waiter joined behind the client. A lower priority waiter occupied a separate row.
- Added [offline tests](phase4/README.md#v238-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v238-camera-checklist), progress chart and [eight screenshots](phase4/replay/v238-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V239 Higher priority lock waiter

- The priority 24 waiter interrupted the manager before selector publication. The client stayed behind the manager.
- Added [offline tests](phase4/README.md#v239-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v239-camera-checklist), progress chart and [eight screenshots](phase4/replay/v239-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V240 Return from lock preemption

- When the higher priority waiter blocked, the manager resumed and published selector 2 ahead of the client.
- Added [offline tests](phase4/README.md#v240-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v240-camera-checklist), progress chart and [eight screenshots](phase4/replay/v240-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V241 Two takes in the cold open

- A preexisting completion let the manager consume one signal and finish the open without blocking.
- Added [offline tests](phase4/README.md#v241-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v241-camera-checklist), progress chart and [eight screenshots](phase4/replay/v241-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V242 Command 24 without an available signal

- An empty completion put the manager on a 15 second timer and left the worker running.
- Added [offline tests](phase4/README.md#v242-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v242-camera-checklist), progress chart and [eight screenshots](phase4/replay/v242-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V243 Command 24 on the driver queue

- The manager queued command 24 and blocked. The selected worker received that exact message from the ten entry ring.
- Added [offline tests](phase4/README.md#v243-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v243-camera-checklist), progress chart and [eight screenshots](phase4/replay/v243-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V244 Completion before driver lock release

- The first signal made the manager ready behind the worker. The timer was still linked and the lock count was still zero.
- Added [offline tests](phase4/README.md#v244-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v244-camera-checklist), progress chart and [eight screenshots](phase4/replay/v244-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V245 Timer cleanup at the wait return

- The timer stayed linked after the worker released the lock and blocked again. The returning manager removed it.
- Added [offline tests](phase4/README.md#v245-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v245-camera-checklist), progress chart and [eight screenshots](phase4/replay/v245-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V246 Second lock release in the manager

- The manager released the already available binary lock. The call returned zero and the count stayed at one.
- Added [offline tests](phase4/README.md#v246-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v246-camera-checklist), progress chart and [eight screenshots](phase4/replay/v246-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V247 Completion before the timer callback

- A signal before the deadline callback preserved success even though the manager ran after the callback.
- Added [offline tests](phase4/README.md#v247-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v247-camera-checklist), progress chart and [eight screenshots](phase4/replay/v247-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V248 Timer callback before completion

- Expiry first returned 9 and reached diagnostic 0x20c with one late completion available.
- Added [offline tests](phase4/README.md#v248-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v248-camera-checklist), progress chart and [eight screenshots](phase4/replay/v248-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V249 Suspension after the late completion

- The registered diagnostic suspended the manager. The worker and client remained on separate queues and the completion count stayed at one.
- Added [offline tests](phase4/README.md#v249-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v249-camera-checklist), progress chart and [eight screenshots](phase4/replay/v249-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V250 Which completion enabled the client

- After an explicit manager resume, the client used the late command 24 signal to finish its command 22 wait before the driver decoded 22.
- Added [offline tests](phase4/README.md#v250-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v250-camera-checklist), progress chart and [eight screenshots](phase4/replay/v250-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V251 Command 22 after early enable

- The worker selected command 22 after releasing the message storage. The client was already enabled and waiting for its next message.
- Added [offline tests](phase4/README.md#v251-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v251-camera-checklist), progress chart and [eight screenshots](phase4/replay/v251-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V252 Driver setup before the register scan

- Command 22 cleared bit 0x800 and preserved the other supplied mask bits. The completion count stayed zero.
- Added [offline tests](phase4/README.md#v252-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v252-camera-checklist), progress chart and [eight screenshots](phase4/replay/v252-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V253 Which scan sample queues command 21

- Only the last register 24 sample determined whether command 21 appeared in the driver queue.
- Added [offline tests](phase4/README.md#v253-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v253-camera-checklist), progress chart and [eight screenshots](phase4/replay/v253-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V254 Registration before command 22 completion

- Registration results 0 and 5 both reached the completion call with the same queue contents.
- Added [offline tests](phase4/README.md#v254-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v254-camera-checklist), progress chart and [eight screenshots](phase4/replay/v254-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V255 Command 22 completion ownership

- The worker gave the completion semaphore with no waiter. One token remained even with a reply already queued.
- Added [offline tests](phase4/README.md#v255-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v255-camera-checklist), progress chart and [eight screenshots](phase4/replay/v255-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V256 Three empty receives

- After a quiet scan the driver blocked again. The client, manager and driver each waited on a different queue and one completion remained available.
- Added [offline tests](phase4/README.md#v256-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v256-camera-checklist), progress chart and [eight screenshots](phase4/replay/v256-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V257 Reply cleared before dispatch

- Command 21 left the completion count unchanged when the reply bit had cleared by the next read.
- Added [offline tests](phase4/README.md#v257-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v257-camera-checklist), progress chart and [eight screenshots](phase4/replay/v257-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V258 Inactive input during reply handling

- A reply still present at dispatch entered the handler. With the input inactive the handler reported the condition and returned without consuming the signal.
- Added [offline tests](phase4/README.md#v258-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v258-camera-checklist), progress chart and [eight screenshots](phase4/replay/v258-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V259 Reply acknowledgement and driver completion

- A matching poll led to four field reads and a reply acknowledgement. The completion stayed available.
- Added [offline tests](phase4/README.md#v259-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v259-camera-checklist), progress chart and [eight screenshots](phase4/replay/v259-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V260 Delayed reply through the worker poll

- Zero, one and four unmatched polls all reached acknowledgement when the reply bit arrived.
- Added [offline tests](phase4/README.md#v260-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v260-camera-checklist), progress chart and [eight screenshots](phase4/replay/v260-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V261 Status storage for reply kind 12

- Kind 12 combined the last two fields into a status word and left the completion available.
- Added [offline tests](phase4/README.md#v261-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v261-camera-checklist), progress chart and [eight screenshots](phase4/replay/v261-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V262 Client fields cleared by reply kind 13

- The second registered callback cleared client offsets 44 and 60. The enable field and completion remained set.
- Added [offline tests](phase4/README.md#v262-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v262-camera-checklist), progress chart and [eight screenshots](phase4/replay/v262-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V263 Packet selection for reply kind 1

- The first registered callback selected packet 10 with selector 2 and advanced the client counter from zero to one.
- Added [offline tests](phase4/README.md#v263-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v263-camera-checklist), progress chart and [eight screenshots](phase4/replay/v263-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V264 Packet 10 delivery from the worker

- Packet 10 reached the waiting client directly. The worker remained at the head of priority 25.
- Added [offline tests](phase4/README.md#v264-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v264-camera-checklist), progress chart and [eight screenshots](phase4/replay/v264-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V265 Client dispatch of packet 10

- The next empty driver receive selected the client. Its original receive frame returned packet 10.
- Added [offline tests](phase4/README.md#v265-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v265-camera-checklist), progress chart and [eight screenshots](phase4/replay/v265-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V266 Command selected by packet 10

- Packet 10 entered the command 27 sender while the driver waited and one prior signal was available.
- Added [offline tests](phase4/README.md#v266-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v266-camera-checklist), progress chart and [eight screenshots](phase4/replay/v266-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V267 Command 27 consumes the prior completion

- Command 27 used the signal left by command 22. Clearing that signal made the client block for the worker.
- Added [offline tests](phase4/README.md#v267-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v267-camera-checklist), progress chart and [eight screenshots](phase4/replay/v267-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V268 Client close before driver dispatch

- The successful wait changed USB progress from 2 to 1 and queued a close on the same client.
- Added [offline tests](phase4/README.md#v268-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v268-camera-checklist), progress chart and [eight screenshots](phase4/replay/v268-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V269 Stop queued behind command 27

- The client processed its close and queued command 23 before command 27 ran.
- Added [offline tests](phase4/README.md#v269-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v269-camera-checklist), progress chart and [eight screenshots](phase4/replay/v269-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V270 Worker selected by the stop wait

- The stop wait armed a 10 second timer. The selected worker decoded 27 with command 23 still queued.
- Added [offline tests](phase4/README.md#v270-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v270-camera-checklist), progress chart and [eight screenshots](phase4/replay/v270-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V271 Command 27 wakes the stop waiter

- The completion from command 27 made the client waiting for command 23 ready. The stop message remained queued.
- Added [offline tests](phase4/README.md#v271-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v271-camera-checklist), progress chart and [eight screenshots](phase4/replay/v271-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V272 Inactive and delayed command 27 inputs

- An inactive input and a delayed ready bit both led to a wake before the worker took command 23.
- Added [offline tests](phase4/README.md#v272-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v272-camera-checklist), progress chart and [eight screenshots](phase4/replay/v272-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V273 Stop dispatch after the client wake

- The worker received the queued stop before the newly ready client ran.
- Added [offline tests](phase4/README.md#v273-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v273-camera-checklist), progress chart and [eight screenshots](phase4/replay/v273-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V274 The stop signal arrives second

- Command 23 left a second signal available with the client already ready.
- Added [offline tests](phase4/README.md#v274-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v274-camera-checklist), progress chart and [eight screenshots](phase4/replay/v274-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V275 Stop return with one spare signal

- The original stop wait returned zero after the worker blocked again. Its timer cleared and one completion remained.
- Added [offline tests](phase4/README.md#v275-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v275-camera-checklist), progress chart and [eight screenshots](phase4/replay/v275-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V276 USB retirement before alternate selection

- The USB object was retired and the callback entries returned to their defaults before the next selector call.
- Added [offline tests](phase4/README.md#v276-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v276-camera-checklist), progress chart and [eight screenshots](phase4/replay/v276-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V277 The alternate selector takes effect

- The client published selector 1 before notifying the already initialized alternate driver.
- Added [offline tests](phase4/README.md#v277-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v277-camera-checklist), progress chart and [eight screenshots](phase4/replay/v277-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V278 Alternate open before progress publication

- The alternate callback queued an open before the alternate progress field reached 2.
- Added [offline tests](phase4/README.md#v278-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v278-camera-checklist), progress chart and [eight screenshots](phase4/replay/v278-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V279 Next open on the original client stack

- The client received the alternate open after the earlier USB object had been released.
- Added [offline tests](phase4/README.md#v279-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v279-camera-checklist), progress chart and [eight screenshots](phase4/replay/v279-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V280 Alternate enable and the USB completion

- Alternate enable restored its own lock and left the separate USB completion available.
- Added [offline tests](phase4/README.md#v280-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v280-camera-checklist), progress chart and [eight screenshots](phase4/replay/v280-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V281 On time setup without a resume

- An on-time setup completion delivered the open with no surplus signal or diagnostic.
- Added [offline tests](phase4/README.md#v281-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v281-camera-checklist), progress chart and [eight screenshots](phase4/replay/v281-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V282 Enable without an earlier token

- The client blocked on command 22 with the enable field clear and the worker selected.
- Added [offline tests](phase4/README.md#v282-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v282-camera-checklist), progress chart and [eight screenshots](phase4/replay/v282-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V283 Scan while the client waits

- Both scan outcomes reached the completion with the client still waiting for command 22.
- Added [offline tests](phase4/README.md#v283-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v283-camera-checklist), progress chart and [eight screenshots](phase4/replay/v283-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V284 Direct completion of command 22

- The command 22 signal made the waiting client ready. No surplus token appeared.
- Added [offline tests](phase4/README.md#v284-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v284-camera-checklist), progress chart and [eight screenshots](phase4/replay/v284-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V285 Enable publication on the quiet path

- The worker blocked on its next receive before the client set its enable field. The timer and completion were then empty.
- Added [offline tests](phase4/README.md#v285-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v285-camera-checklist), progress chart and [eight screenshots](phase4/replay/v285-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V286 Kind 1 before enable publication

- The pending reply reached the first callback while enable was clear. The client received no packet 10.
- Added [offline tests](phase4/README.md#v286-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v286-camera-checklist), progress chart and [eight screenshots](phase4/replay/v286-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V287 Late notification to the waiting driver

- An interrupt after enable delivered command 21 to the blocked driver. The client stayed on its queue.
- Added [offline tests](phase4/README.md#v287-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v287-camera-checklist), progress chart and [eight screenshots](phase4/replay/v287-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V288 Kind 1 after enable publication

- After enable the same kind 1 reply generated packet 10 with no earlier timeout or manual resume.
- Added [offline tests](phase4/README.md#v288-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v288-camera-checklist), progress chart and [eight screenshots](phase4/replay/v288-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V289 Command 27 without signal reuse

- The later interrupt led to a blocking command 27 wait before any close was queued.
- Added [offline tests](phase4/README.md#v289-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v289-camera-checklist), progress chart and [eight screenshots](phase4/replay/v289-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V290 Matched completion before the close

- The client queued its close only after command 27 completed and the driver blocked again.
- Added [offline tests](phase4/README.md#v290-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v290-camera-checklist), progress chart and [eight screenshots](phase4/replay/v290-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V291 Direct stop on the interrupt path

- The driver received command 23 directly and woke its own waiting client. No token was left over.
- Added [offline tests](phase4/README.md#v291-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v291-camera-checklist), progress chart and [eight screenshots](phase4/replay/v291-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V292 Retirement with no surplus signal

- The on-time interrupt path reached the same USB retirement state with zero completions remaining.
- Added [offline tests](phase4/README.md#v292-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v292-camera-checklist), progress chart and [eight screenshots](phase4/replay/v292-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V293 Two live timers in USB setup

- The actual 20 millisecond worker sleep and 15 second manager wait occupied the same timer list.
- Added [offline tests](phase4/README.md#v293-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v293-camera-checklist), progress chart and [eight screenshots](phase4/replay/v293-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V294 First wake on the shared timer list

- At 19 ms both waits remained pending. At 20 ms interrupt return selected the worker and retained the manager deadline.
- Added [offline tests](phase4/README.md#v294-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v294-camera-checklist), progress chart and [eight screenshots](phase4/replay/v294-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V295 Cold open after the worker sleep

- The worker resumed after 20 ms and signalled the manager in time. The client received the open with a zero count.
- Added [offline tests](phase4/README.md#v295-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v295-camera-checklist), progress chart and [eight screenshots](phase4/replay/v295-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V296 Delayed worker wake before setup expiry

- Servicing the sleep at 10,000 or 14,999 ms still allowed setup to complete and a fresh enable deadline to be armed.
- Added [offline tests](phase4/README.md#v296-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v296-camera-checklist), progress chart and [eight screenshots](phase4/replay/v296-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V297 Both USB timers due together

- At 15,000 and 15,001 ms both timers expired. The worker ran first and the manager still returned 9.
- Added [offline tests](phase4/README.md#v297-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v297-camera-checklist), progress chart and [eight screenshots](phase4/replay/v297-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V298 Signal order with a fixed worker wake

- With the same 20 ms worker wake and final ready order, only the signal-first case published selector 2.
- Added [offline tests](phase4/README.md#v298-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v298-camera-checklist), progress chart and [eight screenshots](phase4/replay/v298-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V299 Enable completion at its own deadline

- A late command 22 signal left the client at diagnostic 0x166 with enable clear. Giving first allowed the client to finish.
- Added [offline tests](phase4/README.md#v299-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v299-camera-checklist), progress chart and [eight screenshots](phase4/replay/v299-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-30 · V300 USB completion ownership and the two timeout paths

- Expiry of command 22 suspended the client with one signal available. Four later timer checks left it suspended.
- Added [offline tests](phase4/README.md#v300-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v300-camera-checklist), progress chart and [eight screenshots](phase4/replay/v300-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V310 USB setup from the driver queue to the first client wait

- The worker requested two 20 ms sleeps. Status 1 sent command 27 before open, while status 2 allowed a fresh command 22 wait.
- Added [offline tests](phase4/README.md#v310-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v310-camera-checklist), progress chart and [eight screenshots](phase4/replay/v310-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V320 Nested controller deadlines during USB setup and enable

- All 34 controller calls fit at 294 ms each. At 295 ms each the client expired on the final status read while the driver was still waiting.
- Added [offline tests](phase4/README.md#v320-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v320-camera-checklist), progress chart and [eight screenshots](phase4/replay/v320-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V330 Three live deadlines during the USB enable scan

- Ten missing controller interrupts used the full client wait. Each one-second expiry still ran the private callback. Nine misses allowed enable with immediate replies elsewhere.
- Added [offline tests](phase4/README.md#v330-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v330-camera-checklist), progress chart and [eight screenshots](phase4/replay/v330-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V340 USB setup while a bulk transfer is pending

- With a block still pending the 15 second manager wait expired first. Receive armed a 60 second timer. Send armed no driver timer.
- Added [offline tests](phase4/README.md#v340-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v340-camera-checklist), progress chart and [eight screenshots](phase4/replay/v340-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V350 Late USB callbacks and recovery after a second diagnostic

- A late block callback released the driver but left the manager suspended. A missing receive callback eventually suspended both tasks.
- Added [offline tests](phase4/README.md#v350-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v350-camera-checklist), progress chart and [eight screenshots](phase4/replay/v350-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V360 Mode 3 bulk dispatch and completion ownership

- The bulk worker woke the driver on success and failure. Both paths returned the descriptor, and neither woke the setup manager directly.
- Added [offline tests](phase4/README.md#v360-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v360-camera-checklist), progress chart and [eight screenshots](phase4/replay/v360-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V370 Bulk interrupt delivery and setup after a failed block

- The worker reported a failed block to the driver, yet a later status 2 still opened the client. The receive reply bytes independently selected whether to send the payload.
- Added [offline tests](phase4/README.md#v370-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v370-camera-checklist), progress chart and [eight screenshots](phase4/replay/v370-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V380 Idle cancellation and queued bulk work

- Reacquiring activity cancelled the idle timer. The queued block still ran and reached its return pool, including when the idle callback had already fired.
- Added [offline tests](phase4/README.md#v380-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v380-camera-checklist), progress chart and [eight screenshots](phase4/replay/v380-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V390 Channel restart and readiness after a missed interrupt

- A controller read could time out and still return the retained ready value. With zero retained, 13 missed reads and a fresh ready reply still allowed setup to finish before 15 seconds.
- Added [offline tests](phase4/README.md#v390-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v390-camera-checklist), progress chart and [eight screenshots](phase4/replay/v390-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V400 Setup deadline during bulk restart and independent recovery

- The fourteenth missed readiness reply carried setup past 15 seconds in replay. The driver later signalled completion, but the manager stayed suspended through the 300 second check.
- Added [offline tests](phase4/README.md#v400-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v400-camera-checklist), progress chart and [eight screenshots](phase4/replay/v400-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V410 USB error reporting through the property queue

- An empty property queue delivered the USB diagnostic after manager suspension. A full queue rejected the post and entered a second diagnostic.
- Added [offline tests](phase4/README.md#v410-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v410-camera-checklist), progress chart and [eight screenshots](phase4/replay/v410-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V420 Registration order and the first saved error

- With the error owner installed, the property worker translated value 29 and dequeued an abort request. Late registration and a previously saved error both suppressed a new request.
- Added [offline tests](phase4/README.md#v420-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v420-camera-checklist), progress chart and [eight screenshots](phase4/replay/v420-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V430 Abort dispatch and serial sender gates

- The abort reached a serial slot only with the action owner installed and both sender conditions satisfied. The property worker went back to sleep in every case.
- Added [offline tests](phase4/README.md#v430-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v430-camera-checklist), progress chart and [eight screenshots](phase4/replay/v430-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V440 Serial abort pauses and local completion

- A low request could not restart a paused abort. An additional incoming clock let the original frame finish. Local completion left the USB manager suspended.
- Added [offline tests](phase4/README.md#v440-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v440-camera-checklist), progress chart and [eight screenshots](phase4/replay/v440-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V450 Startup recovery after the USB diagnostic and serial abort

- Completing the abort locally left the manager suspended. An explicit resume let the client reuse a late setup signal, while a full property queue led to another suspension.
- Added [offline tests](phase4/README.md#v450-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v450-camera-checklist), progress chart and [eight screenshots](phase4/replay/v450-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V460 Incoming abort candidates and property lookup

- The outgoing group 3 item 3 had no matching fixed receive row. Item 2 updated the action property. Neither input resumed the USB manager.
- Added [offline tests](phase4/README.md#v460-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v460-camera-checklist), progress chart and [eight screenshots](phase4/replay/v460-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V470 Receiving candidate replies through the serial handlers

- The last serial word handed message 10 directly to a waiting property worker. The constructed replies left the setup manager suspended, including after a tracked update completed.
- Added [offline tests](phase4/README.md#v470-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v470-camera-checklist), progress chart and [eight screenshots](phase4/replay/v470-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V480 Property handoff before manager suspension

- A waiting priority 20 worker queued the serial abort before the priority 25 manager finished posting the error. Equal or lower worker priority reversed that order.
- Added [offline tests](phase4/README.md#v480-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v480-camera-checklist), progress chart and [eight screenshots](phase4/replay/v480-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V490 Incoming power abort and the two stage sequence

- The separate group 2 item 12 input reached the power subscriber. A nondefault value created a priority 17 sequence and requested a 400 ms timer while USB remained suspended.
- Added [offline tests](phase4/README.md#v490-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v490-camera-checklist), progress chart and [eight screenshots](phase4/replay/v490-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V500 Power callback order and independent startup recovery

- The timer could finish the second power stage after the worker changed masks. Across 16 USB response cases the manager remained suspended at 300 simulated seconds.
- Added [offline tests](phase4/README.md#v500-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v500-camera-checklist), progress chart and [eight screenshots](phase4/replay/v500-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V510 Power property delivery after the USB abort

- The power worker handed `0x80020001` to the waiting property task. Its owner posted group 4 item 1 while the incoming abort stayed pending.
- Added [offline tests](phase4/README.md#v510-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v510-camera-checklist), progress chart and [eight screenshots](phase4/replay/v510-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V520 Inline second stage callback and timer ordering

- With GUI readiness clear, the callback posted stage 1 before the timer mask changed. All four timer orders produced one property request.
- Added [offline tests](phase4/README.md#v520-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v520-camera-checklist), progress chart and [eight screenshots](phase4/replay/v520-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V530 Queued power callback through the GUI and controller

- The queued callback and the timer could each complete stage 1. When the timer was spent on stage 0, a missing listener or an undrained GUI event left the worker waiting.
- Added [offline tests](phase4/README.md#v530-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v530-camera-checklist), progress chart and [eight screenshots](phase4/replay/v530-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V540 Power acknowledgment and serial frame order

- The power worker requested processor command `0x180F` before the property task ran. Tracked input produced a power change followed by a separate acknowledgment.
- Added [offline tests](phase4/README.md#v540-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v540-camera-checklist), progress chart and [eight screenshots](phase4/replay/v540-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V550 Power transfer and independent USB startup recovery

- Both serial frames retired and the processor transfer completed, yet USB setup remained suspended at 300 simulated seconds. The delayed USB signal was still present after explicit resumption.
- Added [offline tests](phase4/README.md#v550-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v550-camera-checklist), progress chart and [eight screenshots](phase4/replay/v550-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V560 Processor completion vectors and semaphore ownership

- Both interrupt configurations installed the same completion handler. Its link state selected either the transmit semaphore or the channel owner. Neither selection resumed USB setup.
- Added [offline tests](phase4/README.md#v560-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v560-camera-checklist), progress chart and [eight screenshots](phase4/replay/v560-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V570 Native processor wait and deadline

- The processor command took the channel and armed a 30 second completion wait. An interrupt before timeout returned the channel. Expiry reached the assertion with the channel still held.
- Added [offline tests](phase4/README.md#v570-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v570-camera-checklist), progress chart and [eight screenshots](phase4/replay/v570-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V580 Two task suspensions after the processor timeout

- The first USB diagnostic left its report flag set. The processor assertion skipped a second report and suspended the power worker. Clearing the flag changed the report count but left both tasks suspended.
- Added [offline tests](phase4/README.md#v580-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v580-camera-checklist), progress chart and [eight screenshots](phase4/replay/v580-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V590 Processor interrupt ordering at the timeout boundary

- At the same simulated deadline, an interrupt processed first completed the wait. Processing the timer first left a late credit and two suspended tasks.
- Added [offline tests](phase4/README.md#v590-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v590-camera-checklist), progress chart and [eight screenshots](phase4/replay/v590-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V600 USB release during a processor wait and the reboot request

- USB released its lock while the processor was still waiting. Neither a late interrupt nor an explicit reboot request resumed USB setup through 300 simulated seconds.
- Added [offline tests](phase4/README.md#v600-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v600-camera-checklist), progress chart and [eight screenshots](phase4/replay/v600-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V610 Reboot requests from two completion dialogs

- The two event 6 callbacks belong to flash and lens firmware completion dialogs. Confirmation requested a reboot. Termination and deletion cleared the handles without posting the property.
- Added [offline tests](phase4/README.md#v610-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v610-camera-checklist), progress chart and [eight screenshots](phase4/replay/v610-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V620 How the controller delivers item six

- The controller can pass event 6 directly or substitute the focused item ID. The startup power message reached confirmation only when the test supplied the substitution response.
- Added [offline tests](phase4/README.md#v620-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v620-camera-checklist), progress chart and [eight screenshots](phase4/replay/v620-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V630 Native response of the focused completion item

- The registered item method forwarded the startup power notification unchanged. Three other controller events selected item 6 with the default class settings.
- Added [offline tests](phase4/README.md#v630-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v630-camera-checklist), progress chart and [eight screenshots](phase4/replay/v630-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2026-12-31 · V640 UI lock replies and the two direct reboot property callers

- The version dialog accepted a matching lock reply and ignored both USB values for the shared key. The two direct callers required separate application entries.
- Added [offline tests](phase4/README.md#v640-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v640-camera-checklist), progress chart and [eight screenshots](phase4/replay/v640-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V650 Processor interrupt return and the startup clock

- The processor interrupt could wake the waiter directly. Once the clock selected timeout, a late interrupt left one pending signal. USB setup stayed suspended in both orders.
- Added [offline tests](phase4/README.md#v650-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v650-camera-checklist), progress chart and [eight screenshots](phase4/replay/v650-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V660 Receive signal order and the last input poll

- The receiver changed its output twice before application dispatch. It completed on a clear input at read 31 and reached an assertion if the input stayed high.
- Added [offline tests](phase4/README.md#v660-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v660-camera-checklist), progress chart and [eight screenshots](phase4/replay/v660-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V670 Exact command lookup and the extra registry check

- A second lookup for 0x1807 did not deliver 0x180F to its callback. Direct 0x1807 and 0x100B commands each set the callback flag when registered.
- Added [offline tests](phase4/README.md#v670-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v670-camera-checklist), progress chart and [eight screenshots](phase4/replay/v670-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V680 Paired command delivery and the power task

- The sender woke when a receiver write triggered the simulated interrupt. With the link disconnected it timed out even after a successful callback. Neither outcome reopened USB.
- Added [offline tests](phase4/README.md#v680-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v680-camera-checklist), progress chart and [eight screenshots](phase4/replay/v680-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V690 The stored clock sets the processor deadline

- The wait used the stored clock without reading the fine counter. With an aligned clock the 30-second deadline fired on its exact tick. The five-millisecond difference in V650 depended on a supplied timestamp.
- Added [offline tests](phase4/README.md#v690-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v690-camera-checklist), progress chart and [eight screenshots](phase4/replay/v690-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V700 Continuous timer interrupts after the power timeout

- Across eight runs to 300 simulated seconds, the periodic clock kept running. A late processor interrupt left one pending signal. Neither the power task nor USB setup resumed.
- Added [offline tests](phase4/README.md#v700-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v700-camera-checklist), progress chart and [eight screenshots](phase4/replay/v700-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V710 Resource timer duration and repeated work

- The worker requested 100 ms and the timer added 10 ms. Up to 16 repeats left one deferred event at the original deadline. A single request expired quietly.
- Added [offline tests](phase4/README.md#v710-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v710-camera-checklist), progress chart and [eight screenshots](phase4/replay/v710-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V720 Resource handoff and interrupt return

- A waiting priority 17 worker received the message directly. It ran on interrupt return only when the interrupted task had lower priority. A full inbox rejected the post.
- Added [offline tests](phase4/README.md#v720-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v720-camera-checklist), progress chart and [eight screenshots](phase4/replay/v720-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V730 Readiness at the deferred resource visit

- The deferred visit used the latest resource values. Becoming ready while the message was queued was sufficient. Becoming ready after that visit required another notification in the replay.
- Added [offline tests](phase4/README.md#v730-validation) with 104 starts per pass. Updated the [checklist](phase4/README.md#v730-camera-checklist), progress chart and [eight screenshots](phase4/replay/v730-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V740 Returning to the sleeping resource worker

- A deferred timer post restored the saved worker directly from interrupt return. The worker processed event 29 and blocked again. The new interval expired without another post.
- Added [offline tests](phase4/README.md#v740-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v740-camera-checklist), progress chart and [eight screenshots](phase4/replay/v740-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V750 Resource and power tasks on a shared clock

- A deferred resource visit could cross USB lock release in the replay. When both priority 17 tasks became ready on the timeout tick, the resource worker ran first. The power wait had already expired.
- Added [offline tests](phase4/README.md#v750-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v750-camera-checklist), progress chart and [eight screenshots](phase4/replay/v750-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V760 Peer packet timing across resource expiry

- V751–760 separate packet arrival from worker dispatch across the first 110 ms interval.
- Added [offline tests](phase4/README.md#v760-validation) with 94 starts per pass. Updated the [checklist](phase4/README.md#v760-camera-checklist), progress chart and [eight screenshots](phase4/replay/v760-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V770 Storage properties request resource work

- V761–770 identify a storage property as a second entry into the resource timer gate.
- Added [offline tests](phase4/README.md#v770-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v770-camera-checklist), progress chart and [eight screenshots](phase4/replay/v770-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V780 One peer packet and a storage correction

- V771–780 complete the resource step on a delivered storage property without a second peer notification.
- Added [offline tests](phase4/README.md#v780-validation) with 106 starts per pass. Updated the [checklist](phase4/README.md#v780-camera-checklist), progress chart and [eight screenshots](phase4/replay/v780-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V790 FileMgr results on the restored resource worker

- V781–790 show that FileMgr values 1 and 2 both release 0x200 while the error case publishes unknown capacity.
- Added [offline tests](phase4/README.md#v790-validation) with 72 starts per pass. Updated the [checklist](phase4/README.md#v790-camera-checklist), progress chart and [eight screenshots](phase4/replay/v790-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V800 Storage completion and independent USB recovery

- V791–800 observe 32 stage posts in 40 schedules and no automatic USB manager resume.
- Added [offline tests](phase4/README.md#v800-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v800-camera-checklist), progress chart and [eight screenshots](phase4/replay/v800-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V810 Startup stage queue consumption

- V801–810 follow the queued index into file setup after the resource and serial bits clear.
- Added [offline tests](phase4/README.md#v810-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v810-camera-checklist), progress chart and [eight screenshots](phase4/replay/v810-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V820 Blocked stage consumer and FileMgr delivery

- V811–820 restore the waiting startup task and follow six messages to two separate service inboxes.
- Added [offline tests](phase4/README.md#v820-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v820-camera-checklist), progress chart and [eight screenshots](phase4/replay/v820-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V830 USB30Drv command builder coverage

- V821–830 check 29 command loads feeding 27 direct transfers to the USB30Drv builder. None of these loads selects command 2.
- Added [offline tests](phase4/README.md#v830-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v830-camera-checklist), progress chart and [eight screenshots](phase4/replay/v830-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V840 Driver completion and lock ownership

- V831–840 distinguish the common completion from the lock release and trace a retained credit into the optional command 27 wait.
- Added [offline tests](phase4/README.md#v840-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v840-camera-checklist), progress chart and [eight screenshots](phase4/replay/v840-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V850 Stage registration and independent USB recovery

- V841–850 follow startup through USB registration. A late command 2 woke the driver worker in all 40 schedules. The manager stayed suspended until an explicit resume.
- Added [offline tests](phase4/README.md#v850-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v850-camera-checklist), progress chart and [eight screenshots](phase4/replay/v850-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V860 Property and FileMgr receive order

- V851–860 follow all six startup messages through the two native receive loops. When both workers were ready the scheduler chose the property worker first.
- Added [offline tests](phase4/README.md#v860-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v860-camera-checklist), progress chart and [eight screenshots](phase4/replay/v860-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V870 Registration delivery and FileMgr defaults

- V861–870 run four registrations on the property worker and follow 21 FileMgr posts and one inline default on each of 16 candidate pages.
- Added [offline tests](phase4/README.md#v870-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v870-camera-checklist), progress chart and [eight screenshots](phase4/replay/v870-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V880 FileMgr prepare and count delivery

- V871–880 trace the original count through FileMgr. Delivery before prepare cleared 0x80. Later delivery updated the count while 0x80 stayed pending.
- Added [offline tests](phase4/README.md#v880-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v880-camera-checklist), progress chart and [eight screenshots](phase4/replay/v880-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V890 File and peer callbacks through index four

- V881–890 join the actual startup callbacks. Twelve of 29 controlled schedules delivered index 4 to the sequencer. The later FileMgr callback required the earlier file wait to clear.
- Added [offline tests](phase4/README.md#v890-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v890-camera-checklist), progress chart and [eight screenshots](phase4/replay/v890-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V900 Property scheduling and USB recovery

- V891–900 follow four property worker wakes and both FileMgr completions. Startup reached index 4 in 28 of 48 USB schedules. The manager stayed suspended in all 48 until an explicit resume.
- Added [offline tests](phase4/README.md#v900-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v900-camera-checklist), progress chart and [eight screenshots](phase4/replay/v900-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V910 Peer response and startup timing

- V901–910 follow the outgoing 0x480A request to its callback. A supplied 0xFFF4 worked before and during the wait. With no signal the request stayed active and startup still owed 0x100000.
- Added [offline tests](phase4/README.md#v910-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v910-camera-checklist), progress chart and [eight screenshots](phase4/replay/v910-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V920 Property selection and FileMgr delivery

- V911–920 carry the selected page into FileMgr. The recorded scan chose slot 15. All six late orders retained 0x80 across three page choices and both key 2 inputs.
- Added [offline tests](phase4/README.md#v920-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v920-camera-checklist), progress chart and [eight screenshots](phase4/replay/v920-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V930 Drive worker and readiness results

- V921–930 follow a queued drive request into FileMgr. Both modeled results cleared 0x2000. The error flag distinguished failure, and a held request left the bit pending.
- Added [offline tests](phase4/README.md#v930-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v930-camera-checklist), progress chart and [eight screenshots](phase4/replay/v930-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V940 Index 4 property delivery

- V931–940 run index 4 through its return. Property 0x80030003 kept the subscription at 255. The other three supplied values cleared 0x200000 and queued removal.
- Added [offline tests](phase4/README.md#v940-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v940-camera-checklist), progress chart and [eight screenshots](phase4/replay/v940-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V950 Index 4 completion and USB recovery

- V941–950 trace all three index 4 bits. Startup received index 5 in 8 of 44 USB schedules and all four extra queued worker runs. The USB manager stayed suspended in all 48 observations.
- Added [offline tests](phase4/README.md#v950-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v950-camera-checklist), progress chart and [eight screenshots](phase4/replay/v950-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V960 Index 5 and terminal property delivery

- V951–960 run index 5 through the sequencer return. The same worker registered the 0x80010000 owner and delivered the value one. Both modeled diagnostic returns still reached cleanup.
- Added [offline tests](phase4/README.md#v960-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v960-camera-checklist), progress chart and [eight screenshots](phase4/replay/v960-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V970 Client state and callback registration

- V961–970 execute both services before the 0x1000 reply. The client writes state zero and installs four callbacks. None has to fire for the reply to reach the sequencer.
- Added [offline tests](phase4/README.md#v970-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v970-camera-checklist), progress chart and [eight screenshots](phase4/replay/v970-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V980 Repeated notices after client registration

- V971–980 follow two 0x1111 notices through the queue created during index 4. The initial state suppressed command 10. A supplied state change allowed one forwarding action. Neither path repeated 0x1000.
- Added [offline tests](phase4/README.md#v980-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v980-camera-checklist), progress chart and [eight screenshots](phase4/replay/v980-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V990 Peer wait across the resource timer

- V981–990 put the blocked sender and resource worker on one clock. Both orders at 110 ms completed the peer bit. With the signal omitted the original request remained active through 330 ms.
- Added [offline tests](phase4/README.md#v990-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v990-camera-checklist), progress chart and [eight screenshots](phase4/replay/v990-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1000 Sequencer return and independent USB recovery

- V991–1000 follow all six entries through the sequencer return. Startup returned in 16 of 24 schedules. USB stayed suspended in those 24 and in 12 more runs with ten additional simulated seconds.
- Added [offline tests](phase4/README.md#v1000-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1000-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1000-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1010 Task exit and replacement selection

- V1001–1010 follow the OS return path. An eligible task leaves its ready row and hands off to the next task. A positive deferral count keeps the caller on the row.
- Added [offline tests](phase4/README.md#v1010-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1010-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1010-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1020 Sequencer through OS task retirement

- V1011–1020 carry the original return frame through six startup entries. The OS retired the task in 16 of 24 schedules and selected idle each time. USB stayed suspended.
- Added [offline tests](phase4/README.md#v1020-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1020-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1020-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1030 USB30Drv queue and dispatch ownership

- V1021–1030 trace 29 caller paths through the same packet to dispatch. Only the supplied value 2 reached the command 2 entry. Command 24 takes a separate route.
- Added [offline tests](phase4/README.md#v1030-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1030-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1030-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1040 Peer reception across the resource deadline

- V1031–1040 deliver 0xFFF4 through the receive vector on the resource clock. A clear sense input on read 31 still worked. With all 31 reads busy, the sender stayed blocked until a separate delivery.
- Added [offline tests](phase4/README.md#v1040-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1040-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1040-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1050 Idle restore and USB recovery after task exit

- V1041–1050 follow the OS restore to idle in 16 of 24 schedules. The other eight wait on the peer or property. A supplied command 2 woke the driver worker in all 24. Only an explicit resume selected the USB manager.
- Added [offline tests](phase4/README.md#v1050-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1050-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1050-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1060 USB30Drv alternate entries and queue teardown

- V1051–1060 resolve the two apparent extra entries near command loads and follow the queue through teardown. Neither is a command 2 sender. Commands 2 and 24 reach the same setup function.
- Added [offline tests](phase4/README.md#v1060-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1060-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1060-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1070 Local receiver ownership of the final reply

- V1061–1070 trace the local receiver from event 4 through 7 and 9. One completion path emits 0xFFF4 once. The other calls a record callback. No resend appeared in the tested timeout paths.
- Added [offline tests](phase4/README.md#v1070-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1070-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1070-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1080 Return from the receive interrupt to the original waiter

- V1071–1080 run a missed handshake and a supplied second 0xFFF4 through interrupt return. The original waiter completed once. Later copies left a single credit without repeating its callback.
- Added [offline tests](phase4/README.md#v1080-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1080-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1080-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1090 Which queue receives message two

- V1081–1090 follow an explicit manager resume through the saved client frame. Message 2 reached the client while the USB30Drv worker stayed on a separate queue.
- Added [offline tests](phase4/README.md#v1090-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1090-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1090-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1100 USB completion after an explicit manager resume

- V1091–1100 found no independent USB manager wake in 48 schedules. After an explicit resume, client message 2 led to driver command 22. Retaining the setup credit let the client mark itself enabled before the driver ran.
- Added [offline tests](phase4/README.md#v1100-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1100-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1100-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1110 USB interrupt registration and the waiting driver

- V1101–1110 follow interrupt 170 through the board enable write and the original USB30Drv receive. The interrupt posts command 21. Three reply paths leave the setup credit unchanged.
- Added [offline tests](phase4/README.md#v1110-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1110-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1110-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1120 Which command wakes the stop waiter

- V1111–1120 follow a supplied kind 1 reply from interrupt 170 through client retirement. With one credit left by command 22, command 27 wakes the stop waiter and command 23 leaves one new credit.
- Added [offline tests](phase4/README.md#v1120-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1120-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1120-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1130 Polling and repeat events on the outgoing peer request

- V1121–1130 follow the 0x480A record through the local 0xFFF2 writer. Up to 144 readiness reads produced a single packet. Two additional active send events did not transmit it again.
- Added [offline tests](phase4/README.md#v1130-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1130-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1130-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1140 Successive peer records and final word ownership

- V1131–1140 track three peer records with identical request fields. The successor can change with the queue flag. Every completion used a separate record and no original job was resubmitted.
- Added [offline tests](phase4/README.md#v1140-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1140-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1140-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1150 USB recovery before client registration

- V1141–1150 found no independent USB manager wake in 48 schedules and four late-word controls. The same kind 1 reply that starts client work after enable reached a return-only callback while the manager was suspended.
- Added [offline tests](phase4/README.md#v1150-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1150-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1150-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1160 Where the default USB reply handlers come from

- V1151–1160 trace the default reply handlers to the initialized data copy. Driver creation preserves both pairs. The client owner starts in the separate cleared region.
- Added [offline tests](phase4/README.md#v1160-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1160-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1160-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1170 Which USB notifications reach the initial client queue

- V1161–1170 follow the startup caller through both state registrations and real queue posts. The client can still receive two closes when driver setup exits early.
- Added [offline tests](phase4/README.md#v1170-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1170-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1170-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1180 When the first open can install reply handlers

- V1171–1180 follow the two posted messages to client sleep or the first open. A valid handle alone does not establish which handlers were installed.
- Added [offline tests](phase4/README.md#v1180-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1180-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1180-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1190 Early client scheduling across both state registrations

- V1181–1190 run the client before its task identifier is stored, just after the store, between callbacks and after both callbacks. All four schedules reach both reply setters with selector 2.
- Added [offline tests](phase4/README.md#v1190-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1190-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1190-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1200 USB reply handling before and after client enable

- V1191–1200 found no independent manager wake in 48 pre-enable schedules. After enable, kind 13 clears two client fields. In 24 paired runs it left an earlier message 10 intact.
- Added [offline tests](phase4/README.md#v1200-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1200-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1200-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1210 First active provider and first open after command 24

- V1201–1210 separate the worker’s first active store from the manager’s first open. The disabled input leaves the initial status 2 untouched and still leads to an open.
- Added [offline tests](phase4/README.md#v1210-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1210-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1210-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1220 Alternate activation after command 27

- V1211–1220 trace status 1 through a second manager wait and the alternate open. Selector 1 is visible before the callback, and both USB30Drv reply slots stay at their defaults.
- Added [offline tests](phase4/README.md#v1220-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1220-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1220-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1230 What the scan and the interrupt actually enqueue

- V1221–1230 follow command 22 through the live scan, board installer and worker queue. Both producers issue command 21 without a reply kind.
- Added [offline tests](phase4/README.md#v1230-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1230-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1230-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1240 Which reply reaches the client first

- V1231–1240 trace two queued notices through acknowledgement and client dispatch. Current register reads determine callback order. Both mixed orders deliver message 10, but leave different counter values.
- Added [offline tests](phase4/README.md#v1240-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1240-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1240-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1250 Active USB provider while the manager is suspended

- V1241–1250 found a fresh status 2 and an active provider with no client open. Neither order of the two controlled USB replies resumed the manager in 48 schedules.
- Added [offline tests](phase4/README.md#v1250-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1250-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1250-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1260 Who registers the USB state callbacks

- V1251–1260 trace one direct caller of the combined setter. Both the startup wrapper and a function table entry reach the same client owner check. Neither repeats registration while the owner is active.
- Added [offline tests](phase4/README.md#v1260-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1260-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1260-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1270 When USB client initialization can run again

- V1261–1270 follow the owner clear to responder teardown. A subsequent initialization reads the current provider state again. The trace establishes a conditional path, with no automatic teardown observed.
- Added [offline tests](phase4/README.md#v1270-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1270-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1270-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1280 Which registers are sampled after acknowledgement

- V1271–1280 follow the acknowledgement through the FPGA worker. Register 29 is next. Another queued notice rechecks register 24 before it can fetch a new kind from register 25.
- Added [offline tests](phase4/README.md#v1280-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1280-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1280-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1290 How a channel request follows the pending reply

- V1281–1290 trace register 29 bit 3 to channel 2 and command 7. The earlier queued reply updates status first. The channel worker then requests a 10 ms sleep and checks the bit again.
- Added [offline tests](phase4/README.md#v1290-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1290-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1290-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1300 What a late processor completion wakes after two USB replies

- V1291–1300 found no independent manager wake or reboot request in 68 startup schedules. A late processor interrupt left one signal pending for the suspended power task. Only the explicit resume selected the USB manager.
- Added [offline tests](phase4/README.md#v1300-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1300-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1300-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1310 How named responder dispatch reaches the owner guard

- V1301–1310 follow the responder table through registration, lookup and dispatch. A repeat start stops at the owner guard. A named shutdown followed by another start can refresh the state callbacks.
- Added [offline tests](phase4/README.md#v1310-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1310-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1310-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1320 Which length the channel receiver uses

- V1311–1320 trace channel 2 from the callback to its block wait. The first length controls the request. A later nonzero read permits transfer and the block length rounds up to a multiple of four.
- Added [offline tests](phase4/README.md#v1320-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1320-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1320-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1330 What the channel completion event reports

- V1321–1330 follow the block return into the event task. Both tested results post event 2 with the requested length. Only the successful result copies bytes into the destination.
- Added [offline tests](phase4/README.md#v1330-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1330-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1330-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1340 When a peer reply can update status after the copy

- V1331–1340 separate a cleanup indication from the final check that queues work. One later handler call can add a second notice. Each notice independently samples the peer before updating status.
- Added [offline tests](phase4/README.md#v1340-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1340-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1340-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.

## 2027-01-01 · V1350 Which task receives a channel event or late power signal

- V1341–1350 follow a successful channel receive into responder message 7. In 72 separate startup schedules a late power interrupt left one signal pending. Only the explicit resume selected the USB manager.
- Added [offline tests](phase4/README.md#v1350-validation) with 64 starts per pass. Updated the [checklist](phase4/README.md#v1350-camera-checklist), progress chart and [eight screenshots](phase4/replay/v1350-display-observations.md). Camera tests remain on hold.
- Codex assisted with offline analysis, validation, tests, screenshots and documentation for the personal fork.
