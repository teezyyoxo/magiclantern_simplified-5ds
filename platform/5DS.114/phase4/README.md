# EOS 5DS 1.1.4 · Phase 4 offline builds

The [ordinary application](#application-compile-and-link-status) now links. Its startup replay and the small task renderer below are separate tests. Neither build has run on a camera.

## V177 Manager sample provider

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v177-camera-checklist) · [8 simulator screenshots](replay/v177-display-observations.md)

**The sampled word controlled the request. Only a sample of 1 and a transition reply of 1 deferred preparation.**

Without a provider, the reader returned the initial zero and the manager prepared. The installed comparison routine always returned 1 while writing 0, 1 or 2. Only a written 1 added the request. Request result 1 took the early return. Results 0 and 2 reached preparation.

### V177 validation

Each pass verified 64 menu starts. The replay checked 640 provider comparisons with 128 preparation deferrals per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v177-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v177-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v177-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v177-test ROM="$ROM"
python3 -B phase4/test_startup_usb_source_setting.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V177 camera checklist

- [x] Distinguish the callback output from its return value.
- [x] Compare absent and installed providers with three sample words.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the special configuration value and the local state checks.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V176 Manager row conditions

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v176-camera-checklist) · [8 simulator screenshots](replay/v176-display-observations.md)

**Two odd settings bypassed the optional sample when the configuration word was zero. Other pairs ran the sample first.**

The first setting was 2 or 3. The second was 0 or 1. The pair 3 and 1 went straight to preparation for each row. For all other pairs, sample value 1 added a request with arguments 1 and 2. A zero request result allowed preparation.

### V176 validation

Each pass verified 64 menu starts. The replay checked 1536 paired row checks with 384 direct preparations per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v176-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v176-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v176-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v176-test ROM="$ROM"
python3 -B phase4/test_startup_usb_source_deferral.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V176 camera checklist

- [x] Vary both low bits in each of three rows.
- [x] Check the request after sample values zero and one.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Execute the sample routine with a registered provider and with none.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V175 Setup configuration filters

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v175-camera-checklist) · [8 simulator screenshots](replay/v175-display-observations.md)

**Bit 4 of the first configuration field or a second field equal to 4, 6, 7 or 8 returned early before preparation.**

The replay supplied a record at the pointer stored in 0x9E68. Of the 32 combinations, 24 took the early path. The other eight reached the preparation service with the supplied context. The active pair was fixed at 1 and 1 for this comparison.

### V175 validation

Each pass verified 64 menu starts. The replay checked 2048 configuration decisions including 1664 early returns per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v175-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v175-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v175-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v175-test ROM="$ROM"
python3 -B phase4/test_startup_usb_source_filter.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V175 camera checklist

- [x] Run the configuration readers in the decision routine.
- [x] Check 32 combinations with an active row.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Determine how the two row values select the status check.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V174 Manager row selection

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v174-camera-checklist) · [8 simulator screenshots](replay/v174-display-observations.md)

**The active index selected one of three pairs of settings. An unset index logged twice and supplied two zeroes.**

The manager reads the active index from offset 0x84 in the record referenced by 0x9D58. Indices 1 through 3 selected offsets 0x34 through 0x3C in the first group and 0x28 through 0x30 in the second. Each position held a distinct test value. Zero selected neither group.

### V174 validation

Each pass verified 64 menu starts. The replay checked 768 manager input lookups across three rows and an unset row per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v174-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v174-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v174-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v174-test ROM="$ROM"
python3 -B phase4/test_startup_usb_source_action.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V174 camera checklist

- [x] Run the active index reader and both field readers.
- [x] Verify both offsets in all three rows and the unset control.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Connect the record readers to the setup decision.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V173 Final startup sequence release

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v173-camera-checklist) · [8 simulator screenshots](replay/v173-display-observations.md)

**The worker requested queue deletion and sequence release with the USB selector and mode still zero.**

The handler set bit 0 and bit 14 in two separate simulated words while retaining the initial bits in each. It called the final three services before the worker deleted the queue and passed the sequence record to release. No selection appeared on this path.

### V173 validation

Each pass verified 64 menu starts. The replay checked 128 final worker exits with queue and sequence release per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v173-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v173-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v173-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v173-test ROM="$ROM"
python3 -B phase4/test_startup_usb_final_release.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V173 camera checklist

- [x] Follow both register operations through worker exit.
- [x] Check the changed bits and release order.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the manager routine that calls the selector decision.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V172 Final startup worker dispatch

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v172-camera-checklist) · [8 simulator screenshots](replay/v172-display-observations.md)

**The sequencer advanced to index 6 before reaching the final handler services. Both optional paths left the selection words zero.**

The worker took message 5 from the supplied receive service. The cold descriptor selected FE0F12D1. Setting the word at 0x4534 to 1 added the call to FE0F0402. Both paths supplied FE0F1283 to the follow-up registration and reached the final register operations.

### V172 validation

Each pass verified 64 menu starts. The replay checked 128 terminal dispatches with both final branch settings per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v172-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v172-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v172-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v172-test ROM="$ROM"
python3 -B phase4/test_startup_usb_final_worker.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V172 camera checklist

- [x] Dispatch the final completed stage.
- [x] Check the optional service and the registered follow-up routine.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Inspect the final register operations and sequence release.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V171 Final startup event order

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v171-camera-checklist) · [8 simulator screenshots](replay/v171-display-observations.md)

**Every permutation posted index 5 only after all three pending bits cleared. The selector stayed zero.**

The 0x200000 delivery went through the stage callback. The other two bits, 0x1000 and 0x8000, entered the event routine directly. No intermediate delivery posted a stage. The final delivery posted exactly once for each permutation.

### V171 validation

Each pass verified 64 menu starts. The replay checked 384 orders of the three stage five completions per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v171-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v171-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v171-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v171-test ROM="$ROM"
python3 -B phase4/test_startup_usb_final_order.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V171 camera checklist

- [x] Permute the three last stage bits.
- [x] Inspect the remaining mask and selector after each delivery.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the terminal handler with both optional branch settings.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V170 Stage five callback values

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v170-camera-checklist) · [8 simulator screenshots](replay/v170-display-observations.md)

**The callback cleared 0x200000 for 0 and 256. Value 255 left it pending.**

Registration supplied the handle routine and notification routine together. The handle routine stored 88. Each delivery used that handle. Value 255 returned before the second service. The other two deliveries called the common event routine and left mask 0x9000. This distinguishes an exact word comparison from testing just the low byte.

### V170 validation

Each pass verified 64 menu starts. The replay checked 192 callback deliveries with 128 stage five bit clears per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v170-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v170-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v170-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v170-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_select.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V170 camera checklist

- [x] Check the setup and notification callbacks from stage four.
- [x] Compare 0, 255 and 256 with both peer bits still pending.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Reorder the three final notifications.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V169 Stage four callback preparation

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v169-camera-checklist) · [8 simulator screenshots](replay/v169-display-observations.md)

**The selected handler reached callback setup after a service error and, conditionally, after an allocation report.**

The handler requested 0x70800 units. A zero result reached diagnostic 0x4FA. With a supplied return it reached the same registration site as the successful allocation. The initial service error logged separately. The next mask stayed 0x209000 in all comparisons.

### V169 validation

Each pass verified 64 menu starts. The replay checked 256 stage four handlers and 128 allocation reports before callback setup per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v169-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v169-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v169-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v169-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_retain.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V169 camera checklist

- [x] Execute the selected handler up to its registration call.
- [x] Check the first service result and the allocation diagnostic independently.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow both registered routines into the next stage notification.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V168 Stage four dispatch after USB registration

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v168-camera-checklist) · [8 simulator screenshots](replay/v168-display-observations.md)

**Both completion orders selected the same handler with the next mask already installed.**

The startup constructor uses six descriptors at 0x4594. This replay restored the whole table in place of the smaller event fixture. After the last bit of 0x4080 cleared, the receive service delivered index 4. The worker advanced to 5, copied 0x209000 and selected FE0F11DD with argument zero. The selector and mode were still zero.

### V168 validation

Each pass verified 64 menu starts. The replay checked 128 stage four dispatches into the next cold mask per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v168-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v168-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v168-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v168-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_rechoose.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V168 camera checklist

- [x] Restore the six cold sequence descriptors.
- [x] Verify the callback pointer, argument, index and next mask at the call instruction.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the selected handler through the next registration.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V167 Stage completion after a rejected post

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v167-camera-checklist) · [8 simulator screenshots](replay/v167-display-observations.md)

**When the post returned 9 the pending mask stayed empty. Repeating either event returned 3 without another post.**

Both file and USB were tested as the final event. The service returned either 0 or 9 after the mask was cleared. The latter path logged the result and returned it to the caller. Neither path restored a pending bit. This checks the immediate retry behavior only.

### V167 validation

Each pass verified 64 menu starts. The replay checked 256 stage post outcomes and 512 repeat checks before dispatch per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v167-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v167-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v167-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v167-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_publish.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V167 camera checklist

- [x] Compare successful and rejected final posts.
- [x] Check both repeat calls while the worker remains paused.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Use the six cold descriptors to identify the next stage and handler.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V166 File and USB event ordering

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v166-camera-checklist) · [8 simulator screenshots](replay/v166-display-observations.md)

**Both orders posted stage 4 exactly once. A duplicate of either bit returned 3.**

The file event used the common event routine. USB entered through repeated startup. Whichever came first left only its counterpart pending. The final event posted index 4. Replaying it before a worker turn left the mask at zero and the index at 4.

### V166 validation

Each pass verified 64 menu starts. The replay checked 128 stage completions with 256 duplicate notifications per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v166-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v166-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v166-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v166-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_late.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V166 camera checklist

- [x] Exercise both completion orders with duplicates.
- [x] Check the outstanding mask after each duplicate and before dispatch.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Inspect a rejected final post and repeat both calls.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V165 Repeated USB startup at stage four

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v165-camera-checklist) · [8 simulator screenshots](replay/v165-display-observations.md)

**A repeated event cleared only the USB bit. The stage posted when that bit was the last outstanding one.**

### Is file readiness implied?

The repeat entry supplied 0x4000 to a stage four record. With 0x4080 pending it left 0x80 and issued no queue call. With only 0x4000 it posted index 4. A record with only 0x80 or no pending bits returned 3.

The four selection words stayed zero. The test uses a supplied sequence record after the original startup call.

### V165 validation

Each pass verified 64 menu starts. The replay checked 256 repeated startup events at the stage four barrier per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v165-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v165-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v165-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v165-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_delivery.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V165 camera checklist

- [x] Execute the event routine on a repeat entry with four pending masks.
- [x] Check the queue service call, remaining file bit and selector state.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Compare the two completion orders and repeated notifications.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V164 USB status readback and selection gate

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v164-camera-checklist) · [8 simulator screenshots](replay/v164-display-observations.md)

**Status 2 could return while the selector and current mode remained zero. A zero gate published the alternate selection.**

### Can the status alone select USB?

With a nonzero gate only request 2 called the driver check and wrote the USB progress field. All three requests returned the supplied driver status. The write trace showed no selector publication.

With gate zero, all three requests stored 1 in both selector and mode. V161 observed gate 1 at cold registration. The other gate values are comparison inputs.

### V164 validation

Each pass verified 64 menu starts. The replay checked 576 status checks with 192 forced alternate publications per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v164-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v164-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v164-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v164-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_gate.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V164 camera checklist

- [x] Separate status readback from the two selection words.
- [x] Compare three requests against gate values 0, 1 and 2.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the startup event into the pending mask.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V163 Repeated startup with a retained selector

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v163-camera-checklist) · [8 simulator screenshots](replay/v163-display-observations.md)

**Re-entering startup after event publication posted the event again without changing the selector or repeating callback registration.**

### Does startup retry registration?

After either first pass, the firmware setter supplied one of three selector values and the test raised both driver levels. The repeat entry issued only the event call. Both callback slots retained their client routine and mode stayed zero.

A repeated event therefore does not by itself account for another initial callback in this path.

### V163 validation

Each pass verified 64 menu starts. The replay checked 384 repeated startup events across three retained selector states per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v163-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v163-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v163-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v163-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_repeat.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V163 camera checklist

- [x] Repeat startup after both initial service outcomes.
- [x] Check retained selectors 0, 1 and 2 with both driver levels high.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Determine when the selection check publishes a value.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V162 Startup event after cold USB registration

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v162-camera-checklist) · [8 simulator screenshots](replay/v162-display-observations.md)

**The caller posted event 0x4000 with the selector still zero on both success and error paths.**

### What did the event establish?

The replay continued on the stack saved at the client registration return. The next four services either succeeded or each returned 5. The error path logged each result and ran the remaining initializers. Both paths set the startup flag before the event.

There were no intermediate writes to the four selection words on the observed path. The called services were simulated, so work inside them remains outside this check.

### V162 validation

Each pass verified 64 menu starts. The replay checked 256 startup tails including 128 service error sequences and 256 event posts per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v162-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v162-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v162-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v162-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_event.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V162 camera checklist

- [x] Continue from callback registration to the startup event.
- [x] Compare both pool choices with four successful and four failing service returns.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check a repeat entry after the startup flag is set.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V161 Cold USB callback order

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v161-camera-checklist) · [8 simulator screenshots](replay/v161-display-observations.md)

**Both initial callbacks ran with all four selector fields zero. The first ran before USB replaced its default handler.**

### Which handler is live?

At the first callback the alternate slot held the client routine. The USB slot still held FE49D899. At the second callback both held the client routine. Neither registration wrote the selector, mode or either progress word. Both packets were closes.

The initial USB gate was one with and without the optional pool. An enabled gate alone did not select USB.

### V161 validation

Each pass verified 64 menu starts. The replay checked 128 cold starts with 256 callback observations before selector publication per pass. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v161-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v161-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v161-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v161-test ROM="$ROM"
python3 -B phase4/test_startup_usb_boot_fields.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V161 camera checklist

- [x] Observe both callback slots during cold registration.
- [x] Watch the four selection words for intermediate writes.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow startup through its event with service errors.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V160 USB client stop before setup resumes

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v160-camera-checklist) · [8 simulator screenshots](replay/v160-display-observations.md)

**With selector 2 supplied, the posted client requests reached stop while setup was suspended. Two wakes and four scheduler checks produced no independent continuation.**

### What continued before setup resumed?

The setup caller timed out. After the delayed setup signal, registration posted 3 and 2. The replay supplied selector 2 through the firmware setter and let the client run. The scan response produced message 10 and the client posted a close. The original caller was still suspended when that close reached its stop wait.

| Client request | Signal available to the wait | Command still queued |
| --- | --- | --- |
| Enable | Late setup | 22 |
| Message 10 | Enable | 27 |
| Close | Command 27 | 23 |

The stop worker then left one signal. Both task wake requests were recorded. At each of four subsequent scheduler checks the two tasks were still suspended, the caller was off its ready queue and idle was selected. Only the explicit resume control dispatched the setup state and added another open. The client packet history went from 3, 2, 10, 3 to 3, 2, 10, 3, 2.

The test pauses client cleanup at the stop wait return. The caller, poster and USB worker checks cover that interval. The selector input, scan response and ordering are supplied. Whether a cold start produces this sequence remains open.

### What changed in V131–V160?

| Rounds | Result | Evidence still needed |
| --- | --- | --- |
| V131–V140 | Pending bit 28 routed to event 2 in group 4. A second pending indication produced another message 11 after the worker restored the mask and the handler ran again. Removing the indication prevented that delivery. | The physical source, persistence and timing of that second indication. |
| V141–V150 | Two opens shared one driver. The second replaced both registration contexts. Ordinary close reset the completion callback and row 1. Row 2 retained its values through return and was replaced on reopen. The reuse branch retained the current object. | Actual dispatch and object lifetime between close and the next registration. |
| V151–V154 | With one signal present and command 23 queued, both orders gave a successful wait. Running the client first left one signal after both operations. Running the worker first left zero. | Which order a real startup selects. A successful wait alone cannot identify which command finished. |
| V155–V157 | A rejected send still reached the wait. At diagnostic 0x18C, the driver was inactive and the USB client still published. Supplying a return let cleanup and alternate selection run. | Whether that diagnostic returns under the camera's policy and how work is scheduled during cleanup. |
| V158–V160 | Enable, stop, another enable and the posted client sequence all allowed USB work while the setup caller was suspended. The tested wakes and time advances never resumed that caller. | An independent path that actually restores execution or performs a verified recovery. |

V153 and V154 used explicit resume **before** client processing. V160 delayed it until **after** the scheduler checks. That removed the duplicate open from the initial packet sequence. With the client first, V153 and V160 gave the same sequence of three successful waits. V154 changed only the final worker order.

### Recovery and validation

Five earlier checks matched the V110 logs byte for byte. The diagnostic dispatcher reached the 50 ms sleep boundary in both cases. Supervision replayed 20 suspensions and 9,180 timer interrupts without startup progress. Four explicit resumes reached the next post. Delayed registration reproduced the difference between running before and after the caller returned. The reset checks used 20 reboot requests, 20 task exceptions, 20 interrupt exceptions and eight registered controls. Those reset inputs were supplied. No hardware watchdog was exercised.

The 30 rounds covered 1,920 menu starts and 28 worker starts per pass. Three matching passes totaled **5,844 starts**, excluding the earlier checks. The Prism suite passed 20 local tests and the separate offline import test.

### Camera decision

**Keep camera testing on hold.** The checklist rose from 187 of 227 to 217 of 257 as the 30 new checks were added and completed. The same 40 items remain open, including eight in the platform phase. The chart counts completed checks equally. It cannot estimate the remaining time to a camera trial. The V7b incident and the independent recovery review remain open. The V33 package is unchanged.

### V131–V160 screenshot index

Each gallery contains eight simulator captures. The menu pixels matched across all 240 captures. The tests record the queue, callback and task observations separately.

| Gallery | Test focus |
| --- | --- |
| [V131](replay/v131-display-observations.md) | Alternate USB state edges |
| [V132](replay/v132-display-observations.md) | Alternate USB table registration |
| [V133](replay/v133-display-observations.md) | Alternate USB packet routing |
| [V134](replay/v134-display-observations.md) | Alternate USB queue ownership |
| [V135](replay/v135-display-observations.md) | Alternate USB interrupt event selection |
| [V136](replay/v136-display-observations.md) | Alternate USB interrupt masking |
| [V137](replay/v137-display-observations.md) | Alternate USB worker delivery |
| [V138](replay/v138-display-observations.md) | Alternate USB state machine delivery |
| [V139](replay/v139-display-observations.md) | Alternate USB re-enable after dispatch |
| [V140](replay/v140-display-observations.md) | Alternate USB repeated delivery |
| [V141](replay/v141-display-observations.md) | Duplicate USB open service ownership |
| [V142](replay/v142-display-observations.md) | Duplicate USB client close selection |
| [V143](replay/v143-display-observations.md) | USB close helper and published client |
| [V144](replay/v144-display-observations.md) | USB driver registration on duplicate open |
| [V145](replay/v145-display-observations.md) | USB callback delivery after replacement |
| [V146](replay/v146-display-observations.md) | USB callback rows during ordinary close |
| [V147](replay/v147-display-observations.md) | USB callback ownership across command 23 |
| [V148](replay/v148-display-observations.md) | USB registration after a completed stop |
| [V149](replay/v149-display-observations.md) | USB delayed client reuse |
| [V150](replay/v150-display-observations.md) | USB close before delayed reuse |
| [V151](replay/v151-display-observations.md) | USB stop and the pending command 27 signal |
| [V152](replay/v152-display-observations.md) | USB worker completion after stop returns |
| [V153](replay/v153-display-observations.md) | USB client stop from the posted close |
| [V154](replay/v154-display-observations.md) | USB stop worker before the client wait |
| [V155](replay/v155-display-observations.md) | USB stop rejection and repeat calls |
| [V156](replay/v156-display-observations.md) | USB client state at the stop diagnostic |
| [V157](replay/v157-display-observations.md) | USB alternate selection after a stop report |
| [V158](replay/v158-display-observations.md) | USB stop with the setup caller suspended |
| [V159](replay/v159-display-observations.md) | USB reactivation before setup resumes |
| [V160](replay/v160-display-observations.md) | USB client stop before setup resumes |

### V160 validation

Each pass verified 64 menu starts and 4 worker starts. The four worker starts exercised the posted client path and eight task wake requests. The 64 menu starts separately checked replacement and delayed reuse. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v160-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v160-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v160-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v160-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_review.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V160 camera checklist

- [x] Run enable, message 10 and the posted close before explicitly resuming setup.
- [x] Check all three waits, the remaining signal and both task states before the resume control.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the selector source before registration and follow cleanup and alternate dispatch while setup is still suspended. Check for an independent resume, watchdog or reset source.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V159 USB reactivation before setup resumes

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v159-camera-checklist) · [8 simulator screenshots](replay/v159-display-observations.md)

**Re-enabling took the pending stop signal. The next active call skipped the wait, and the suspended setup caller still required explicit resume in this replay.**

### Does the new enable release setup?

The inactive driver had one pending signal after stop. A new enable set the driver active, queued 22 and took that signal. The worker supplied a replacement. Calling enable once more left the count at one and produced no new queue or completion actions.

Neither task continued after the wake requests or the four subsequent scheduler checks. The same explicit resume control reached the saved continuation with the driver active.

### V159 validation

Each pass verified 64 menu starts and 4 worker starts. Each pass checked four reactivations, four active repeats and eight wake requests. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v159-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v159-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v159-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v159-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_repeat.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V159 camera checklist

- [x] Repeat enable after command 23 completes before setup resumes.
- [x] Check a second command 22 turn, the active repeat and both suspended tasks.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the posted client sequence with the selector supplied before resume.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V158 USB stop with the setup caller suspended

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v158-camera-checklist) · [8 simulator screenshots](replay/v158-display-observations.md)

**Enable and stop completed with the selector still zero. Wake requests and four scheduler checks left the setup caller suspended.**

### Who resumed setup?

After setup expired, the late worker produced a signal. A direct enable took it. Command 22 supplied the next signal, stop consumed that one and command 23 left a new one. The driver was inactive again.

Both wake requests were recorded. With additional time advances of 1, 10,000, 15,000 and 180,000 model units, both tasks stayed suspended and the scheduler selected idle. The completion count remained one. Only the subsequent explicit resume reached the recorded caller continuation.

### V158 validation

Each pass verified 64 menu starts and 4 worker starts. Each pass exercised four suspended setup sequences and eight task wake requests alongside the menu controls. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v158-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v158-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v158-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v158-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_resume.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V158 camera checklist

- [x] Run enable and stop without publishing a selector or resuming setup.
- [x] Observe both task states, timers, queued work and the remaining completion before a positive resume control.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Repeat enable after stop and check the next active call.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V157 USB alternate selection after a stop report

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v157-camera-checklist) · [8 simulator screenshots](replay/v157-display-observations.md)

**With a returning stop diagnostic, both post outcomes allowed cleanup and alternate selection. Dispatching a delayed accepted stop preserved the new selection.**

### A conditional continuation

The close ran through wait result 9, diagnostic 0x18C and a supplied return. Disconnect and release then ran. The client pointer cleared and the selector state became (1, 1, 0, 2) for both post outcomes.

For the accepted post only, the worker dispatched command 23 after alternate startup. The stop marker changed to 1 while the selector state and the cleared pointer stayed unchanged. A selector change on this continuation cannot show that a suspended task can reach it independently.

### V157 validation

Each pass verified 64 menu starts. Each pass covered 128 returning reports and 64 delayed command 23 turns. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v157-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v157-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v157-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v157-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_timer.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V157 camera checklist

- [x] Follow a returning diagnostic through close and alternate selection.
- [x] Inspect the selector and publication fields again after delayed stop dispatch.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Test whether successful stop completion restores a suspended setup caller.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V156 USB client state at the stop diagnostic

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v156-camera-checklist) · [8 simulator screenshots](replay/v156-display-observations.md)

**The stop diagnostic saw USB selected and the client still published with driver activity already clear. Both post outcomes reached the same boundary.**

### What has changed by the time the diagnostic runs?

The scan response led to message 10, command 27 and a posted close. The replay recorded the client pointer before taking that close and checked the pointer again at entry to the report service.

With wait result 9, the diagnostic number was 0x18C. Driver activity was already zero, but the selector was still 2 and the same nonzero pointer remained published. This held whether the stop post succeeded or the rejected message had already been released.

### V156 validation

Each pass verified 64 menu starts. Each pass paused at 128 stop diagnostics, including 64 rejected sends. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v156-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v156-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v156-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v156-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_wait.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V156 camera checklist

- [x] Pause the scan driven close at the stop diagnostic.
- [x] Inspect the original client pointer, active field, selector and diagnostic number.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Compare the returning diagnostic with a delayed command 23 worker turn.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V155 USB stop rejection and repeat calls

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v155-camera-checklist) · [8 simulator screenshots](replay/v155-display-observations.md)

**Stop cleared activity before the send. A rejection freed the message and still reached the wait. A repeat stop skipped the post in all four comparisons.**

### Does a repeat send command 23 again?

The send service inspected the active field and the three command words before returning success or rejection. Both results reached the 10,000-unit wait. Rejection also logged the result and released the message.

Wait result 9 reached diagnostic 0x18C in both send cases. After a supplied return from the diagnostic the active field was still zero. The immediate repeat logged entry and returned without another allocation, post or wait. A successful wait gave the same repeat behavior.

### V155 validation

Each pass verified 64 menu starts. Each pass covered 256 pairs of stops. Half used rejected sends and half returned wait result 9. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v155-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v155-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v155-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v155-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_event.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V155 camera checklist

- [x] Compare accepted and rejected stop sends with both wait results.
- [x] Check the stop diagnostic and the next call after a returning diagnostic.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Stop at the diagnostic during the close that follows the scan response.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V154 USB stop worker before the client wait

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v154-camera-checklist) · [8 simulator screenshots](replay/v154-display-observations.md)

**The command 23 signal returned zero with one completion already pending. The count stayed at one. The next take emptied it.**

### Does the order matter?

The fifth packet and the stop post are unchanged from V153. A worker turn now fits between the post and the take. The service returned zero at FE49D594 and the completion count remained at one. The client then took it successfully.

| Order after stop post | Count before wait | Count after both operations |
| --- | --- | --- |
| V153 client first | 1 | 1 |
| V154 worker first | 1 | 0 |

The wait result alone did not distinguish the two orders.

### V154 validation

Each pass verified 64 menu starts and 4 worker starts. Each pass checked four early worker turns and all three client waits per sequence. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v154-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v154-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v154-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v154-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_credit.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V154 camera checklist

- [x] Run command 23 before the close wait with a signal already pending.
- [x] Compare the signal return and remaining count with the client first schedule.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Compare send rejection and wait timeout at the stop entry.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V153 USB client stop from the posted close

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v153-camera-checklist) · [8 simulator screenshots](replay/v153-display-observations.md)

**The client consumed packet five and took the command 27 signal with command 23 still queued. The stop worker left a new signal.**

### Which caller took each signal?

The client processed 3, 2, 2, 10 and 3. The second open replaced the object. The replay retained the running client context at the loop and delivered the close posted by message 10.

| Client wait | Pending signal before the take | Work still queued |
| --- | --- | --- |
| Enable | Late setup | 22 |
| Message 10 | Enable | 27 |
| Close | Command 27 | 23 |

All three used the same handle and a 10,000-unit wait. At the stop return the count was zero. Running the worker then left one signal. The replacement client was still published at the observation point before cleanup.

### V153 validation

Each pass verified 64 menu starts and 4 worker starts. Each pass checked four five-packet sequences and 12 client waits alongside the second open controls. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v153-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v153-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v153-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v153-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_worker.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V153 camera checklist

- [x] Drive the posted close into the client stop wait.
- [x] Verify the packet order, driver activity, completion counts and published object before cleanup.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Move the stop worker between the post and the client wait.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V152 USB worker completion after stop returns

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v152-camera-checklist) · [8 simulator screenshots](replay/v152-display-observations.md)

**Command 23 ran once, set the stop marker and signalled the same completion the caller had just taken.**

### A second signal

The stop caller returned at count zero and the repeat call left one command in the queue. The replay zeroed the marker as a write check and let the worker take that command.

The worker reached the stop service once with 49, left the marker at 1, signalled the shared completion and released message 23. The queue was empty with a completion count of 1. No client wait ran during this turn.

### V152 validation

Each pass verified 64 menu starts and 4 worker starts. Each pass checked four late worker turns and the 64 paired menu starts. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v152-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v152-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v152-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v152-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_queue.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V152 camera checklist

- [x] Run queued command 23 after the stop caller returns.
- [x] Record the stop service argument, marker, signal handle, released message and queue depth.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Feed the posted close through the client instead of calling stop directly.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V151 USB stop and the pending command 27 signal

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v151-camera-checklist) · [8 simulator screenshots](replay/v151-display-observations.md)

**A direct stop posted command 23, cleared active state and consumed the existing command 27 signal. Repeating stop added no work.**

### Who satisfied the wait?

After V128, message 10 had taken the command 22 signal and the worker had signalled for 27. The close packet was still pending. At this boundary the test called stop directly. Its 10,000-unit wait took the sole available signal while the queue still contained 23.

The active field was already zero. A second call added neither a wait nor a post. The worker had yet to process the original stop.

### V151 validation

Each pass verified 64 menu starts and 4 worker starts. Each pass checked four scheduled stops and four immediate repeats alongside 64 second open comparisons across three field values. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v151-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v151-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v151-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v151-test ROM="$ROM"
python3 -B phase4/test_startup_usb_stop_consumer.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V151 camera checklist

- [x] Test a second stop before command 23 runs.
- [x] Compare queue occupancy and the completion count after each return.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow command 23 through the worker after stop returns.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V150 USB close before delayed reuse

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v150-camera-checklist) · [8 simulator screenshots](replay/v150-display-observations.md)

**When reuse was requested, close retained the object. Only service output 1 kept the reuse request for the next open.**

### Which close preserves the request?

All three controls start with the reuse field at 1. Output 0 or 2 in the first service result word cleared the field while keeping the current client published. The next ordinary open constructed a new client.

Output 1 selected driver reset and selector reevaluation. With status 2 supplied, the selector stayed on USB and the next open took the delayed path. The original client remained published and the request cleared on that open.

### V150 validation

Each pass verified 64 menu starts. Each pass exercised 192 special closes with 64 selector checks and delayed reuses. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v150-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v150-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v150-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v150-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_cycle.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V150 camera checklist

- [x] Follow the special close path with all three service outputs.
- [x] Check whether selector reevaluation and reuse occur together.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Identify which signal the next USB stop can take after command 27.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V149 USB delayed client reuse

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v149-camera-checklist) · [8 simulator screenshots](replay/v149-display-observations.md)

**Only client field 40 equal to 1 took the 200 ms sleep and reused the current object. Both other inputs replaced it.**

### Does a second open always construct a client?

Inputs 0 and 2 both constructed the replacement with flag 190. Input 1 took a separate branch, logged the decision, requested a sleep of 200 and re-entered driver enable. With the driver already active it skipped a new send. The object pointer and flag 90 were unchanged.

The branch cleared the reuse field on return. It does not by itself explain how that field becomes 1 before the second open.

### V149 validation

Each pass verified 64 menu starts. Each pass compared 192 second opens with 64 delayed reuses and 128 replacements. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v149-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v149-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v149-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v149-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_state.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V149 camera checklist

- [x] Compare the exact delayed reuse condition on a second open.
- [x] Verify the retained flag handle and cleared reuse field after the sleep request.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check how a preceding close handles the reuse field and service result.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V148 USB registration after a completed stop

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v148-camera-checklist) · [8 simulator screenshots](replay/v148-display-observations.md)

**The next open used a new client, installed both rows and issued command 22 after either preceding close sequence.**

### What does reopening restore?

The replay allocated a third address and supplied a new flag handle 290. The published client and both driver contexts changed together. The completion slot and the two higher-level USB callbacks again held their client handlers. The closed allocation still contained the test fill pattern.

Both paths wrote command 22 into an initially cleared packet location. On return the selector, mode and USB state were all 2 and driver activity was 1.

### V148 validation

Each pass verified 64 menu starts. Each pass verified 128 fresh registrations with 128 new enable posts. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v148-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v148-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v148-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v148-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_restore.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V148 camera checklist

- [x] Reopen with a distinct allocation after the stop worker and cleanup.
- [x] Check both registration rows, the active word and the fresh enable packet.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Compare the alternate open branch that can reuse a published object.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V147 USB callback ownership across command 23

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v147-camera-checklist) · [8 simulator screenshots](replay/v147-display-observations.md)

**The command 23 worker completed before client cleanup. Neither registered row changed during that worker turn.**

### Does the stop worker retire the registration?

The driver cleared activity and posted 23. When the worker signaled, both rows and the current client pointer still matched their pre-stop values. After the scheduled wait returned the client reset row 1 and cleared the published pointer. Row 2 remained unchanged at this boundary.

Ordinary close left selector 2 in place and cleared the mode and USB table state. This separates a completed driver stop from the later changes made by the waiting client.

### V147 validation

Each pass verified 64 menu starts. Each pass completed 128 stop workers and 128 ordinary cleanups. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v147-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v147-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v147-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v147-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_event.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V147 camera checklist

- [x] Run driver stop on both single and duplicate close paths.
- [x] Check the driver rows before and after the waiting client returns.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Verify the next open publishes a distinct client and reinstalls both rows.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V146 USB callback rows during ordinary close

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v146-camera-checklist) · [8 simulator screenshots](replay/v146-display-observations.md)

**The ordinary close restored the completion callback and row 1. Row 2 remained unchanged at the observed return.**

### Which registrations change?

Close called the completion reset routine, then selected type 1 for the row reset. The first row ended with its default handler and storage. The second row matched its pre-close values. Both single and duplicate opens followed this sequence.

The higher-level client pointer cleared in both cases. These observations give separate checks for client publication, the completion routine and each driver row.

### V146 validation

Each pass verified 64 menu starts. Each pass checked 128 closes and the three driver registration fields after each close. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v146-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v146-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v146-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v146-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_unregister.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V146 camera checklist

- [x] Execute the driver unregister calls on ordinary close.
- [x] Compare both rows after single and duplicate opens.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Include the command 23 worker and compare the same rows before cleanup.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V145 USB callback delivery after replacement

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v145-camera-checklist) · [8 simulator screenshots](replay/v145-display-observations.md)

**Both installed rows sent message 5 with the supplied argument. Clearing the owner gate suppressed delivery.**

### What reaches the client?

Each callback used flag 83 with argument 1 and copied a distinct event argument into the second word of a 36-byte message 5. Calling the installed completion routine used the same flag. The client queue kept the final argument 32.

The inactive owner returned from both event routines and the completion routine without further flag or queue services. The queue result checks the callback gate independently of how the transport chooses the row.

### V145 validation

Each pass verified 64 menu starts. Each pass verified 128 active callback deliveries and 128 inactive comparisons. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v145-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v145-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v145-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v145-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_owner.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V145 camera checklist

- [x] Exercise the two callbacks after replacement.
- [x] Check the argument, client flag operations and inactive owner control.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Inspect the individual row transitions on ordinary close.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V144 USB driver registration on duplicate open

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v144-camera-checklist) · [8 simulator screenshots](replay/v144-display-observations.md)

**Both callback rows were replaced on the second open. The client objects held the same driver pointer.**

### How many owners are registered?

The two open requests wrote to the same driver object. Both type 1 and type 2 registered the same callback function. Each row recorded the current client and its storage at client offset 40. The second construction replaced both contexts with the new allocation.

Row zero retained its initial values. The completion callback also occupied the same slot after both opens. The driver therefore held one current registration per observed type.

### V144 validation

Each pass verified 64 menu starts. Each pass built 128 clients and checked the four callback row installations per pair. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v144-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v144-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v144-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v144-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_handles.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V144 camera checklist

- [x] Run both client constructors against a shared USB driver.
- [x] Inspect both registered callbacks, their arguments and the unchanged row zero.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Exercise each installed row with an active and inactive client owner.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V143 USB close helper and published client

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v143-camera-checklist) · [8 simulator screenshots](replay/v143-display-observations.md)

**The close helper accepted a marked earlier object when explicitly given that pointer. It restored shared callbacks while the published client pointer stayed unchanged.**

### What does the helper check?

The test preserves the replacement publication and calls the close helper in isolation. The earlier object with an intact marker reached release of its own three services and allocation. The helper also restored shared driver callbacks. A zero marker returned 7 before those calls.

The current object pointer, current flag 190 and client gate stayed in place in both controls. This distinguishes the helper accepting an argument from the ordinary close actually supplying that argument.

### V143 validation

Each pass verified 64 menu starts. Each pass checked 64 marked and 64 cleared-marker comparisons. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v143-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v143-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v143-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v143-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_release.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V143 camera checklist

- [x] Separate helper acceptance from automatic object selection.
- [x] Compare intact and cleared markers with the replacement client published.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run both registrations through the driver object and inspect the callback rows.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V142 Duplicate USB client close selection

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v142-camera-checklist) · [8 simulator screenshots](replay/v142-display-observations.md)

**The ordinary close retired the currently published object and its services. After two opens the first object retained its marker and original service fields.**

### Which object does message 3 retire?

A single open led to release of services 94, 96 and 92 followed by its object and flag 90. After a second open the corresponding calls used 194, 196, 192, the replacement object and flag 190. In each case the marker was zero and the USB callbacks were at defaults before the free service.

The object pointer and client gate ended at zero. The earlier allocation in the duplicate case was outside that close sequence. Its separate lifetime still needs evidence.

### V142 validation

Each pass verified 64 menu starts. Each pass verified 64 single-client closes and 64 closes after a duplicate. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v142-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v142-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v142-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v142-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_close.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V142 camera checklist

- [x] Compare ordinary close after one and two opens.
- [x] Verify the resource release arguments and restored callbacks at free time.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check the close helper separately from the caller that selects its argument.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V141 Duplicate USB open service ownership

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v141-camera-checklist) · [8 simulator screenshots](replay/v141-display-observations.md)

**The second open published a different object and four new service handles. Both objects reported the same driver.**

### Which resources belong to each open?

| Field | First | Second |
| --- | ---: | ---: |
| Driver | 42 | 42 |
| Object services | 92, 96, 94 | 192, 196, 194 |
| Client flag | 90 | 190 |

Both publications pointed to the second object after the duplicate. Both markers were present. The active driver skipped a second wait. Messages 10 and 11 each reached their selected branch on separate runs.

### V141 validation

Each pass verified 64 menu starts. Each pass exercised 128 duplicate opens and 128 follow-up message selections. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v141-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v141-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v141-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v141-test ROM="$ROM"
python3 -B phase4/test_startup_usb_pair_open.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V141 camera checklist

- [x] Allocate distinct resources on consecutive opens.
- [x] Check both client messages against the replacement object and compare markers.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Identify the object and service set used by the next ordinary close.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V140 Alternate USB repeated delivery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v140-camera-checklist) · [8 simulator screenshots](replay/v140-display-observations.md)

**A second pending bit survived the simulated mask interval and produced another message 11 when the interrupt ran again. Withdrawing it prevented the repeat.**

### Does the client see a repeat?

The second interrupt entry while masked produced no queue allocation. The first worker then called the installed sender and posted message 11. Its final mask update allowed the next interrupt check.

| Pending input at recheck | New client posts | Reply count |
| --- | ---: | ---: |
| Withdrawn | 0 | 1 |
| Retained | 1 | 1 |

Unlike a USB type 1 response on selector 2, this alternate callback left the count unchanged. The repeat requires an eligible input and another interrupt check. The test cannot establish either physical condition.

### V140 validation

Each pass verified 64 menu starts. The 128 masked arrivals produced 64 repeat posts. The first event reached the client in both schedules. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v140-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v140-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v140-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v140-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_replay.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V140 camera checklist

- [x] Carry a repeated pending event through the handler into message 11.
- [x] Compare retained and withdrawn inputs before a second interrupt check.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Track service ownership when two consecutive opens publish different clients.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V139 Alternate USB re-enable after dispatch

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v139-camera-checklist) · [8 simulator screenshots](replay/v139-display-observations.md)

**The worker restored eligibility for bit 28 after its callback. Bit 16 selected one of two register pairs.**

### When is a second delivery possible?

The handler takes the alternate lock, calls the registered client and samples bit 16. The pair at offsets 0x208 and 0x20C became 0x100000D1 and 0x100000C2 for a clear input, or 0x020000D1 and 0x020000C2 for a set input.

Both paths cleared bit 28 in the main mask and bit 0 in the secondary mask. They set bits 16 and 17 in the word at offset 0x100 and returned the lock. This locates the re-enable operation after the client call.

### V139 validation

Each pass verified 64 menu starts. Each pass verified 128 complete event handlers split evenly between the two levels. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v139-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v139-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v139-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v139-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_return.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V139 camera checklist

- [x] Run the fifth event handler through its final mask updates.
- [x] Check both input levels, the register pair and the returned channel lock.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Repeat the interrupt with a pending event held or withdrawn during dispatch.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V138 Alternate USB state machine delivery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v138-camera-checklist) · [8 simulator screenshots](replay/v138-display-observations.md)

**The copied dispatcher reached the alternate event handler through the fifth table. Both controls returned the body to the pool.**

### Which entry executes?

The test uses the startup copy of the dispatcher and the fifth ROM descriptor. Creation installed a single state with five event rows. The worker consumed the envelope and selected the machine through the group field. Event 2 reached the alternate handler while the state remained zero.

The comparison invalidated only the machine identity. It bypassed the handler. The worker still returned the body to the pool after the dispatch call. A released record alone cannot establish callback delivery.

### V138 validation

Each pass verified 64 menu starts. Each pass exercised 128 queued events with 64 handler entries and 64 inactive controls. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v138-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v138-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v138-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v138-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_clear.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V138 camera checklist

- [x] Execute state machine creation and dispatch for the interrupt packet.
- [x] Compare a registered machine with an inactive identity control.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Complete the handler and check which changes restore interrupt eligibility.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V137 Alternate USB worker delivery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v137-camera-checklist) · [8 simulator screenshots](replay/v137-display-observations.md)

**The worker copied the envelope fields before freeing it. With the channel active it dispatched the body and returned it to the packet pool.**

### What is still live during dispatch?

The replay overwrote the 16-byte wrapper at release. The running worker still delivered event 2 with the original body address and length 28. At pool release the wrapper was overwritten and the body still contained event 2.

Clearing the run flag during receive left the wrapper released but bypassed the dispatcher. No body release was observed by that return. In both cases bit 28 stayed masked at the simulated dispatch boundary.

### V137 validation

Each pass verified 64 menu starts. Each pass verified 128 receives with 64 normal deliveries and 64 stop controls. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v137-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v137-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v137-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v137-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_pending.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V137 camera checklist

- [x] Deliver the interrupt packet through the channel receive loop.
- [x] Poison released storage and observe the stop check between receive and dispatch.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the copied state machine and verify which handler receives the group 4 event.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V136 Alternate USB interrupt masking

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v136-camera-checklist) · [8 simulator screenshots](replay/v136-display-observations.md)

**The interrupt handler acknowledged unmasked bit 28 and set its inhibit bit before posting event 2. A masked bit stayed pending in the replay.**

### When is event 2 eligible?

The entry reads the high byte at D6000008 and excludes the mask at D6000004. The inner handler reads both again. A visible bit 28 sets the mask and updates the two secondary words at offsets 0x108 and 0x118 to 0x110000 and 0x10000 from zero.

The mixed case included bit 25 and a low control bit. Masking bit 28 still allowed event 0. The pending word retained both the masked bit and the low control bit.

### V136 validation

Each pass verified 64 menu starts. Each pass exercised 384 interrupt inputs and observed 128 unmasked event 2 deliveries. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v136-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v136-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v136-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v136-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_mask.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V136 camera checklist

- [x] Exercise the interrupt entry against active and inhibited event inputs.
- [x] Check the pending word and both secondary masks after the handler returns.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Consume the posted wrapper and compare worker delivery with a stopped channel.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V135 Alternate USB interrupt event selection

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v135-camera-checklist) · [8 simulator screenshots](replay/v135-display-observations.md)

**The top byte of the pending word selects events 0 through 3. Bit 28 produces group 4 event 2 before the client notifications.**

### Which input posts the alternate event?

| Bit | Group 4 event |
| ---: | ---: |
| 25 | 0 |
| 24 | 1 |
| 28 | 2 |
| 30 | 3 |

The combined word posted those records in table order. Each had six zero or group fields followed by its event number. Bit 28 also called the client service with handle 42 after the post. Bit 27 took a separate client path. The three auxiliary client slots were empty.

### V135 validation

Each pass verified 64 menu starts. The 576 routes produced 128 event 2 records on the main channel. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v135-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v135-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v135-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v135-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_source.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V135 camera checklist

- [x] Map the high byte to group 4 event packets.
- [x] Compare the eight individual inputs with the combined input and verify all record words.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the interrupt filter with the event masked and unmasked.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V134 Alternate USB queue ownership

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v134-camera-checklist) · [8 simulator screenshots](replay/v134-display-observations.md)

**A rejected send released the 16-byte wrapper. The separate 28-byte record remained with the caller at the return boundary.**

### Where does ownership change?

A successful send passed queue 226 a wrapper containing zero, the event number, a record pointer and length 28. The worker receives that wrapper. A rejected send returned 1 after releasing just the wrapper. The channel identity check returned 7 before allocating a wrapper.

The control checks both objects separately. The original group and event were still readable from the pool record at all three return boundaries.

### V134 validation

Each pass verified 64 menu starts. Each pass checked 192 accepted sends, 192 rejected sends and 192 invalid channel controls. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v134-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v134-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v134-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v134-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_queue.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V134 camera checklist

- [x] Follow group 4 through the channel send wrapper.
- [x] Check allocation, record identity and the return codes for three events.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the alternate producer and identify which input selects event 2.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V133 Alternate USB packet routing

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v133-camera-checklist) · [8 simulator screenshots](replay/v133-display-observations.md)

**Group 4 used the larger channel. The worker selected the fifth handle from the record and released that record after dispatch.**

### Which channel carries the alternate event?

The 28-byte record stores the group at offset 4 and the event number at offset 24. Only group 3 chose the channel with capacity 16. Groups 0 and 4 shared the channel with capacity 256.

The worker used the group to choose a handle, passed the original event and record to the dispatcher, then returned the record to the common pool. Event 2 in group 4 arrived on the fifth handle. The test compares the handle and event separately so that event 2 in another group cannot count as alternate delivery.

### V133 validation

Each pass verified 64 menu starts. Each pass verified 960 constructed records and releases across both channels. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v133-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v133-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v133-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v133-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_dispatch.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V133 camera checklist

- [x] Follow events 0 through 4 in groups 0, 3 and 4.
- [x] Verify all seven record words, dispatcher arguments and the pool release.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check the queue wrapper and ownership when a send succeeds or fails.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V132 Alternate USB table registration

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v132-camera-checklist) · [8 simulator screenshots](replay/v132-display-observations.md)

**The fifth table registers five events and one state. The packet pool appears only after all five tables accept their initial selection.**

### What becomes available at startup?

The two channel requests use capacities 256 and 16. The five tables request 13, 11, 9, 8 and 5 events respectively. The final descriptor points at the alternate table. Each receives initial selection 0.

| Last operation | Return | Pool request |
| --- | ---: | --- |
| Creation failed | 5 | None |
| Selection failed | 1 | None |
| Both succeeded | 0 | 256 records of 28 bytes |

The creation result is stored before the error test. The selection failure therefore leaves a valid-looking handle even though the pool has yet to be created.

### V132 validation

Each pass verified 64 menu starts. Each pass exercised 64 successful starts and 128 controlled initialization failures. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v132-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v132-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v132-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v132-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_route.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V132 camera checklist

- [x] Reconstruct both channel requests and the five table registrations.
- [x] Distinguish final creation failure from final state selection failure.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the pool record into the worker and identify which channel handles group 4.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V131 Alternate USB state edges

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v131-camera-checklist) · [8 simulator screenshots](replay/v131-display-observations.md)

**Two entries set and clear the alternate state. Only a change invokes the registered listener.**

### Which callback runs?

The first two entries in the five-row table select the alternate set and clear handlers. Registration immediately sends the current state and context. The test then drives set, set, clear, clear, set, clear from each starting level.

Starting at 0 produced four changes. Starting at 1 produced three. Every table call returned the same fifth handle, including the duplicate inputs. This separates the state edge from the third entry that invokes the message 11 path.

### V131 validation

Each pass verified 64 menu starts. Both initial levels were exercised with 768 total event deliveries and 128 immediate callbacks. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v131-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v131-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v131-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v131-test ROM="$ROM"
python3 -B phase4/test_startup_usb_alt_table.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V131 camera checklist

- [x] Replay both alternate state edges and their duplicates.
- [x] Compare the immediate registration value with subsequent deliveries.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check how the fifth event table and its initial state are created.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V130 USB selector and independent recovery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v130-camera-checklist) · [8 simulator screenshots](replay/v130-display-observations.md)

**The selected client completed enable while the original setup caller stayed suspended. Only the explicit resume control produced the additional open.**

### What can progress while setup is suspended?

A late registration produced packets 3 and 2. The selector and mode were both zero. Rerunning the V110 comparison with those fields untouched reached the missing client handle report (0x52C) before any enable wait.

V130 called the firmware setter with 2 before delivering those packets. The mode remained zero. Opening the client then consumed the pending setup signal and published mode 2. Command 22 ran and left one replacement signal.

The client was enabled, yet the original caller and channel poster remained suspended after both wake requests and all four timer advances. The sender stayed off its ready queue and the scheduler selected idle. Explicitly resuming the sender produced the additional open. Client activity and a pending signal are therefore insufficient evidence of recovery.

### Findings across V111–V130

| Question | Evidence | Remaining uncertainty |
| --- | --- | --- |
| Can the selector change without another setup call? | A pending client close can select 2. A retained active driver skips 22. A full 2 → 1 → 2 cycle clears activity and posts 22 again. | Whether the required reply and alternate event occur in that order on a cold start. |
| Who consumes the signal? | In the delayed registration replay, the first enable took the setup signal. A second open skipped the wait. Command 27 took the enable signal while 27 was still queued. | Which wait takes the replacement signal from 27 when the client processes the next close. |
| Does USB progress release setup? | Direct enable and selected client enable both completed. Both tests needed explicit resume to continue setup. | A real independent resume, watchdog or reset source remains unverified. |

The delayed-registration schedule in V126–V128 includes explicit resume **before** the client opens. V129–V130 delay that control until **after** the recovery checks. The two sets of results answer different questions. Neither establishes automatic recovery.

### Recovery checks

Five earlier controls reproduced their V110 output byte for byte.

| Control | Observation |
| --- | --- |
| Delayed registration | Two starts with the client running before the caller returned and two with the client running after explicit resume reproduced the different enable paths. |
| Diagnostic dispatch | Both diagnostic states reached the 50 ms sleep boundary. |
| Supervision | 20 suspensions and 9,180 simulated timer interrupts produced no startup progress. |
| Resume | Four supplied resumes reached the next post. |
| Reset | 20 reboot requests, 20 task exceptions, 20 interrupt exceptions and eight registered controls replayed. The requests and exceptions were inputs. |

The 20 rounds cover 1,280 menu starts and 20 worker starts per pass. Three matching passes give 3,900 starts across this series. These totals exclude the earlier controls. The Prism suite passed 20 local tests and the separate offline import test.

### Camera decision

**Keep camera testing on hold.** The tracker moved from 167 of 207 to 187 of 227. All 20 new checks are complete. The same 40 items remain open, including eight in the platform phase. The V7b incident and an independent recovery review remain prerequisites. No camera package changed.

### V111–V130 screenshot index

Each link opens the eight simulator captures for that round. Identical pixels reflect the fixed menu inputs. The queue and task assertions are in the tests.

| Gallery | Test focus |
| --- | --- |
| [V111](replay/v111-display-observations.md) | USB selector and mode releases |
| [V112](replay/v112-display-observations.md) | USB selector publication and cleanup |
| [V113](replay/v113-display-observations.md) | USB client close and direct selector update |
| [V114](replay/v114-display-observations.md) | USB callback teardown before reopen |
| [V115](replay/v115-display-observations.md) | USB driver retention across client reopen |
| [V116](replay/v116-display-observations.md) | USB enable after a failed post or wait |
| [V117](replay/v117-display-observations.md) | USB command 22 worker and completion |
| [V118](replay/v118-display-observations.md) | USB notice order during command 22 |
| [V119](replay/v119-display-observations.md) | USB reply timing at the enable return |
| [V120](replay/v120-display-observations.md) | USB scan reply through command 27 |
| [V121](replay/v121-display-observations.md) | USB stop on the switch to selector 1 |
| [V122](replay/v122-display-observations.md) | USB alternate driver open source |
| [V123](replay/v123-display-observations.md) | USB alternate callback and message selection |
| [V124](replay/v124-display-observations.md) | USB return request from command 26 |
| [V125](replay/v125-display-observations.md) | USB selector round trip and second enable |
| [V126](replay/v126-display-observations.md) | USB command 22 completion after setup reuse |
| [V127](replay/v127-display-observations.md) | USB notice with a pending enable signal |
| [V128](replay/v128-display-observations.md) | USB command 27 takes the enable signal |
| [V129](replay/v129-display-observations.md) | USB enable and wake while setup stays suspended |
| [V130](replay/v130-display-observations.md) | USB selector and independent recovery |

### V130 validation

Each pass verified 64 menu starts and 4 worker starts. The four worker starts each left one unclaimed signal and two suspended tasks until the resume control. The 64 menu starts separately exercised 128 complete selector cycles. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v130-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v130-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v130-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v130-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_recovery.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V130 camera checklist

- [x] Compare a client on selector 2 with the direct enable and unset selector controls.
- [x] Separate client progress from setup recovery across wake calls, timer advances and explicit resume.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the source and timing of the alternate event, the duplicate client release and the pending command 27 signal at the next stop.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V129 USB enable and wake while setup stays suspended

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v129-camera-checklist) · [8 simulator screenshots](replay/v129-display-observations.md)

**The isolated enable completed and both tasks recorded a wake. The original sender stayed suspended until the explicit resume control.**

### Does a new completion recover setup?

After the immediate timeout, the late setup worker left one signal. The client selector was still zero. A direct call to enable posted 22, took that signal and let its worker replenish the count. This separates USB completion from the client selection decision.

Wake calls for the sender and channel poster changed each wake credit from 0 to 1. After successive timer advances of 1, 10,000, 15,000 and 180,000, both task states remained 2. The scheduler selected idle, the manager lock remained held and no setup continuation ran. The explicit resume then reached the known caller return sequence.

### V129 validation

Each pass verified 64 menu starts and 4 worker starts. Each of four worker starts exercised two task wakes and four further timer advances. All four continued on the explicit resume control. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v129-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v129-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v129-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v129-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_idle.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V129 camera checklist

- [x] Hold the setup caller suspended during a direct enable comparison.
- [x] Check completion, task state, wake credits, timers and the manager lock before explicit resume.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Supply selector 2 through the setter and see whether a real client open changes recovery.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V128 USB command 27 takes the enable signal

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v128-camera-checklist) · [8 simulator screenshots](replay/v128-display-observations.md)

**The duplicate open made no additional wait. Message 10 then led to a command 27 wait that consumed the pending enable signal before 27 ran.**

### Follow the signal across two commands

The second open received a separate 84-byte allocation. The client published the new pointer. Both objects still had their template marker at this observation point. USB was active, so the second open made no new wait.

| Client action | Available signal consumed | Driver packet still queued |
| --- | --- | --- |
| First open | Setup | 22 |
| Second open | None | None |
| Message 10 | Enable | 27 |

The client posted close 3 while 27 remained queued. The worker then took 27, ran the pin-high shutdown sequence and left another signal. A count of 1 at the end conceals a change in which operation produced it.

### V128 validation

Each pass verified 64 menu starts and 4 worker starts. All four scheduler starts saw two waits with one available signal each. The second wait returned while command 27 was queued. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v128-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v128-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v128-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v128-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_next.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V128 camera checklist

- [x] Consume the remaining client messages in their recorded order.
- [x] Use distinct object allocations and follow the command 27 wait through its worker completion.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Keep the setup caller suspended during an isolated enable and test task wakes and timer progress.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V127 USB notice with a pending enable signal

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v127-camera-checklist) · [8 simulator screenshots](replay/v127-display-observations.md)

**Command 21 forwarded message 10 behind a duplicate open while the command 22 signal stayed pending.**

### Can the notice consume completion?

The final sample requested command 21. On return from the command 22 worker the queue contained one entry, the third ring slot pointed to the notice and the semaphore count was 1. The next turn released 21 and processed a type 1 reply through the installed USB callback.

The client packet history became 3, 2, 2, 10. The first two packets had already been consumed. The reply counter rose to 1, the driver queue emptied and the completion count stayed at 1. The next client packet to run is the second open.

### V127 validation

Each pass verified 64 menu starts and 4 worker starts. All four worker starts gave one enable signal and delivered message 10 with that signal still available. The menu controls replayed both shutdown pin levels. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v127-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v127-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v127-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v127-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_handoff.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V127 camera checklist

- [x] Run the scan-generated notice behind the enable worker.
- [x] Check the driver queue, client packet order and signal after both worker turns.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Consume the duplicate open before message 10 and identify the next wait on the handle.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V126 USB command 22 completion after setup reuse

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v126-camera-checklist) · [8 simulator screenshots](replay/v126-display-observations.md)

**After enable took the late setup signal the worker processed 22 and left a new signal on the same semaphore.**

### Which operation owns the remaining signal?

The setup wait expired and the sender suspended. After late setup completion, registration supplied close 3 followed by open 2. The explicit resume control allowed the sender to publish selector 2 and queue another open. The replay consumed the first two client packets and then ran the USB worker.

| Checkpoint | USB queue | Completion count |
| --- | --- | ---: |
| Before the enable wait | 22 | 1 from setup |
| After the wait | 22 | 0 |
| After the driver turn | Empty | 1 from enable |

The worker released 22, scanned registers, requested interrupt registration and gave the handle once. The test intercepted the device services and let the semaphore code update the count. The second open was still on the client queue.

### V126 validation

Each pass verified 64 menu starts and 4 worker starts. The four scheduler starts each took a setup signal and left one unclaimed enable signal. Menu starts separately covered the notice timing controls. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v126-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v126-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v126-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v126-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_credit.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V126 camera checklist

- [x] Run the queued enable with the scheduler and queue implementation.
- [x] Verify a zero count before dispatch, release of 22 and a single give to the shared handle.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Dispatch a pending notice after 22 and see whether it consumes the signal.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V125 USB selector round trip and second enable

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v125-camera-checklist) · [8 simulator screenshots](replay/v125-display-observations.md)

**The client reached selector 2 again through a posted close and open. It issued a new command 22 because stopping USB had cleared its active word.**

### Why this reopen posts again

The earlier USB close stopped the driver through command 23. After the alternate sample returned 2, the state callback supplied close 3. Consuming that close retired the alternate object, set selector 2 and posted open 2. At this point the table still held USB state 2 and the USB active word was zero.

The open reconstructed the object and reinstalled the USB callbacks. Both schedules then issued a new 22. Running the worker before or after a supplied wait success left the same visible client state. That state alone cannot tell which completion was consumed.

The direct transition in V115 retained activity and skipped the send. This longer route explains how another wait becomes reachable.

### V125 validation

Each pass verified 64 menu starts. Each pass verified 128 round trips with 128 second enable packets. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v125-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v125-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v125-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v125-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_duplicate.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V125 camera checklist

- [x] Complete the route from USB to the alternate driver and back.
- [x] Check the second command 22 post with the worker before or after the supplied wait success.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Use the queue and semaphore implementation to follow the second signal after a late setup return.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V124 USB return request from command 26

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v124-camera-checklist) · [8 simulator screenshots](replay/v124-display-observations.md)

**Status 2 caused the alternate state callback to queue close 3. Status 1 led to command 27 and kept the alternate client.**

### What moves the selector back?

The alternate event finishes and releases handle 101 before the client processes its message. The worker takes command 26, reads the supplied status and signals the driver handle. The client reads that status and calls its object service with handle 96.

| Status | Follow-up | Pending flag and target | Selector |
| ---: | --- | --- | ---: |
| 1 | Command 27, no close packet | 0 and 1 | 1 |
| 2 | Alternate state 0, callback posts 3 | 1 and 2 | 1 |

The state callback runs while the client is handling message 11. The client records target 2 after that call. It has yet to consume the posted close.

### V124 validation

Each pass verified 64 menu starts. Each pass checked 128 samples including 64 pending switches and 64 command 27 waits. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v124-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v124-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v124-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v124-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_pending.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V124 camera checklist

- [x] Carry an actual alternate event through message 11 and command 26.
- [x] Verify the pending target separately from the current selector after both results.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Consume close 3 and follow the new open through the next command 22.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V123 USB alternate callback and message selection

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v123-camera-checklist) · [8 simulator screenshots](replay/v123-display-observations.md)

**The alternate open installed the type 1 callback. Invoking it with the carried count of 1 posted client message 11.**

### A sender for message 11

The selector now comes from the preceding client close. The open takes its handle from the alternate driver. The two callbacks formerly installed on USB appear at the alternate slots at A8C4 and A858. Enabling the alternate driver uses handle 102, while the event enters through handle 101.

| Counter before event | Packet | Counter after event |
| ---: | ---: | ---: |
| 1 from the USB reply | 11 | 1 |
| 2 supplied | 11 | 2 |
| 3 supplied | 4 | 3 |

This supplies a route to message 11 with the callback installed by the selected driver and without a manual selector change at delivery.

### V123 validation

Each pass verified 64 menu starts. Each pass checked 192 opens, 128 message 11 posts and 64 message 4 posts. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v123-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v123-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v123-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v123-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_sender.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V123 camera checklist

- [x] Consume the open produced by alternate initialization.
- [x] Check alternate callback ownership and compare counts 1, 2 and 3.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Complete the alternate event and feed message 11 into command 26 with both status results.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V122 USB alternate driver open source

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v122-camera-checklist) · [8 simulator screenshots](replay/v122-display-observations.md)

**Alternate initialization set its state to 1 and invoked the registered client callback. It posted an open in both first and repeated initialization.**

### Who queues the next open?

The registration replay installs the state callback. The close from command 27 leads to command 23, USB callback retirement and selector 1. This time the test enters alternate initialization. A first call creates two handles and obtains client handle 42. A warm call reuses those resources.

In both cases the state producer writes 1 and calls through the slot at alternate offset 48. The callback posts client message 2. At the next receive boundary the old client pointer is zero and both USB callbacks are back at their defaults. This identifies a source for the next open after the switch.

### V122 validation

Each pass verified 64 menu starts. Each pass verified 64 first initializations and 64 repeated initializations with 128 new opens. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v122-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v122-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v122-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v122-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_reopen.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V122 camera checklist

- [x] Follow the alternate driver through its state callback.
- [x] Check that the old object is retired and the next open is present on the queue.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Consume the alternate open and exercise the installed callback without writing the selector by hand.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V121 USB stop on the switch to selector 1

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v121-camera-checklist) · [8 simulator screenshots](replay/v121-display-observations.md)

**An active driver posted command 23 before the client changed the selector from 2 to 1. The inactive comparison skipped that wait.**

### Stop adds another user of the handle

The reply and command 27 supplied the client close. With the driver active, the client cleared activity and queued command 23. At the wait the selector was still 2. The worker set its stop word, called the service with argument 49 and signaled handle 71. Only after the wait and cleanup did the client select 1.

With activity forced to zero there was no post or wait for 23. In both cases the selector, mode, USB state and alternate state finished at 1, 1, 0 and 2. Command 23 uses a different signal entry from 22 while passing the same handle.

### V121 validation

Each pass verified 64 menu starts. Each pass checked 128 selector changes and 64 command 23 completions. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v121-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v121-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v121-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v121-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_close.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V121 camera checklist

- [x] Carry the generated close to the driver stop and selector write.
- [x] Check when activity clears and which handle the stop worker signals.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow alternate initialization through the registered state callback and look for an open packet.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V120 USB scan reply through command 27

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v120-camera-checklist) · [8 simulator screenshots](replay/v120-display-observations.md)

**The reply that reached the enabled client led to command 27 and a new close packet with target 1 at both pin levels.**

### From one queue to the other

The scan generated command 21, the reply handler queued client message 10 and the client copied that packet before release. Its next driver post contained 27. With the pin low the worker skipped the register sequence. With the pin high it saw the second sample reach 0x4000 and issued the five expected writes.

Both paths gave handle 71. The client returned from the wait and posted packet 3 with the pending flag and target both at 1. The driver status sentinel remained 7. The close request is observable before any consumer changes the selector.

### V120 validation

Each pass verified 64 menu starts. Each pass followed 128 replies through command 27 to a queued client close. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v120-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v120-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v120-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v120-test ROM="$ROM"
python3 -B phase4/test_startup_usb_scan_consume.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V120 camera checklist

- [x] Carry message 10 into the command 27 worker.
- [x] Check both pin paths and use the posted close packet as evidence of the next request.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Consume message 3 and check the selector before and after driver stop.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V119 USB reply timing at the enable return

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v119-camera-checklist) · [8 simulator screenshots](replay/v119-display-observations.md)

**Only a reply still present after the client returned from enable reached its queue as message 10.**

### Which event opens the client gate?

Both schedules start with the command 22 worker requesting a notice and giving the enable signal. In one schedule the worker takes that notice before the waiting client runs again. In the other the client runs first.

| Register 24 at dispatch | Before enable returns | After enable returns |
| --- | --- | --- |
| Clear | No reply | No reply |
| Bit 0x2000 set, type 1 | Log only, count 0 | Client packet 10, count 1 |

The gate at client offset 36 changed from 0 to 1 on the return path. Even a completed scan and a valid callback address were insufficient while the gate was zero. The driver status sentinel stayed 7.

### V119 validation

Each pass verified 64 menu starts. Each pass consumed 256 notices. The 128 retained replies led to 64 client posts. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v119-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v119-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v119-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v119-test ROM="$ROM"
python3 -B phase4/test_startup_usb_scan_reply.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V119 camera checklist

- [x] Deliver the scan notice before and after the client wait.
- [x] Check the client gate and packet contents with a retained or withdrawn reply.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Consume the generated message 10 and follow command 27 to the next client packet.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V118 USB notice order during command 22

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v118-camera-checklist) · [8 simulator screenshots](replay/v118-display-observations.md)

**The final reply bit caused a command 21 post before interrupt registration. A failed notice send still allowed the enable completion.**

### Two packets and one give

The dispatcher released the 12-byte command 22 packet before the scan. The replay returned that address for the next allocation and verified a new packet with command 21. Both initial samples led to this send when the separate final sample had bit 0x2000 set.

| Notice send | Next actions |
| --- | --- |
| Accepted | Register interrupt 170 and give handle 71 |
| Rejected | Log 6, free notice, register interrupt 170 and give handle 71 |

The worker gave the enable signal before any scheduled execution of command 21. A successful wait therefore cannot stand in for a delivered reply.

### V118 validation

Each pass verified 64 menu starts. Each pass checked 256 notice attempts and 256 enable signals including 128 failed sends. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v118-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v118-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v118-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v118-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_order.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V118 camera checklist

- [x] Follow the second sample into the queued notification.
- [x] Check packet reuse and the order of the send, release, registration and completion.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Dispatch the actual notice on both sides of the client enable return.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V117 USB command 22 worker and completion

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v117-camera-checklist) · [8 simulator screenshots](replay/v117-display-observations.md)

**Command 22 read register 24 twice. With the final bit clear the worker called the registration service and gave the driver signal even on a nonzero registration result.**

### Which read decides?

The client stopped just before the wait. The worker took its packet, released it and wrote 8 to register 10 and 0x2001 to register 8. The test checked all 31 reads from 0 through 30 and a separate read of register 24.

With the last bit clear, neither value of bit 0x2000 during the sweep produced a notice. The worker requested interrupt 170 with the observed handler, then gave handle 71 for registration returns 0 and 1. The configuration words ended at 0x12 and 60. The status sentinel remained 7 throughout the comparison.

### V117 validation

Each pass verified 64 menu starts. Each pass compared 256 scans including 128 nonzero registration results. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v117-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v117-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v117-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v117-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_scan.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V117 camera checklist

- [x] Dispatch the enable packet from the published client.
- [x] Verify the configuration words, complete register scan and registration before the signal.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Set the final reply bit and check the order of the notice and enable completion.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V116 USB enable after a failed post or wait

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v116-camera-checklist) · [8 simulator screenshots](replay/v116-display-observations.md)

**Enable marked the driver active before posting 22. A second call skipped the post in all four service outcomes.**

### When does a retry send again?

| First send | First wait | Observed before the second call |
| --- | --- | --- |
| Accepted | Success | Active word set |
| Accepted | Timeout | Report 0x166, active word set |
| Rejected | Success | Log 6 and release packet, active word set |
| Rejected | Timeout | Release packet, report 0x166, active word set |

Even the rejected post reached the wait on handle 71. The second entry logged once and returned in all four cases. That outcome rules out an automatic retry from a second enable alone while this word stays set. The successful wait after rejection is a control for a pre-existing signal.

### V116 validation

Each pass verified 64 menu starts. Each pass exercised 256 pairs of calls including 128 rejected sends and 128 wait timeouts. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v116-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v116-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v116-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v116-test ROM="$ROM"
python3 -B phase4/test_startup_usb_enable_post.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V116 camera checklist

- [x] Compare rejected posts and failed waits with a second enable call.
- [x] Check active state, packet release, wait and diagnostic order.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the accepted 22 into the worker and identify the signal after registration.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V115 USB driver retention across client reopen

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v115-camera-checklist) · [8 simulator screenshots](replay/v115-display-observations.md)

**The reconstructed client skipped command 22 when the driver stayed active. Clearing the active word before the same reopen added a post and wait.**

### Does every open take a completion?

The switch to driver 2 dropped the alternate state. The selector stayed at 2, mode was zero and the USB active word at A954 was 1. The replay reads the posted client packet and copies the template into a different allocation. Both callback slots point to their installed targets again.

| Active word at reopen | Driver action | Mode on return |
| --- | --- | ---: |
| Retained at 1 | Skip send and wait | 2 |
| Changed to 0 by the test | Post 22 and wait with argument 10,000 | 2 |

Both cases left the old object overwritten. The final mode does not reveal whether this particular open consumed a signal. The active word before enable distinguishes the paths.

### V115 validation

Each pass verified 64 menu starts. Each pass built 128 new clients. Exactly 64 of the reopens issued command 22. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v115-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v115-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v115-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v115-test ROM="$ROM"
python3 -B phase4/test_startup_usb_selector_switch.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V115 camera checklist

- [x] Rebuild the client using the posted open and a fresh allocation.
- [x] Compare driver activity and mode across the two enable decisions.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check enable after a rejected command 22 post or a failed wait, including a second call.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V114 USB callback teardown before reopen

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v114-camera-checklist) · [8 simulator screenshots](replay/v114-display-observations.md)

**All three closes restored the default callbacks before releasing the object. The queued reopen reached construction after both old buffers had been overwritten.**

### What survives teardown?

This extends V113 through both close functions. The replay checks the marker and callback slots at the release service, then overwrites all 84 object bytes. The client clears its object pointer, releases the event handle and returns to receive.

| Close type | Client gate | Next packet |
| --- | ---: | --- |
| Ordinary | 0 | None |
| Switch to 1 | 1 | None |
| Switch to 2 | 1 | Open |

The last case reads the actual posted packet and overwrites its buffer at release. The local copy still takes the constructor branch. That branch has no dependency on the old marker. The next test follows whether enable has to wait again.

### V114 validation

Each pass verified 64 menu starts. There were 192 object releases and 64 queued opens. The test checked the marker and callback pairs at release. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v114-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v114-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v114-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v114-test ROM="$ROM"
python3 -B phase4/test_startup_usb_selector_client.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V114 camera checklist

- [x] Run teardown through object release and consume the queued reopen.
- [x] Check object marker, callback slots and client flags at each release.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Build a fresh object from the queued open and check if the retained USB state requires another command 22.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V113 USB client close and direct selector update

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v113-camera-checklist) · [8 simulator screenshots](replay/v113-display-observations.md)

**A marked client closing with a pending switch to driver 2 wrote selector 2 and posted another open. The current mode remained zero.**

### Can the client select USB without another setup return?

With an existing marked object the client receives message 3. The test sets both driver states to 2 and varies the pending switch and target fields at 9FC4 and 9FC8. A write observer distinguishes storing 2 again from leaving the selector untouched.

| Pending switch | Selector write | Mode after close | Follow-up |
| --- | --- | ---: | --- |
| None | None | 0 | Release both |
| Target 1 | 1 | 1 | Activate alternate |
| Target 2 | 2 | 0 | Post client message 2 |

The third row is an independent writer in this client path. It requires a valid object and a pending switch. V101 showed that an initial message 3 without an object went back to receive. Here message 2 is a client open, distinct from USB30Drv command 2.

### V113 validation

Each pass verified 64 menu starts. The replay followed 192 closes, including 64 calls to the direct setter with argument 2. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v113-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v113-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v113-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v113-test ROM="$ROM"
python3 -B phase4/test_startup_usb_selector_restore.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V113 camera checklist

- [x] Identify the client branch that writes selector 2 outside setup.
- [x] Compare ordinary close and both requested switch directions.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Execute the object teardown and verify the callback slots and queued reopen packet.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V112 USB selector publication and cleanup

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v112-camera-checklist) · [8 simulator screenshots](replay/v112-display-observations.md)

**Both setup wrappers selected 2 only after reading status 2 with the gate enabled. Manager cleanup cleared the mode and retained that selection.**

### When is a selection published?

The supplied setup service returns success. The wrapper then reads the real driver status field. Both wrappers see mode and selector zero initially, with the alternate driver already prepared.

| Gate and result | FE310EFA | FE310F3C |
| --- | --- | --- |
| Disabled | Write 1 twice through fallback | Write 1 then report |
| Enabled, status 1 | Write 1 twice through fallback | Write 1 then report |
| Enabled, status 2 | Write 2 and log | Write 2 and log |

The status read comes after the setup call. A caller still inside its report has yet to make that read. Cleanup at FE310F88 released the enabled services and cleared the mode. The selector and both state fields retained their values across the simulated service returns.

### V112 validation

Each pass verified 64 menu starts. Each pass compared 384 setup decisions and 384 cleanup calls, including the exact selector write order. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v112-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v112-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v112-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v112-test ROM="$ROM"
python3 -B phase4/test_startup_usb_selector_choice.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V112 camera checklist

- [x] Check setup return ordering and the manager cleanup stores.
- [x] Compare the fallback and reporting paths for a disabled gate and status 1.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the client close branch that calls the selector setter directly.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V111 USB selector and mode releases

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v111-camera-checklist) · [8 simulator screenshots](replay/v111-display-observations.md)

**The release paths cleared the published mode but retained the selector. A separate setter wrote the selector alone.**

### Which word changed?

The client asks for the selector at 52F0. The adjacent word at 52F4 records the published mode. The driver states are at 52F8 and 52FC. The test starts with mode 2, USB state 2 and alternate state 1. It repeats the releases with selectors 0, 1 and 2.

| Operation | Selector | Mode | USB | Alternate |
| --- | --- | ---: | ---: | ---: |
| Drop alternate | Retained | 0 | 2 | 0 |
| Drop USB | Retained | 0 | 0 | 1 |
| Release both | Retained | 0 | 0 | 0 |

The setter at FE311624 wrote exactly four bytes at 52F0 even when storing the existing value. The getter returned that value. A zero mode alone therefore cannot tell us which driver the next client lookup will choose.

### V111 validation

Each pass verified 64 menu starts. The replay checked 192 setter calls and 576 releases with a write observer on all four words. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v111-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v111-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v111-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v111-test ROM="$ROM"
python3 -B phase4/test_startup_usb_selector_store.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V111 camera checklist

- [x] Separate USB selector stores from current mode and driver state changes.
- [x] Observe each write while dropping one driver or releasing both.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Compare the two setup wrappers and the manager cleanup path for each gate and status outcome.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V110 USB completion reuse and startup recovery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v110-camera-checklist) · [8 simulator screenshots](replay/v110-display-observations.md)

**Cold startup did not reproduce signal reuse. With delayed registration, command 22 took the pending signal only after explicit resume. In separate controls, commands 26 and 27 each left another signal without waking the original caller.**

### Does the startup sequence itself reuse the signal?

The uninterrupted V106 start produced two close packets. In V109, leaving the state callbacks installed across the 15-second timeout produced no new client packet until explicit resume. The driver completed at 20,040 ms of requested sleep, leaving a signal available while the setup caller remained suspended.

This round also delays registration until after the driver signals. The alternate state is zero and the setup driver state is now 1. The callbacks build client packets 3 and 2. The test hands the actual packet bytes to the client receive boundary in order. It supplies the driver resource handle from V106 and leaves the selector under firmware control.

| When the client handles the initial pair | Selector | Client result | Available signals |
| --- | ---: | --- | ---: |
| Caller still suspended | 0 | No driver handle selected. Constructor reaches report 0x52C. | 1 |
| After explicit resume | 2 | Publishes the object, sends command 22 and returns from its wait with 22 still queued. | 0 |

These are separate runs. In the first, the client observation stops at the report. In the second, the explicit resume also posts another message 2. Only the first two packets are consumed. The selector changes when the caller returns through FE310F14–FE310F1E. The wait for command 22 takes the signal with argument 10,000, before either of the later client waits studied in V100.

**Conclusion.** Registration timing alone was insufficient to reproduce reuse while the caller was suspended. A different source of selector state or an independently active client would change the conditions. Neither was observed in this cold startup sequence.

### What happens when commands 26 and 27 finally run?

The V100 controls supply an existing object, client state and either message 11 or 10. These are separate from the cold registration checks. In both cases the client took the pending setup signal while its own driver command was still queued. V110 resumes the driver worker and follows the queue, release and semaphore operations.

| Driver command | Worker input | After worker dispatch | Original caller |
| --- | --- | --- | --- |
| 26 | Valid status 2 | Queue empty, one available signal | Suspended |
| 27 | Direct input high, ready on second read | Queue empty, one available signal | Suspended |

The completion count therefore went from 1 to 0 to 1 in each run. Timer steps of 1, 10,000, 15,000 and 180,000 ms and scheduler checks left the task suspended without a timer. Only the explicit resume control reached the caller continuation. A pending signal and an empty queue cannot establish that the original caller continued.

### Independent recovery checks

Four earlier regression runs reproduced their saved results. The supervision replay followed 20 suspended cases through 9,180 simulated timer interrupts without startup progress. The reset replay covered 20 supplied reboot requests, 20 task exceptions, 20 interrupt exceptions and eight registered controls. The FileMgr replay reached the next post in four explicit resume controls. The diagnostic dispatch test again checked two states at the 50 ms sleep.

These checks exercise separate paths. They establish neither a reset request from the stalled USB caller nor a physical watchdog deadline. The V100 four-case client wait regression also reproduced its earlier log.

### V101–V110 screenshot index

Each gallery contains eight simulator captures with the same menu inputs. The state observations come from the replay assertions. The screenshots check that the menu still renders identically.

| Gallery | Investigation |
| --- | --- |
| [V101](replay/v101-display-observations.md) | Object check before messages 10 and 11 |
| [V102](replay/v102-display-observations.md) | Object publication during open |
| [V103](replay/v103-display-observations.md) | Command 22 and the first enable wait |
| [V104](replay/v104-display-observations.md) | Both immediate state callbacks |
| [V105](replay/v105-display-observations.md) | Status update and caller continuation |
| [V106](replay/v106-display-observations.md) | Cold initialization order |
| [V107](replay/v107-display-observations.md) | Command 26 and the status decision |
| [V108](replay/v108-display-observations.md) | Command 27 and the close request |
| [V109](replay/v109-display-observations.md) | State delivery across timeout |
| [V110](replay/v110-display-observations.md) | Delayed registration and recovery |

### Camera decision

Across V101–V110, the tracker went from 157 of 197 to 167 of 207. The 40 open items include eight in the platform phase. The added checks narrow the conditions for reuse. They do not establish normal camera timing or a recovery mechanism. Camera testing remains on hold.

### V110 validation

Each pass verified 64 menu starts and 12 worker starts. The main replay checked eight worker starts after the V108 menu controls. The companion replay added four delayed registration starts across two heap choices. Across the ten rounds the three passes covered 1,920 menu starts and 48 worker starts. All 21 Prism workflow tests passed including the separate synthetic import. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v110-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v110-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v110-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v110-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_recovery.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_usb_delayed_client.py build/prism-v33 "$ROM"
```

### V110 camera checklist

- [x] Follow delayed registration and both queued commands through their actual waits and completions.
- [x] Check whether any tested client dispatch or driver completion resumes the suspended setup caller.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace selector changes from other tasks during the wait, then follow command 22 through its scan and check which waiter takes its completion.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V109 USB state delivery across a suspended caller

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v109-camera-checklist) · [8 simulator screenshots](replay/v109-display-observations.md)

**With both callbacks installed before timeout, the two initial close packets were the only client posts until explicit resume. The late completion stayed pending.**

### Does a late completion start the client on its own?

The V91 test supplied a return at the state dispatch service. This round executes the dispatch function and the V104 callback instead. It installs both callbacks after the driver request has been queued and before running setup work. Both state words initially read zero.

| Point | Client packets in post order | Available signals |
| --- | --- | ---: |
| Registration | 3, 3 | 0 |
| Immediate dispatch at 15,000 ms | 3, 3 | 0 |
| Setup complete at 20,040 ms | 3, 3 | 1 |
| After DMA work, four channel posts and timer checks | 3, 3 | 1 |
| After explicit resume | 3, 3, 2 | 1 |

The two initial packets came from registration. The table counts available signals. During registration the sender was still waiting on the semaphore. With the caller suspended, the driver state changed to 1 and the completion count rose, but the state dispatch function had no calls. Timer steps of 1,000, 15,000 and 180,000 ms left the same result. The explicit resume reached the dispatch function once and produced message 2. The client still has to process that packet.

This schedule offers no automatic open from the late completion. Registration after the state change is a separate case because registration immediately invokes both callbacks.

### V109 validation

Each pass verified 64 menu starts and 4 worker starts. Each pass also checked the cold registration controls from V106. Four worker starts followed the actual timeout, scheduler and callback paths. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v109-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v109-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v109-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v109-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_sequence.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V109 camera checklist

- [x] Keep both startup callbacks installed while the caller times out and setup finishes.
- [x] Compare the observed client posts and completion count before and after explicit resume.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Finish the two queued driver commands and compare delayed client registration before and after the caller publishes the selector.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V108 USB command 27 and the client close request

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v108-camera-checklist) · [8 simulator screenshots](replay/v108-display-observations.md)

**Command 27 signaled on either input level. A successful client wait led to message 3 even when the worker ran later. The setup status stayed at 2.**

### Does the worker need to send a request to finish?

Message 10 sent driver command 27 after the open and enable sequence. The worker checked the direct input. When low, it went directly to the completion service. When high, the ready bit appeared on the second supplied read. The worker acknowledged it and wrote operation 16 followed by three zero arguments. Both paths used the same completion handle.

| Worker timing | Client action | Driver status after completion |
| --- | --- | ---: |
| Before wait returns | Store state 1 and post message 3 | 2 |
| After client posts | Store state 1 and post message 3 | 2 |

Both timings were checked with each input level. The client queued its own close request as soon as the wait returned successfully. The observed completion does not establish whether the peer processed the request or whether the original caller became runnable.

### V108 validation

Each pass verified 64 menu starts. Each pass checked 256 driver completions and 256 close requests across four combinations. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v108-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v108-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v108-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v108-test ROM="$ROM"
python3 -B phase4/test_startup_usb_driver_close.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V108 camera checklist

- [x] Follow command 27 through dispatch, register operations and signal delivery.
- [x] Check the client close request on both input levels and in both execution orders.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Keep both state callbacks installed across a live setup timeout and compare the first open against explicit resume.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V107 USB command 26 and client status timing

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v107-camera-checklist) · [8 simulator screenshots](replay/v107-display-observations.md)

**When command 26 ran first, the client saw status 1 and sent command 27. When the wait returned early, the client used the previous status 2 and kept that decision after the update.**

### What does the client read when the wait returns?

After the V103 open and enable sequence, the client receives message 11. The driver wrapper sends command 26. The replay pauses at the wait with the previous status set to 2. The worker receives and releases the actual command buffer and eventually samples status 1 in both orders.

| Worker runs | Status at client read | Next action | Client words at 9FC4 and 9FC8 |
| --- | ---: | --- | --- |
| Before wait return | 1 | Send 27 and wait | 0, 1 |
| After client returns to receive | 2 | Call FE310CDA | 1, 2 |

The client reads the shared status after the wait. The later command 26 completion updated the driver word but did not revise the client decision already made. The early return here is supplied to isolate the two branches. The arrival of message 11 after a selector change is still conditional.

### V107 validation

Each pass verified 64 menu starts. Each pass ran command 26 through the worker 128 times, split equally between both schedules. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v107-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v107-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v107-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v107-test ROM="$ROM"
python3 -B phase4/test_startup_usb_driver_cycle.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V107 camera checklist

- [x] Compare command 26 dispatch before and after the client status read.
- [x] Check the next command and the two client state words after a late worker update.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Test command 27 on both input levels and follow the resulting client message.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V106 Cold USB registration from initialized data

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v106-camera-checklist) · [8 simulator screenshots](replay/v106-display-observations.md)

**Both driver states started at zero and remained zero through registration. The two immediate callbacks produced close packets. Neither opened the client.**

### Which V104 row fits an uninterrupted start?

The replay restores the driver and selector fields from the initialized data copied from FEEAA720 to 4000. It clears the client owner block and executes the startup sequence from FE0F0B90 through the return of the client initialization call. It includes both driver constructors.

| Field | Initial value | At client registration |
| --- | ---: | ---: |
| Alternate driver state | 0 | 0 |
| Setup driver state | 0 | 0 |
| Driver active word | 0 | 0 |
| Selector | 0 | 0 |

The setup driver requested a task at priority 25, a lock starting at 1, a completion semaphore starting at 0 and a ten-entry queue. The client task also used priority 25. The driver requested a 1,024-byte pool. With allocation available or unavailable, both registration calls produced message 3. The client consumed both and returned to receive.

This narrows V100. The uninterrupted initialization path has neither the marked object nor an initial completion to reuse. A later status change alone still needs a notification to create the object. Equal task priorities do not determine a physical schedule.

### V106 validation

Each pass verified 64 menu starts. Both allocation paths ran in every menu start. The 128 registrations generated 256 close packets. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v106-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v106-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v106-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v106-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_switch.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V106 camera checklist

- [x] Run both driver initialization paths before registering the client from cold data.
- [x] Check queue creation, the shared semaphore initial count and the two immediate callback packets with and without a driver pool.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow command 26 through the worker and test whether its caller can commit to an earlier status.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V105 USB setup status and the open callback

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v105-camera-checklist) · [8 simulator screenshots](replay/v105-display-observations.md)

**The late status write left both initial packets unchanged. Only the returning caller posted an open for status 2. Status 1 sent driver command 27 instead.**

### Does completing setup automatically open the client?

The two registration callbacks first see zero. The setup caller takes its lock, posts command 24 and receives wait result 9. The replay stops at the report with the return address saved. It runs the real status routine on a separate stack with simulated register samples. Neither status result calls the client in that routine.

| Final status | Driver state after status | After explicit continuation |
| --- | --- | --- |
| 1 | 0 | Send command 27 and wait with argument 15,000 |
| 2 | 1 | Deliver the new state and post client message 2 |

Both paths then release the lock. For status 2, the callback runs between the caller reading the status and releasing the lock. A caller still suspended in the report has yet to reach this instruction. An earlier open, later registration or another notification would need separate evidence.

### V105 validation

Each pass verified 64 menu starts. Each pass followed 128 status writes and 128 explicit continuations split evenly between the two results. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v105-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v105-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v105-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v105-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_source.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V105 camera checklist

- [x] Separate the late status update from the returning setup caller.
- [x] Compare both status words after a timeout report with both callbacks registered.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check both drivers and the actual startup registration order from the initialized data.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V104 Initial USB client packets from both drivers

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v104-camera-checklist) · [8 simulator screenshots](replay/v104-display-observations.md)

**Startup registered the same callback with two drivers. Both called it immediately. Two zero states produced two close packets and no open request.**

### Where does message 2 come from?

The startup service from V92 records priority 25. It creates a pool for ten 36-byte packets, a queue with 16 entries and a task at FE5722A6. It registers one callback first with the alternate driver and then with the setup driver. Each registration calls back with the current driver state. The post checks use separate buffers.

| Alternate state | Setup driver state | Packets in order | First open |
| --- | --- | --- | --- |
| 0 | 0 | 3, 3 | None |
| 0 | 1 | 3, 2 | Second |
| 1 | 0 | 2, 3 | First |
| 1 | 1 | 2, 2 | First |

With no object, message 3 returns to receive. A repeat call to the startup service skipped the already initialized client. It created no second pair of notifications. The matrix shows what the two state words mean to this client. It leaves their actual startup values to be established.

### V104 validation

Each pass verified 64 menu starts. Each pass checked 256 registrations of both callbacks, 512 client packets and 256 repeat calls. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v104-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v104-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v104-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v104-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_queue.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V104 camera checklist

- [x] Trace both immediate callbacks and their startup messages.
- [x] Check the queue, task entry, callback contexts and repeat initialization behavior.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Separate the late status write from the state notification sent by the returning setup caller.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V103 USB enable wait before commands 26 and 27

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v103-camera-checklist) · [8 simulator screenshots](replay/v103-display-observations.md)

**The first enable posted command 22 and waited on the setup handle. An already active driver skipped this earlier wait.**

### Which wait comes first?

Message 2 publishes the object before enabling the driver. With selector 2 and the alternate path idle, the enable routine checks the word at driver offset 8.

| Initial active word | Operation | End of observation |
| --- | --- | --- |
| 0 | Set 1, post 22, wait succeeds | State 2 and client gate open |
| 1 | Skip post and wait | State 2 and client gate open |
| 0 | Set 1, post 22, wait returns 9 | Enter report with state and gate still zero |

The command builder wrote 22 and two zero words. The wait used the same driver field at offset 20 as setup, with argument 10,000. V100 supplied state 2. A newly opened client can therefore have an earlier opportunity to take a pending setup signal. The active case places no such wait between opening and the next client message.

### V103 validation

Each pass verified 64 menu starts. Each pass checked 128 posts of command 22, 64 active skips and 64 timeout reports. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v103-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v103-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v103-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v103-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_start.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V103 camera checklist

- [x] Check command 22 before the two client waits seen in V100.
- [x] Compare success, an active driver and a wait timeout at the report boundary.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace startup registration for both driver state callbacks and record the initial client packets.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V102 USB client object publication

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v102-camera-checklist) · [8 simulator screenshots](replay/v102-display-observations.md)

**Message 2 built and published a marked client object. Both later message types reached dispatch after the enable call returned.**

### How does the object become valid?

The previous test wrote the marker for comparison. Here message 2 enters the constructor and the constructor copies the firmware template into an 84-byte allocation. Both reply callbacks from V98 are installed. The firmware selects the driver client, registers channels 1 and 2 and records three more service handles.

| Point in the open sequence | Object | Client gate at 9FBC |
| --- | --- | --- |
| Before construction | Absent | 0 |
| Before the enable call | Published at 9FB8 and 300E0 with the template marker | 0 |
| On return to receive | Still published | 1 |

In separate replays the next message was 10 or 11. Both passed the same marker check that rejected early deliveries in V101. The interval between publication and enable matters because a callback can see a valid object while the client gate is still clear.

### V102 validation

Each pass verified 64 menu starts. Each pass checked 128 complete successful opens and 128 subsequent message decisions. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v102-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v102-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v102-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v102-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_open.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V102 camera checklist

- [x] Follow client object creation through both reply registrations and publication.
- [x] Check the order of publication and the client enable flag.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the enable call for an inactive and an already active driver, including the timeout branch.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V101 USB client startup object check

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v101-camera-checklist) · [8 simulator screenshots](replay/v101-display-observations.md)

**Client messages 10 and 11 were ignored without a matching object. Message 2 reached the open sequence with no object present.**

### Which packets reach a wait?

V100 supplied a valid client object. Here the client starts at its task entry. The receive helper reads a packet from the supplied queue, copies 36 bytes to its stack and releases the packet to its pool. The test overwrites the released bytes before the client makes its decision.

| Client state | Message 10 | Message 11 |
| --- | --- | --- |
| No object | Log and receive again | Log and receive again |
| Wrong marker at offset 80 | Log and receive again | Log and receive again |
| Matching marker | Reach FE57289E | Reach FE5728C2 |

The rejected packets were already consumed. The client needed another delivery after the object became valid. A separate first message 2 reached FE57233A without a prior object. That is the next startup path to check.

### V101 validation

Each pass verified 64 menu starts. The 448 receives included 256 rejected messages, 128 accepted branches and 64 entries to the open path. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v101-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v101-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v101-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v101-test ROM="$ROM"
python3 -B phase4/test_startup_usb_client_gate.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V101 camera checklist

- [x] Check the startup object requirement for both client waits.
- [x] Verify that the client decodes a local copy after releasing the queue buffer.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow message 2 through object creation, callback installation and publication.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V100 Late USB completion and client waits

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v100-camera-checklist) · [8 simulator screenshots](replay/v100-display-observations.md)

**Two client waits took the late setup signal with their own commands still queued. The original setup caller stayed suspended until explicit resume.**

### Can a late notification recover the caller?

The V91 replay dispatches the caller when its 15,000 ms timer expires. The driver is still in the work service. The report suspends the caller with no signal pending. This round runs the USB interrupt handler at that point, before letting the driver finish. It posts message 21 to the emulated driver queue.

At 20,040 ms of requested sleep, setup records status 2 and signals once. The driver then handles the queued notice. The replay supplies the reply 13 callback and context observed during V98 registration.

| Input at notification dispatch | What the worker did | Pending signals | Setup caller |
| --- | --- | ---: | --- |
| Reply absent | Released the notice and left the two client words at 7 and 9 | 1 | Suspended |
| Reply present at both checks | Read and acknowledged reply 13, then cleared both words | 1 | Suspended |

The replay also queued four channel events and advanced the timer by a further 1,000, 15,000 and 180,000 ms in sequence. The manager still held its lock. The sender continued only after the test issued a separate resume. Clearing client state did not make the caller runnable.

### Who can take the signal?

V99 identified the client messages produced by reply 1. A separate test starts from the reply 13 case above, then supplies one of those messages at the client receive boundary. It sets a matching object marker, enables the driver path and supplies state 2 at 52F8. The test supplies those messages separately from reply 13.

| Client message | Driver command posted | Wait argument | Signal count before and after | Command when wait returned |
| --- | --- | ---: | --- | --- |
| 10 | 27 | 10,000 | 1 to 0 | Queued |
| 11 | 26 | 10,000 | 1 to 0 | Queued |

Both calls used the setup completion handle. Each wait took the one available signal before the worker could process the new command. The test checked the queue slot, message number and original task state at the return from the wrapper. The command was still queued after the explicit resume control. A successful wait on this handle alone cannot identify which command finished.

### What the timing evidence supports

- V91 reproduced a suspended caller with immediate dispatch. The earlier deferred dispatch reached the same state with a different signal count at the time of the report.
- V92–V95 separated the startup event from the two USB flags. A late change could still affect the result up to the controller load. The initial status checks accepted read 10,001 and the retried reply check accepted read 100,001. The replay does not measure how long a physical read takes.
- V96–V99 traced the notification recheck, reply table, registration, removal and active client post. The notification handler could read the reply words after all polls missed if its input remained high. The freshness of those words remains unknown.

### Progress through V100

The checklist moved from 147 of 187 to 157 of 197 completed items. The ten new checks record offline evidence. All 40 previously open items remain open, including eight in the platform phase. The chart measures documented work. It does not estimate the chance of a successful camera boot.

### Camera decision

No tested path resumed the caller independently. The two later waits can consume its signal under the supplied conditions. The next evidence needed is a normal startup sequence that establishes the client state and ordering, plus a separate recovery path. The V7b incident remains unresolved.

### V100 validation

Each pass verified 64 menu starts and 12 worker starts. The main test ran eight notification cases. The companion test ran four more worker starts with the combined schedule and both heap choices. All 21 Prism workflow tests passed including the separate synthetic import. The V90 input and recovery regressions reproduced both earlier logs and all eight menu captures. Across V91 through V100, three passes covered 1,920 menu starts and 48 worker starts. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v100-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v100-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v100-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v100-test ROM="$ROM"
python3 -B phase4/test_startup_usb_cutover.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_usb_client_wait.py build/prism-v33 "$ROM"
```

### V100 camera checklist

- [x] Check the suspended setup caller through a queued notification, a client reset and two later waits.
- [x] Verify that client messages 10 and 11 can take the setup signal before commands 27 and 26 run.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace whether the client can reach these waits during normal startup with a valid object and a pending setup signal, then follow both queued commands to their next waiter.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V99 USB client messages after a reply

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v99-camera-checklist) · [8 simulator screenshots](replay/v99-display-observations.md)

**With selector 2, reply 1 incremented a counter and sent client message 10. A failed post used a second service with the same buffer. Reply 13 reset the counter.**

### Which message goes to the client?

The owner is active. Its queue and pool services receive distinct handles. With the client gate at 9FBC cleared, the first reply 1 logged and returned without increasing the count. Enabling the gate changed the result.

| Supplied selector | Reply | Count after delivery | Message |
| --- | --- | --- | --- |
| 2 | 1 three times | 1, 2, 3 | 10 each time |
| 1 | 1 | 3 | 4 |
| 1 | 13 | 0 | None |
| 1 | 1 | 0 | 11 |

The selector change deliberately keeps the original callback installed. This tests the branch at count 3 and the branch below it. Whether normal startup changes the selector in this order remains open.

The send helper copied 36 bytes to the supplied pool buffer. The test checks the first word for message selection. On the second message 10, the first post returned 1. The fallback used the same queue handle and buffer with a third argument of zero. It returned success. The driver setup status remained 7. Delivery to the client queue alone does not establish what its consumer will do.

### V99 validation

Each pass verified 64 menu starts. Each pass delivered 448 replies and checked 320 client messages including 64 second attempts. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v99-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v99-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v99-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v99-test ROM="$ROM"
python3 -B phase4/test_startup_usb_reschedule.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V99 camera checklist

- [x] Trace an active reply callback through client queue selection and the second post.
- [x] Check the message number at the count threshold and after a reset.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Queue a notification on the expiry tick and check whether processing reply 13 lets the suspended setup caller continue.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V98 USB callback registration and cleanup

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v98-camera-checklist) · [8 simulator screenshots](replay/v98-display-observations.md)

**Registration installed two reply handlers. Reply 13 cleared two client words even with an inactive owner. Cleanup restored both default handlers.**

### Who receives a late reply?

The opening sequence copies an 84-byte template. With selector 2 it installs two Thumb pointers with zero context. Both null replacement attempts returned 3 and preserved the installed slots. Passing a null object to close returned 7 and also preserved the slots.

| Reply | Slot from driver base | Installed target | After removal |
| --- | --- | --- | --- |
| 1 | +72 | FE57211B | FE49D85D |
| 13 | +80 | FE572109 | FE49D7EF |

With the owner word at 300F0 set to zero, reply 1 left the test values 7 and 9 intact. Reply 13 cleared both words at 9FD4 and 9FC4. Neither operation issued a setup command in these calls.

The valid template took the other close path. The code cleared the object marker at offset 80 before replacing both callbacks. With 7 restored at 9FD4, the same two replies left it there. The driver status stayed at 7. The next question is what reply 1 sends when the owner is active.

### V98 validation

Each pass verified 64 menu starts. Each pass checked 64 registration and cleanup sequences and 256 replies through the notification handler. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v98-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v98-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v98-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v98-test ROM="$ROM"
python3 -B phase4/test_startup_usb_resume_sources.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V98 camera checklist

- [x] Trace installation and removal of both USB reply callbacks for selector 2.
- [x] Verify the effect of reply 13 before and after the cleanup calls.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the active reply 1 handler to its queue and test what happens when the first post fails.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V97 USB reply routing and local updates

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v97-camera-checklist) · [8 simulator screenshots](replay/v97-display-observations.md)

**Two reply types selected callbacks, one stored a combined word and two sent driver messages. No direct route in the tested table sent driver command 2.**

### Which replies could reach another task?

Each case reads four words, acknowledges the reply mask and then dispatches on the first word. The remaining three test values are 11, 22 and 33. This checks the next destination and leaves the setup status at 7.

| First word | Observed destination |
| --- | --- |
| 1 | Callback at driver +72 with its saved context |
| 3 | Handler FE49C4DE with the driver client and reply arguments |
| 4, 5 | Separate services FE49BE50 and FE49BF6C |
| 12 | Stored 22 in the low half and 33 in the high half of the local result |
| 13 | Callback at driver +80 with its saved context and argument 2 |
| 14, 15 | Driver sender with commands 18 and 17 respectively |
| 0, 2, 6–11, 16, 65535 | Returned without another service call |

Argument 2 on the callback path is a parameter to a function. The two direct sends use the driver message builder. The source of driver command 2 remains open.

### V97 validation

Each pass verified 64 menu starts. Each pass checked 1,152 dispatches with known reply words. The test intercepted downstream calls at their first instruction. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v97-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v97-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v97-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v97-test ROM="$ROM"
python3 -B phase4/test_startup_usb_line_recovery.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V97 camera checklist

- [x] Map all 16 reply table entries and the out-of-range return path.
- [x] Check the two callback arguments and the commands posted for reply types 14 and 15.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the actual registration and cleanup of the two callback slots used by replies 1 and 13.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V96 notification reply timing after a missed flag

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v96-camera-checklist) · [8 simulator screenshots](replay/v96-display-observations.md)

**After 10,001 misses the notification handler read the reply words if the registered input stayed high. A low input at the recheck stopped that read.**

### Does the worker still consume the reply?

V93 tested setup status. This round tests the follow-up handler used by message 21 after an earlier dispatch sample indicated a reply. Its first check uses the registered input. A disabled line returned through the level 3 reporting service without polling. A high line let the worker wait for `0x2000`.

| Read 10,001 | Registered input at that point | Next action |
| --- | --- | --- |
| Match | Low | Read all four words and acknowledge |
| Miss | Low | Report and return |
| Miss | High | Log level 6, read all four words and acknowledge |

The final match bypassed the line recheck. The last row executed the register reads even though every poll provided only the ready bit. All read cases used reply type 2. They left the setup status sentinel at 7 and its enabled word clear. The acknowledgment alone does not establish fresh data or resume the setup caller.

### V96 validation

Each pass verified 64 menu starts. In addition to 256 short cases, each pass ran three final-read cases with the full polling loop. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v96-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v96-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v96-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v96-test ROM="$ROM"
python3 -B phase4/test_startup_usb_inflight.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V96 camera checklist

- [x] Trace a disappearing reply flag through the message 21 handler and both line outcomes.
- [x] Check the exact final poll and the subsequent acknowledgment and status state.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Map each reply type to the callback, local update or queued message it selects.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V95 late controller interrupts and flag delivery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v95-camera-checklist) · [8 simulator screenshots](replay/v95-display-observations.md)

**An interrupt before the return-port load could still change the reported flag after the wait failed. A later error could leave the controller error word set.**

### Late interrupt after a failed wait

The controller wait returns 9 in this comparison. The old port contains only the other flag. The replay sets the selected flag, runs the controller interrupt handler on a separate stack and checks the exact handle passed to the signal service. The interrupted code then continues from its saved state.

| Delivery point | Returned halfword | Error word after status 2 |
| --- | --- | ---: |
| Immediately after wait | Selected flag | 0 |
| Just before input load | Selected flag | 1 |
| After load, before extraction | Other flag | 1 |

Status 1 left the error word clear in all cases. Status 2 ran the error diagnostic. When the error arrived before the timeout cleanup the cleanup cleared it. Later arrivals came after that store. In every case the handler cleared both interrupt control words and signaled handle `0x300`. The test stops at the controller return. A signal at this layer alone does not establish recovery of USB setup.

### V95 validation

Each pass verified 64 menu starts. Each pass compared 768 late interrupts across two masks, three delivery points and two interrupt statuses. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v95-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v95-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v95-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v95-test ROM="$ROM"
python3 -B phase4/test_startup_usb_delayed_reply.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V95 camera checklist

- [x] Compare normal and error interrupt delivery after the timed controller wait.
- [x] Check the port sample, interrupt cleanup, error word and controller completion handle.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the separate notification worker when its reply flag disappears during the recheck.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V94 USB return port sample timing

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v94-camera-checklist) · [8 simulator screenshots](replay/v94-display-observations.md)

**The flag poll saw the value present at the controller load. A change before the callback but after that load did not change the result.**

### When does a change count?

The test issues one queued read of bus register `0x99` for either ready or reply. It uses the missing-interrupt control from V76 and changes the simulated input halfword once. Both the callback result and the caller's one-sample poll are checked.

| Change applied immediately before | Rising bit | Falling bit |
| --- | --- | --- |
| First instruction after controller wait | Accepted | Missed |
| Load from the return port | Accepted | Missed |
| Extraction from the loaded word | Missed | Accepted |
| Callback dispatch | Missed | Accepted |

Both masks gave the same result. The halfword comes from the value loaded into the register. The later extraction and callback use that copy, even when the simulated port has changed by then. This locates the software observation point without assigning a clock cost to the intervening instructions.

### V94 validation

Each pass verified 64 menu starts. Each pass followed 1,024 queued reads through the worker callback and one-sample poll. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v94-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v94-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v94-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v94-test ROM="$ROM"
python3 -B phase4/test_startup_usb_flag_interleave.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V94 camera checklist

- [x] Locate the controller data load that decides a single ready or reply poll.
- [x] Compare rising and falling flag inputs at four points on the same worker path.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the actual interrupt handler around that load and compare normal and error status.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V93 USB status samples at the retry limits

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v93-camera-checklist) · [8 simulator screenshots](replay/v93-display-observations.md)

**Dropping both inputs after the ready read did not cancel a valid reply. A retried reply had ten times the initial poll limit and no final diagnostic sample.**

### What happens if an input drops?

The first successful ready read lowers both simulated input words. A reply arriving on the next flag read still reached the status check. Zero through three rejected status words followed by 2 produced the same final enabled state. In this path the routine checks the direct input on entry and keeps polling after that change.

### Last accepted sample

| Flag and attempt | Last matching read accepted | On exhaustion |
| --- | ---: | --- |
| Ready, initial | 10,001 | Extra diagnostic sample |
| Reply, initial | 10,001 | Extra sample and registered input check |
| Ready, retry | 10,001 | Failure without another sample |
| Reply, retry | 100,001 | Failure without another sample |

Each retry case begins with a rejected word of 3. Supplying the correct bit on an initial diagnostic sample did not rescue the result. The registered input only changed the initial reply diagnostic level, 3 when low and 6 when high. All four exhausted checks left the status sentinel at 7. The initial reply case was run at both levels.

### V93 validation

Each pass verified 64 menu starts. The menu cases checked 256 line changes. Nine full status checks separately ran the original polling loops and verified every input read. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v93-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v93-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v93-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v93-test ROM="$ROM"
python3 -B phase4/test_startup_usb_late_flags.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V93 camera checklist

- [x] Test live status polling across line changes, rejected words and the last permitted ready and reply reads.
- [x] Check initial and retry exhaustion with the two input addresses kept separate.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Locate the controller sample that supplies a flag when the return port changes during completion.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V92 USB input registration and startup event

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v92-camera-checklist) · [8 simulator screenshots](replay/v92-display-observations.md)

**Startup signaled mask 0x4000 on first and repeat calls. The USB ready and reply checks still depended on separate register reads.**

### Which source supplies the ready bit?

The startup routine uses a one-time word at `0x4554`. With that word clear it stores the input pointer `0xD20B0050` and parameters 49 and 25 before checking the result of the first initialization service. The test uses a sentinel of 9 in the auxiliary state to distinguish an actual clear from an unchanged word.

| First service result | USB driver initializer called | Auxiliary state | Startup event |
| --- | --- | ---: | --- |
| 0 | Yes | 0 | 0x4000 |
| 1 | No | 9 | 0x4000 |
| Repeat after either | No | Preserved from first call | 0x4000 |

The subsequent call bypassed registration and went straight to the event service. The input getter still returned the stored pointer.

### Separate flag checks

With a one-sample poll, a zero read of logical register 24 failed both mask checks. Supplying the selected bit passed each one. Startup can issue an event with the same numeric value as the ready mask without supplying any register sample in this path. Whether another component changes the register in response remains open.

### V92 validation

Each pass verified 64 menu starts. Each pass observed 128 initial registrations, 128 repeat signals and 512 separate flag reads. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v92-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v92-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v92-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v92-test ROM="$ROM"
python3 -B phase4/test_startup_usb_line_selection.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V92 camera checklist

- [x] Check the startup event and repeated USB input registration against the flag reader.
- [x] Compare both initialization outcomes and event-only repeat calls.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Test input changes during the full status routine and the last accepted read on each retry.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V91 immediate USB caller dispatch

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v91-camera-checklist) · [8 simulator screenshots](replay/v91-display-observations.md)

**Dispatching the caller at 15 seconds produced the timeout report before the driver signaled. Completion at 20,040 ms left an unused token and the caller stayed suspended.**

### What changes when the caller runs first?

V90 let the driver finish before dispatching the expired caller. V91 uses the same 1,002 requests for 20 ms each and pauses the driver inside the work service. The first request belongs to preparation, the next 500 to the header wait and the next 249 to the receive wait. The replay ticks the kernel for each request, then allows dispatch at exactly 15,000 ms.

| Observation | V90 deferred dispatch | V91 immediate dispatch |
| --- | --- | --- |
| Work at the report | Finished | Still held |
| Completion count at wait return 9 | 1 | 0 |
| Completion count after both tasks run | 1 | 1 |
| Caller after the report | Suspended | Suspended |

The caller reached diagnostic `0x20C` on the repeat-report path while the status word was still the fixture's initial 7. After 251 more receive sleeps and the final 20 ms delay, the driver recorded the supplied status 2 and signaled. The DMA worker ran and the scheduler selected idle.

### Recovery observations

Four channel notifications were queued. After further steps of 1,000, 15,000 and 180,000 ms, the manager lock remained held, the late token remained available and the sender had no active timer. An explicit resume at the end verified continuation. The precise dispatch order is a test input. No camera timing or independent recovery follows from this result.

### V91 validation

Each pass verified 64 menu starts and 4 worker starts. Each worker start covered the 750th sleep, 251 remaining receive delays, final status and three later scheduler observations. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v91-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v91-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v91-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v91-test ROM="$ROM"
python3 -B phase4/test_startup_usb_immediate.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V91 camera checklist

- [x] Run the USB caller at the expiry tick before the second channel wait finishes.
- [x] Compare the report, pending token and final driver state against V90.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check whether the startup event with mask 0x4000 also supplies the USB ready flag.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V90 USB setup deadlines and independent wake checks

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v90-camera-checklist) · [8 simulator screenshots](replay/v90-display-observations.md)

**The setup timer expired during the second channel wait in replay. A late completion and separate task wakes left the caller suspended. Startup also selected different inputs for channel readiness and final status.**

### Can the setup wait expire on sleep requests alone?

Yes in the replay, if the input stays enabled while the two channel bits remain clear and every requested sleep runs in full. V89 collects the sleep requests inside a separate execution of message 24. V90 advances the clock by each request during preparation, transfer and final delay while the setup caller is waiting. The replay adds no per-read delay. It checks the actual timer list, semaphore and ready list after every tick.

| Channel history | Requested delay | Manager result across four starts |
| --- | ---: | --- |
| Header exhausted, receive disabled at entry | 10,040 ms | Completion arrived with 4,960 ms left. All four callers returned normally. |
| Header and receive both exhausted | 20,040 ms | Expiry on sleep 750. All four callers reached diagnostic `0x20C` and suspended. |

In the longer case the 15,000 ms tick removes the waiter during the 249th receive sleep. The caller becomes ready at that point. This schedule runs the driver through completion before dispatching the caller. It preserves the failed helper result and supplies valid final status 2. The late signal leaves one unused token. A different dispatch order, shorter sleeps, busy loops and real bus latency can alter the outcome.

### The two inputs have different addresses

V83–V89 used `0xD20B0028` for both the simulated pointer and the final status check. Reviewing startup revealed a separate source for the pointer. The V90 input test runs the argument loads and registration stores on the initialization branch, starting with the slot cleared. It verifies that the shared channel helper receives `0xD20B0050`. The status routine reads `0xD20B0028` directly. Both sample bit 16.

| Channel input | Status input | Block path with immediate readiness | Final driver word |
| --- | --- | --- | ---: |
| Low | Low | Neither transfer starts | 1 |
| Low | High | Neither transfer starts | 2 |
| High | Low | Full transfer path | 7 |
| High | High | Full transfer path | 2 |

The test initializes the status word to 7. A low status input skips the status transaction. In the full transfer case 7 is the unchanged initial value. With a low channel input the rejected reply had already set it to 1. A high status input supplies matching flags and a reply of 2. All four paths gave completion. The long control kept the two inputs high at their separate addresses, returned no channel match and again counted 20,040 ms of sleep requests. The pin observations covered 1,003 registered-input reads and one direct status read. This verifies the longer sequence with the registration used by the tested branch. The shorter timer comparison uses V89's controlled input transition.

### Which events recovered setup?

In the four expired runs the late completion remained available, four channel messages stayed queued and the manager lock remained held. The test separately delivered an ordinary kernel wake to the setup caller and to the earlier suspended poster. Each recorded one pending wake. Both remained suspended after the scheduler ran at successive increments of 1, 15,000 and 180,000 ms. Only the later explicit resume control let the caller continue.

A wake can shorten an active sleep as V82 showed. The same operation here recorded a credit on a suspended task. It supplied no independent resume. No evidence from this test settles FileMgr recovery, a watchdog, a hardware reset or the cause of V7b.

### What the eight rounds establish

- V83–V85 measured the control flow of the setup waits and the different transmit and receive counters.
- V86–V87 separated block completion from the manager's final signal. A receive can request a 60-second wait inside the outer 15-second window.
- V88 showed why controller history matters when attributing either flag to a fresh reply. The physical producer is still unknown.
- V89–V90 reproduced an expiry without assigning an artificial cost to each register access. This gives a concrete timing condition to investigate. No observation establishes its frequency on a camera.

The next useful scheduling comparison is to dispatch the caller immediately at expiry while the second channel wait is still active, then let the driver finish. Keep the two input words separate in future tests.

### V90 validation

Each pass verified 64 menu starts and 8 worker starts. The eight worker starts covered both timing sequences in four startup configurations. A second test ran four independent input pairs plus the full two-wait case with separate inputs. All five cases signaled completion exactly once. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v90-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v90-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v90-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v90-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_recovery.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_usb_setup_inputs.py build/prism-v33 "$ROM"
```

### V90 camera checklist

- [x] Apply the setup sleep requests to the sender timer and distinguish a pending wake from an actual resume.
- [x] Verify the startup input registration, all four input combinations and a full two-wait run with separate inputs.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the live levels of both USB inputs, the controller source of register 0x99 and independent recovery while the driver is still waiting.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V89 USB setup sleep totals across two channel waits

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v89-camera-checklist) · [8 simulator screenshots](replay/v89-display-observations.md)

**Two exhausted channel waits requested 20,040 ms of sleep in one setup. This exceeds the outer 15-second wait even with no assigned cost for the ten million register reads.**

### Can requested sleep alone cross the deadline?

Yes, with the input held high and neither channel ready in the model. The message 24 helper attempted the channel 2 receive even after the channel 0 header failed. Both attempts entered the stock V83 wait and returned failure. The reply buffer remained empty, so setup skipped the payload. The caller still sampled a supplied valid status of 2 and gave completion.

| Input at the second wait | Header reads | Receive reads | Total 20 ms requests | Total requested |
| --- | ---: | ---: | ---: | ---: |
| Disabled at entry | 5,000,000 | 0 | 502 | 10,040 ms |
| Enabled, no channel match | 5,000,000 | 5,000,000 | 1,002 | 20,040 ms |

The control lowers the simulated input during the last header sleep and restores it at the disabled-line diagnostic. There is no second channel read in that control. In both runs the register service returns zero during polling. Each wait requests one sleep per 10,000 reads. Preparation and the final status delay contribute one more 20 ms request each.

### Scope of the timing result

Both counters execute in the replay. The test captures durations at the sleep service and assigns no latency to reads, logging or scheduling. If every requested delay elapses in full, the longer sequence reaches 15 seconds on sleep 750, the 249th sleep of the receive wait. Real delays can differ. V82 showed that an earlier wake can shorten a sleep. The V89 test does not run the manager timer or establish that either channel stays unavailable on a camera.

### V89 validation

Each pass verified 64 menu starts. The 64 menu cases checked the short stopped receive. Two separate long cases counted every batch and sleep, checked the channel masks in order and verified the status and final signal. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v89-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v89-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v89-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v89-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_deadline.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V89 camera checklist

- [x] Run two exhausted channel waits inside one message 24 and count sleep requests through completion.
- [x] Compare a disabled second channel check with an enabled line and no matching channel bits.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Apply both sleep traces to the live sender timer and test whether a task wake can release the suspended caller.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V88 USB flag samples and controller history

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v88-camera-checklist) · [8 simulator screenshots](replay/v88-display-observations.md)

**With the simulated return port held unchanged across missed interrupts, both USB flag checks could pass on an earlier register 13 value. The hardware source of either flag remains open.**

### Where the flag values came from

The replay connects the final register 13 read and write of the transmit path to the status request through the same controller worker. The logical addresses translate to bus registers `0x8E` and `0x99`. The worker extracts the 16-bit result from bits 8 through 23 of its input port for a read. The write descriptor skips that extraction.

Two controls supplied fresh values of `0x4000` and `0x2000` on the corresponding flag reads. Both a normal interrupt and an error interrupt with those values led to the same samples at the caller. The error path also logged its diagnostic.

### Holding the simulated port unchanged

The other four cases withhold eight interrupts each. These are the transmit tail write, the first read of each flag and the five writes between the polls. Each missing interrupt uses the V76 timeout return and leaves the simulated return port alone. A retry gets a fresh interrupt. The later status words are supplied independently.

| Prior register 13 value | Ready samples | Reply samples |
| --- | --- | --- |
| `0` | 0, 0x4000 | 0x4000, 0x2000 |
| `0x2000` | 0x2000, 0x4000 | 0x4000, 0x2000 |
| `0x4000` | 0x4000 | 0x4000, 0x2000 |
| `0x6000` | 0x6000 | 0x6000 |

In the last case neither poll needed a second sample. The replay accounts for both apparent flags without observing a new transition in register 24. It does not show that a real controller retains data on these operations, that register 13 normally contains either bit, or that the device would generate this sequence.

### V88 validation

Each pass verified 64 menu starts. Each pass checked 384 status decisions. The worker verified the translated register, command, callback value and interrupt count. All cases ended with a supplied valid status of 2. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v88-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v88-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v88-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v88-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_sources.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V88 camera checklist

- [x] Distinguish newly supplied flag samples from retained data through the queued controller worker.
- [x] Run both flag polls with successful and error interrupts and four prior halfwords under missing interrupts.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Measure the sleep requests across successive channel waits in one message 24 without charging time for individual reads.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V87 USB block queues and callback waits

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v87-camera-checklist) · [8 simulator screenshots](replay/v87-display-observations.md)

**Both setup block wrappers used the same queue and event bit. The receive wait requested 60,000 ms and the transmit wait passed zero. Neither callback signaled the manager directly.**

### Which wait belongs to which task?

Both 1,024-byte wrappers submitted a 28-byte descriptor with count 1 and mode 3. Both chose the same side queue and signaled event bit 1. Each created a separate completion handle and kept its result slot on the caller's stack.

| Block | Worker entry | Wait argument | Report on supplied return 9 |
| --- | --- | ---: | --- |
| Transmit | `FE3DE8CB` | 0 | `0x726` |
| Receive | `FE3DE2A9` | 60,000 | `0x70A` |

A zero argument alone gives no finite transmit bound. The receive request is four times the outer 15-second setup wait. These waits can overlap the manager timer. Adding all their arguments together would not describe elapsed time.

### Callback ownership

The replay pauses each wrapper at its wait, runs the recorded callback on a separate stack and checks the exact handle passed to the release service. For supplied results 0 and 7 the callback stored that word, the wrapper deleted its handle after a successful wait and the same word returned. The wrapper's completion handle belongs to the individual block. The setup completion still comes later in message 24.

An odd wait result reached the indicated diagnostic. The test stops there without assuming that the report returns. Delivery time, natural queue pressure and the worker's hardware completion remain open.

### V87 validation

Each pass verified 64 menu starts. The 256 callback cases covered two values for both wrappers. The 128 odd-return controls stopped at the diagnostic entry. The menu replay uses an explicit stop hook for service entries already translated during startup. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v87-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v87-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v87-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v87-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_blocks.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V87 camera checklist

- [x] Trace both mode 3 block submissions, callback handles and wait diagnostics.
- [x] Check the callback result store, each wait argument and the separate failure reports.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow ready and reply samples through the controller return port and distinguish retained values from fresh interrupts.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V86 USB setup transfer results and final status

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v86-camera-checklist) · [8 simulator screenshots](replay/v86-display-observations.md)

**The full setup replay requested 295 block services and 335 register accesses. A valid final status still signaled completion after any one of three controlled transfer stops.**

### Which result controls completion?

The replay enters message 24 before the first preparation delay. It runs the transmit and receive functions from V84 and V85, the shared V83 poll, the setup reply checks and the final status routine. Allocation, buffer preparation, control operations, register values and individual block services remain simulated. No device receives data.

| Controlled input | Outbound calls | Inbound calls | Register calls | Final status |
| --- | ---: | ---: | ---: | ---: |
| Ready throughout | 294 | 1 | 335 | 2 |
| Header stopped at entry | 293 | 1 | 326 | 2 |
| Receive stopped at entry | 1 | 0 | 24 | 2 |
| Payload stopped after block one | 2 | 1 | 41 | 2 |

The input was restored during the failure diagnostic. A successful simulated receive supplied the expected reply even when the header had failed. If the receive itself failed, the zeroed reply was rejected and the payload was skipped. After an accepted reply the full payload requested 293 blocks of 1,024 bytes. Stopping the payload before block two still led to the final status check.

In each case the status service supplied valid flags and a value of 2. The driver recorded 2, set its enabled word and signaled the setup completion once. That signal alone cannot certify that every transfer finished. The separate control calls and requested sleeps are excluded from the register count.

### V86 validation

Each pass verified 64 menu starts. Each pass exercised 64 stopped receives plus four full message 24 paths. Assertions checked the service order and transfer arguments, the block counts and final driver words. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v86-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v86-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v86-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v86-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_chain.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V86 camera checklist

- [x] Connect header, reply and payload transfer decisions to the message 24 completion.
- [x] Check the full block count and a line change during each transfer with a valid final status.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the two block wrappers through their queue selection, wait arguments and callbacks.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V85 USB receive limits and reply stride

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v85-camera-checklist) · [8 simulator screenshots](replay/v85-display-observations.md)

**Both receive checks accepted a match on read 9,999 and returned failure on read 10,000. Register 14 supplied the receive stride.**

### Two counters on the receive path

Channel 2 first checks register 29 and the register 13 handshake. It then reads the stride from register 14. Two more waits precede the first input block.

| Gate | Inner iterations per read | Match on 9,999 | Match on 10,000 |
| --- | ---: | --- | --- |
| Register 13, bit 15 | 1,000 | Continued | Failed |
| Register 27, mask `0x33` | 10,000 | Continued | Failed |

The receive loop checks the decremented counter before accepting a register 27 match. This explains the different result from V84 at the same count. Iterations have no fixed millisecond cost in this replay.

### Block spacing and completion

For a 1,024-byte request, stride 512 produced one service call. Stride 256 produced two calls separated by 512 bytes, with a fresh channel check in between. Both calls still requested 1,024 bytes. These are service arguments only. Neither stride is established as the normal hardware value.

A final sample of `0x8B01` yielded argument `0x8A01`. The last call used the **read** selector a second time. V84 observed a write selector on transmit. The masked argument alone therefore cannot establish that the receiver clears bit 8 on the device.

### V85 validation

Each pass verified 64 menu starts. Each pass ran 192 short receive cases plus four long counter runs. Every long run executed the delay loops and checked the expected service sequence and return. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v85-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v85-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v85-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v85-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_receive.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V85 camera checklist

- [x] Trace both receive limits, the buffer stride and the final selector argument.
- [x] Compare the last two samples of each receive gate and two nonzero stride values.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Join all three transfers to message 24 and check which failures reach the final setup result.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V84 USB transmit readiness and block waits

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v84-camera-checklist) · [8 simulator screenshots](replay/v84-display-observations.md)

**Transmit uses two different polling rules. The first rejected a match on read 10,000. The next still accepted a match on read 10,006.**

### Transmit sequence

Channels 0 and 1 wait for their own bit in register 29, select the channel in register 13 and wait for bit 12 there. Either shared wait can fail as described in V83. A disabled line returned failure before the first write in both channel controls.

| Gate | Inputs and observations |
| --- | --- |
| Register 13 bit 15 | With 1,000 loop iterations per sample, a match on read 9,999 proceeded. Both a miss and a match on read 10,000 produced a diagnostic and failure. |
| Register 27 mask `0x33` | A match on read 9,999 proceeded. A match on read 10,000 required another read. After 10,005 misses a match on read 10,006 proceeded. |

The second loop branches back on a mask miss before checking the counter. On a match it also loops if the decremented count is exactly zero. A fixed 10,000-read bound would misrepresent this path. The test only supplies finite input sequences.

### Between blocks

Each service call carries a 1,024-byte request. For a three-block input the pointers advanced by 1,024 bytes twice. The driver rechecked the channel bit before each additional block. It finished by reading register 13 and sending back the value with bit 8 cleared through the write selector. The short tests check both immediate and delayed readiness.

### V84 validation

Each pass verified 64 menu starts. Each pass included 384 channel cases and six additional counter tests. The long tests ran the original comparison and delay loops with service-only observation. The first pass, repeat and separate source-copy pass matched. The test sources were compared with the staged files. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v84-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v84-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v84-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v84-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_send.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V84 camera checklist

- [x] Check both transmit readiness gates and the channel recheck before each additional block.
- [x] Test matches immediately before, at and after the nominal counter boundary.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check the receive limits, the source of the block stride and the final register operation.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V83 USB setup wait batches

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v83-camera-checklist) · [8 simulator screenshots](replay/v83-display-observations.md)

**One setup wait can request 500 sleeps of 20 ms before returning failure. The full replay counted five million register reads and 10 seconds of requested sleep.**

### Where the wait starts

The setup transfer checks one bit in logical register 29 for channels 0, 1 or 2. It also uses the same helper for mask `0x1000` in register 13. The helper reads bit 16 of the input word through the stock pin lookup. If disabled at entry it sets the failure word and returns zero without a bus read. A matching sample returns the whole word and clears the failure word.

| Supplied channel input | Reads observed | Sleep requests | Result |
| --- | ---: | ---: | --- |
| Match at 10,000 | 10,000 | 0 | Returned 6 for mask 2 |
| Match at 10,001 | 10,001 | 1 | Returned 6 for mask 2 |
| Input drops at read 37, no match | 10,000 | 0 | Failed at the line recheck |
| Enabled throughout, no match | 5,000,000 | 500 | Failed after the last sleep |

The last run executes both stock counters with a simulated register service. The helper checks the line after each unsuccessful batch, then requests 20 ms before testing the 500-batch limit. There is no extra poll following the last sleep. The short controls also reject unrelated bits.

### What this means for the setup deadline

One exhausted wait requests 10,000 ms of sleep against the setup caller's 15,000 ms wait. The bus accesses, scheduling and any additional waits cost time separately. Whether the caller can encounter a second long wait depends on which transfer failed and how its return is consumed.

### V83 validation

Each pass verified 64 menu starts. The 768 short controls covered registers 29 and 13. A separate pass through the same helper exercised four batch boundaries including complete exhaustion. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v83-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v83-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v83-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v83-test ROM="$ROM"
python3 -B phase4/test_startup_usb_setup_poll.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V83 camera checklist

- [x] Count channel and handshake polls through the final sleep and check line loss at a batch boundary.
- [x] Check all three channel masks, the handshake bit and both sides of the first sleep.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow the transmit gates after the handshake and test the final sample at each counter boundary.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V82 diagnostic wake and USB recovery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v82-camera-checklist) · [8 simulator screenshots](replay/v82-display-observations.md)

**The diagnostic worker processed four records and returned to its queue after both normal and early wakes. The USB setup caller stayed suspended in all 12 worker runs.**

### Which task wakes up?

The diagnostic worker shares the scheduler, timer list and queues with the suspended USB setup caller. It receives the message 14 envelope from the V78 first-report path. As in V78, the test clears the previous report flag at `0x4548` for this comparison. The one-slot queue and a sixth task at priority 12 are supplied. The priority service and property post still use simulated returns.

The setup caller has already timed out. The model charged 626 ms at each of 24 successful register accesses, including a rejected status and retry. That totals 15,024 ms. The subsequent 50 ms sleep belongs to the diagnostic worker.

| Wake condition | Runs | Observed in the scheduler |
| --- | ---: | --- |
| Timer only | 4 | At 49 ms the task was absent from the ready list. At 50 ms the timer expired and the scheduler selected it. |
| Wake supplied before sleep | 4 | The sleep consumed one pending wake. No timer was inserted and the clock did not advance. |
| Wake supplied at 49 ms | 4 | The task became ready early. Its timer was gone by the time sleep returned. |

Both early wakes are controls. Their natural source remains unknown. In every case the handler merged sequences 2, 4, 7 and 8 from two synthetic buffers. The output services were simulated with the destination unmapped. The worker then blocked on its next receive.

### What stayed blocked

The setup caller and earlier poster remained suspended. The manager lock remained held, four channel messages were queued and one late completion remained unused. The test found no pending timer or USB timer callback. Advancing the clock by another 1,000, then 15,000, then 180,000 ms and running the scheduler after each step produced no return. An explicit sender resume after these observations only verifies the continuation path.

### Timing before the status read

A separate replay starts at message 24 and counts requested sleeps and busy-loop iterations independently. Allocation, bulk transport, the peer reply and bus service are supplied. The line stays enabled and the final status is 2.

| Setup input | Requested sleeps in ms | Total requested | Busy-loop iterations |
| --- | --- | ---: | ---: |
| Accepted reply, both flags ready | 20 + 20 | 40 ms | 10,000 |
| Ready flag `0x4000` misses 10,001 polls | 20 + 20 + 10 + 20 + 20 | 90 ms | 20,000 |
| Reply flag `0x2000` misses 10,001 polls | 20 + 20 + 10 + 20 + 20 | 90 ms | 20,000 |
| Rejected setup reply, valid status | 20 + 20 | 40 ms | 0 |

Each exhausted poll read the register once more for diagnostics. Supplying the requested bit on that extra read still led to a retry. A rejected setup reply skipped the busy loop, but the caller still checked status and signaled completion.

The 24 accesses at 624 ms in V77 left just 24 ms before the 15-second deadline. If both initial 20 ms sleeps run in full within that wait, the sum would already reach 15,016 ms. This is conditional arithmetic across two tests. The setup replay counted requests without advancing the V77 clock. The remaining transfer waits, loop costs and actual device timing are unknown.

### V82 validation

Each pass verified 64 menu starts and 12 worker starts. Each pass checked four timer expirations, four pending wakes, four early wakes and 36 subsequent scheduler observations. A separate replay checked four setup paths per pass. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v82-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v82-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v82-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v82-test ROM="$ROM"
python3 -B phase4/test_startup_usb_recovery_handoff.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_usb_setup_budget.py build/prism-v33 "$ROM"
```

### V82 camera checklist

- [x] Schedule the diagnostic worker and check the timer and early wake paths while USB setup remains suspended.
- [x] Count the setup delays and busy-loop iterations before the first status check and after either flag exhausts its poll.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the remaining waits in the setup transfers, look for the device source of both flags in register 0x99 and check for independent USB or FileMgr recovery.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V81 diagnostic processing after the sleep request

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v81-camera-checklist) · [8 simulator screenshots](replay/v81-display-observations.md)

**After the sleep service returned, the diagnostic worker merged records from two buffers and went back to receive another message. The tested path issued no USB resume.**

### What runs after the requested delay

The replay starts from the V78 diagnostic constructor and dispatch in an isolated address space. The sleep wrapper converts 50 ms to zero seconds and 50,000,000 nanoseconds. V81 checks that pair and supplies the kernel return. V82 can then test scheduling separately.

The handler requests resource 18, calls two output services and walks two synthetic log buffers. It uses a limit of 3,120 records from integer division of 262,144 by 84. It merges the candidate records in sequence order. Each selected callback advances the cursor by 84 bytes.

| First buffer | Second buffer | Current sequence | Callback order |
| --- | --- | ---: | --- |
| Empty | Empty | 10 | None |
| 2, 7 | 4, 8 | 9 | 2, 4, 7, 8 |
| 1, 2 | 3 | 3,121 | 2, 3 |

In the last row, sequence 1 is exactly 3,120 behind the current sequence and is skipped. The two closer records pass. The test checks the cursor at every callback, the final cursor and subsequent logging arguments.

### Return and recovery boundary

With supplied returns of either 0 or 9 from the two output calls and the per-record service, the worker released the message body, called the resource-release service and returned to the next receive. It retained the selected dispatch state in both cases. This says nothing about whether real output would finish or what the device does internally. The test never maps the output destination. No hardware operation or camera recovery is claimed.

### V81 validation

Each pass verified 64 menu starts. Each pass verified 768 diagnostic returns and 1,536 simulated callbacks. Both dispatch states used the same handler. All requests stopped at the external service boundaries. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v81-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v81-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v81-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v81-test ROM="$ROM"
python3 -B phase4/test_startup_usb_diagnostic_sleep.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V81 camera checklist

- [x] Trace message 14 after the 50 ms sleep request through record processing and return to the queue.
- [x] Compare two states, empty and interleaved logs, the sequence cutoff and two supplied output service results.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the diagnostic timer and an earlier wake in the same scheduler as the suspended setup caller.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V80 USB scan and interrupt timing

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v80-camera-checklist) · [8 simulator screenshots](replay/v80-display-observations.md)

**The startup scan rereads the reply flag before posting message 21. An interrupt can post the same message during a status request. The worker checks the flag again when it handles the message.**

### Who produces the notification?

The initialization path writes two setup values, reads all 31 logical registers and then reads logical register 24 a second time. Only that last sample decides whether to post message 21. The interrupt registration for line 170 follows the scan. The registered handler also posts message 21, without first reading the flag. Neither notification carries a saved status word.

| First scan of register 24 | Final sample | Message 21 |
| --- | --- | --- |
| Ready only or reply only | Neither bit or ready only | No |
| Ready only or reply only | Reply only or both bits | Yes |

### Arrival during a status request

The test starts worker message 26, pauses immediately after its four command writes and runs the registered interrupt handler on another stack. The worker finishes the current status read and signals completion with message 21 still queued. The replay then lets the same worker receive the new message.

- With 0 or 0x4000 at dispatch, the reply branch is skipped.
- With 0x2000 or 0x6000, the worker follows the reply branch. With the input enabled and the bit still present on the next poll, it reads all four reply registers and writes 0x2000 back.

This shows why an interrupt alone cannot establish a fresh reply. The worker observes the register again after the first request has already written its reply mask. The test supplies the intervening interrupt, a FIFO and the sampled bits. The identity of the physical interrupt source and timing of any flag changes remain open.

### Timing bounds

The native loop tests its counter before each read. For each limit, a match on the final permitted read succeeds and a match scheduled one read later is never reached. No sleep occurs inside the poll loop itself.

| Poll | Last permitted read | Average cost for this loop alone to take 15 seconds |
| --- | ---: | ---: |
| Ready, initial or retry | 10,001 | 1.500 ms |
| Reply, initial | 10,001 | 1.500 ms |
| Reply after invalid status | 100,001 | 0.150 ms |

The last column is rounded arithmetic. Other register operations and scheduling also consume time. V77 demonstrated deadline expiry with supplied costs. Neither replay measures the time taken by the real controller.

### V80 validation

Each pass verified 64 menu starts. Each pass covered 512 startup scans, 256 interrupt overlaps and six full-length poll cases totaling 240,006 reads. The full-length cases ran once per pass after the menu checks. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v80-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v80-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v80-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v80-test ROM="$ROM"
python3 -B phase4/test_startup_usb_flag_timing.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V80 camera checklist

- [x] Compare USB scan, interrupt and worker timing and test both inclusive poll limits.
- [x] Distinguish pending message 21 from a fresh reply and test last-read success against exhaustion.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace diagnostic message 14 from its 50 ms sleep through output handling and return to the queue.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V79 USB flag readers and writebacks

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v79-camera-checklist) · [8 simulator screenshots](replay/v79-display-observations.md)

**Eight command paths read bit 0x4000 before writing it back. The reply paths read 0x2000 separately. None of the tested writes established what first raised either flag.**

### Where the two bits first appear

The poll reads logical register 24 through the same selector used by the command writers. The native translation produces bus register 0x99. V76 traced the return path to the halfword in bits 8–23 of the controller data port. A value can come back through that path even after a missed interrupt. This round separates the callers that consume each bit from code that writes the same mask.

| Input or caller | Observed order |
| --- | --- |
| Seven fixed commands and one selector | A reply-only read failed the ready check. A read with both bits succeeded. The caller wrote 0x4000 to register 0x99, then wrote its command to 0x90. |
| Short reply check | Wait for 0x2000, read 0x9A, write back 0x2000. The reader accepted 5 and rejected 4. |
| Four-word reader | Wait for 0x2000, read 0x9A–0x9D, write back 0x2000. |
| Status with both bits already present | A rejected 0x10001 followed by 2 caused a second request. Each attempt made a separate reply read after the command. |
| Three lower-bit paths | With both high bits present, writes to 0x99 included only the selected bits in 0xE0. With the low bits clear, the write was skipped. |

The seven fixed fragments issued commands 2, 1, 3, 12, 16, 5 and 4 in test order. The selector issued 12, 13 and 14 for inputs 1, 2 and 3. A set bit in a command payload for another register cannot be counted as a flag producer.

### What is still external

The test checks the translated operation at the bus service. It supplies the sampled halfwords and makes no assumption about how a write changes the next sample. Supplying both bits on every read was enough for both tests to pass. No intervening low sample or new edge was required by the code. Establishing a hardware producer still needs a source for the controller data, including any peer or device-side changes.

### V79 validation

Each pass verified 64 menu starts. Each pass covered 640 command fragments, 320 reply cases and 1,536 mask controls with the native register translation. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v79-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v79-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v79-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v79-test ROM="$ROM"
python3 -B phase4/test_startup_usb_flag_owners.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V79 camera checklist

- [x] Distinguish both USB status flags from command writes, reply handling and unrelated low-bit updates.
- [x] Check simultaneous flags, wrong-bit reads, three selector values and both status attempts.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Compare the startup scan and interrupt notification with a pending status request and verify the actual polling limits.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V78 diagnostic queue progress and camera readiness

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v78-camera-checklist) · [8 simulator screenshots](replay/v78-display-observations.md)

**Freeing a diagnostic queue slot let the report finish. The USB caller then suspended. Draining the report and advancing the scheduler did not release setup.**

### Does a diagnostic release the caller?

Each setup used V77's 24 successful transfers at a supplied 626 ms each. The sender timed out. The driver left one token and the sender reached the registered diagnostic. The normal replay history already contains an earlier report. To compare the first-report path, the test explicitly clears its flag immediately before the USB diagnostic. This does not demonstrate a natural flag reset.

| Prior report flag | Diagnostic queue | Result before the explicit resume control |
| --- | --- | --- |
| Set by earlier startup | No new report | Direct suspension. No diagnostic envelope needed. |
| Cleared for comparison | One slot, empty | Posted error value 29 and queued message 14. The caller suspended. |
| Cleared for comparison | One slot, full | Still blocked after 15 seconds. One supplied receive let the send finish. The same caller then suspended. |

The property post is accepted at the service boundary. The diagnostic queue send and receive run through the kernel. In both first-report cases, a separate receive drained message 14 after suspension. It did not execute the message body. Four channel messages remained queued, the manager lock stayed held and the late USB token remained available.

After those posts, the replay advanced by 1, 4,000, 15,000 and 180,000 ms in sequence. At each scheduler check both the startup poster and the setup caller remained suspended. There was no pending sender timer, registered alternate panic handler or setup continuation. Only the later explicit resume control let setup continue. These observations do not rule out an external supervisor.

### Check the actual queue before interpreting pressure

The separate startup test follows the diagnostic constructor through a request for **1,000 four-byte slots**, priority 31 and the message handler. The one-slot case above isolates blocking behavior. No evidence here places 1,000 messages in the live queue.

A separate receive fixture supplies the checked envelope layout. Both dispatch states select the same message 14 handler and request a 50 ms sleep. Execution stops before the sleep or any subsequent device access. No diagnostic payload was sent to a device.

### Independent recovery controls

The earlier supervision test ran again with 9,180 modeled timer interrupts across 20 suspended startup cases. None produced startup progress. The separate reset replay passed 20 supplied reboot requests, 20 task exceptions, 20 interrupt exceptions and eight registered controls. The FileMgr comparison still required an explicit resume to continue. These are separate startup fixtures. They do not connect a hardware watchdog to the USB wait or observe a physical reboot.

### Camera readiness review

| Question | Evidence this round | Decision |
| --- | --- | --- |
| Can setup expire while transfers succeed? | Yes under V77's controlled timing. Physical flag persistence and latency remain unknown. | Keep open on hardware. |
| Does the diagnostic independently recover setup? | A queue receive freed the send. The handler still suspended its caller. We observed no independent reset or watchdog action. | Keep recovery open. |
| Did this explain V7b? | The saved V7b and V7c comparison converged after the cache call across three seeds. The original card file remains unverified. | No causal claim. Do not repeat V7b. |
| What is the latest camera evidence? | The recorded V8b power-on marker remains the latest result. Its early and normal worker cases passed replay again. | No new camera trial. |

The checklist counts completed investigations. It does not express the probability of a safe boot. Priority evidence for another review is a bounded delay or real timing trace for the flag source, an independently verified recovery path, and resolution of V7b with the exact test artifact accounted for.

The recovery and historical comparisons used the retained local builds and the same private ROM as the replay.

```sh
python3 -B phase4/test_startup_supervision.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_reset.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_resume_control.py build/prism-v33 "$ROM"
python3 -B phase4/test_v7bc.py build "$ROM"
python3 -B phase4/test_v8a.py build/prism-v8b "$ROM" --v8b
```

### V78 validation

Each pass verified 64 menu starts and 12 worker starts. The 12 worker starts comprised eight controlled first reports and four repeats. Four sends waited for space. The test checked 48 later scheduler observations before the explicit resume controls. The separate dispatch test matched on three runs, including both state entries and the 1,000-slot creation request. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v78-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v78-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v78-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the checks without saving screenshots.

```sh
make prism-v78-test ROM="$ROM"
python3 -B phase4/test_startup_usb_recovery_review.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_diagnostic_dispatch.py build/prism-v33 "$ROM"
```

### V78 camera checklist

- [x] Compare first and repeated USB diagnostic paths and distinguish queue progress from independent recovery.
- [x] Verify the requested queue size, both dispatch states, blocked send, envelope drain and 48 scheduler observations.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Establish the source and timing of the two USB flags and check the diagnostic worker after its first sleep for a verified recovery path.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V77 USB deadlines during successful transfers

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v77-camera-checklist) · [8 simulator screenshots](replay/v77-display-observations.md)

**A pending USB setup timed out in replay while every controller transfer succeeded. At exactly 15 seconds, the order of completion and timer service determined the outcome.**

### Can the sender expire without a failed transfer?

Yes in the model. The setup caller posts message 24 and enters the actual timed wait. Each worker run first obtains an ordered trace from V76 in a separate emulator with the same private image. The driver consumes that trace with the operation, register and write value checked at every access. Time advances at the access boundaries while the sender has a live timer. No timeout result is supplied to the sender.

| Successful operations | Supplied cost each | Elapsed | Setup result |
| --- | ---: | ---: | --- |
| 12, valid on first attempt | 999 ms | 11,988 ms | Normal return |
| 24, one rejected status | 624 ms | 14,976 ms | Normal return |
| Same 24, completion first | 625 ms | 15,000 ms | Normal return |
| Same 24, timer first | 625 ms | 15,000 ms | Return 9, diagnostic |
| Same 24 | 626 ms | 15,024 ms | Return 9, diagnostic |
| 304, first valid status with delayed flags | 50 ms | 15,200 ms | Return 9, diagnostic |

In the last case each polling loop sees the wrong flag 146 times. The deadline is reached on access 300, with four accesses left. This uses the ordinary polling path, with no rejected word, missing interrupt or expired inner wait. The flag sequence and 50 ms cost were supplied for a boundary test. No measurement establishes that this combination occurs on a camera.

### What happened after expiry

The timer removed the sender from its wait. The driver completed and left a token. The DMA worker then ran and the sender reached diagnostic 0x20C. The repeat-report path suspended it. The manager still held its lock after four channel posts. An explicit resume allowed the replay to continue. That intervention only demonstrates the continuation path.

The two tie cases keep the timestamp fixed and change service order. A real interrupt schedule might prefer either order. The timer runs at the sampled boundaries, so the test does not measure a physical interrupt arrival between accesses or include unsupplied queue delays.

### V77 validation

Each pass verified 64 menu starts and 24 worker starts. Six timing profiles each covered four worker starts. Twelve setups returned directly. Twelve reached suspension and later received an explicit resume for comparison. All 96 channel messages were checked. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v77-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v77-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v77-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v77-test ROM="$ROM"
python3 -B phase4/test_startup_usb_nested_deadline.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V77 camera checklist

- [x] Compare the native setup deadline with cumulative successful accesses, status retries and flag polling.
- [x] Run both orders at 15 seconds, verify each timer transition and distinguish a late token from sender resumption.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Compare first and repeated timeout reports, follow diagnostic queue delivery and test for independent recovery.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V76 USB transfers through the controller worker

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v76-camera-checklist) · [8 simulator screenshots](replay/v76-display-observations.md)

**The controller waits one second per transfer. A missing interrupt still led to a callback in replay. Retaining the previous halfword forced a second status attempt.**

### Three waits at different levels

The manager waits up to 15 seconds for its USB message. For each register operation the driver requests five seconds. The controller worker itself requests one second. The replay uses the copied controller default, independent stacks for producer, worker and interrupt, and one queued descriptor at a time. The work queue is supplied as nonempty and both side queues as empty. Queue and semaphore services are checked at their boundaries.

| Input | Transfers | Observed result |
| --- | ---: | --- |
| First valid 2 | 12 | Enabled |
| Two wrong flag reads in each loop, then 1 | 16 | Disabled |
| Rejected 0x10001, then 2 | 24 | Enabled after retry |
| Error interrupt with low word 2 | 12 | Error logged, low half delivered and 2 accepted |
| No interrupt for high half after low half 2 | 24 | 0x20002 rejected, following 1 accepted |
| No interrupt for final acknowledgement | 12 | 2 still accepted |

### What the callback establishes

On the ninth transfer in the missing-read case, the test leaves the simulated data port alone and supplies a controller timeout. The worker logs the failure, clears the status and extracts the halfword from the port. The preceding read had left 2 there. The callback therefore returns 2 again, despite the missing interrupt. The driver combines the halves into 0x20002. This exercises a real retry decision under a retained-port assumption. A physical device could update or clear the port differently.

All 12 timely transfers at 999 ms each would use 11,988 ms before queue and scheduling costs. With 16 transfers, 938 ms each would take 15,008 ms. With 24, 625 ms each reaches the deadline. A late sender therefore need not imply a one-second controller timeout. The next test runs the timer against those cumulative costs.

### V76 validation

Each pass verified 64 menu starts. Per pass the test checked 6,400 descriptors and callbacks, 6,272 interrupt deliveries including 64 error indications, and 128 missing interrupts. All six cases returned the expected final status. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v76-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v76-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v76-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v76-test ROM="$ROM"
python3 -B phase4/test_startup_usb_bus_worker.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V76 camera checklist

- [x] Connect the USB producer to the queued controller worker and verify callback data after a missing interrupt.
- [x] Compare normal replies, an error interrupt, a missed high half and a missed acknowledgement.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the sender timer across each successful register access and compare both orders at the deadline.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V75 nested USB register waits

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v75-camera-checklist) · [8 simulator screenshots](replay/v75-display-observations.md)

**A successful USB sample needs at least 12 separate register waits. One rejected status followed by a valid reply needs 24. Each wait has its own five-second limit.**

### Where time can accumulate

The earlier replay supplied each register result. This run follows the pin check, register translation, descriptor submission and the halfword callback. Each access creates a zero-count semaphore, posts a request, signals event bit 4 and asks for 5,000 ms. The worker has no shared 15,000 ms allowance at these call sites. The sender has a separate deadline.

| Supplied status words | Misses before each flag | Accesses | Result |
| --- | ---: | ---: | --- |
| 2 | 0 | 12 | enabled |
| 1 | 1 | 14 | disabled |
| 0x10001, 2 | 0 | 24 | first word rejected, then enabled |
| 0, 3, 0, 1 | 0 | 48 | fourth word accepted |
| 3 four times | 1 | 56 | previous word retained, failure logged |

A clean attempt reads the first flag, writes its acknowledgement and four request values, reads the second flag, reads four result values and acknowledges the second flag. A missed flag adds another read. The loop limits count attempts. Multiplying the limits by a nominal delay would give no reliable camera timing.

### Deadline and error controls

Twelve equal intervals of 1,250 ms would consume 15 seconds. With one retry the same budget is exhausted at 625 ms per interval. These are arithmetic thresholds. Controller service and queue delays still need separate checks.

The enabled runs deliver the actual callback at the take boundary with a supplied result. Its upper half is deliberately nonzero. The disabled pin bypasses the sequence. In separate controls, take returns 0 and 2 skip the diagnostic. Return 9 reaches diagnostic 0x451. The harness supplies its return only to check cleanup, so it cannot establish that a suspended task wakes on its own.

### V75 validation

Each pass verified 64 menu starts. Five enabled cases per menu exercised 9,856 waits across 320 samples. All 64 disabled controls and 192 semaphore return controls matched. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v75-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v75-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v75-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v75-test ROM="$ROM"
python3 -B phase4/test_startup_usb_access_budget.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V75 camera checklist

- [x] Trace USB status through register submission, callback and per-access waits.
- [x] Compare the disabled pin, two poll flags, invalid words and three semaphore returns.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the queued transfers through the controller worker and check what reaches the caller on error or timeout.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V74 channel delivery during a USB wait

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v74-camera-checklist) · [8 simulator screenshots](replay/v74-display-observations.md)

**Four channel messages could queue while the USB sender held the manager lock. A timely USB completion let the manager drain them. After suspension, the same messages and a late completion left the sender stopped until explicit resume.**

### What can release the manager

The V73 completion now runs through the installed listener, the manager queue and its worker. The test starts with the manager processing message 4. It acquires the selector, sends USB request 24 and holds the manager lock across the wait. A supplied Ceres job completion finds a record with mask 16. It posts message 2 for channel 1 and then 0, requests a 1,000 ms sleep, then posts message 1 for channel 1 and then 0. Each packet has its own storage.

| Supplied schedule | Observation before dispatch | Outcome |
| --- | --- | --- |
| USB setup finished, run manager between pairs | Two messages, then two more | The manager consumed the pairs in order. |
| USB setup finished, defer both pairs | Four messages together | The same sequence and final state. |
| Sender waiting, channel posts 1,001 ms and 1 ms before deadline | Four messages pending. The USB wait and manager lock remain in place. | USB worker completed request 24 with 1 ms left. The wait returned 0. The manager released the lock and drained the queue. No completion remained. |
| Timer expired, sender suspended, USB worker finished, then channel posts | Four messages pending. The sender still holds the manager lock and one USB completion remains. | Checks at 1, 15 and 180 simulated seconds after expiry left the messages queued. The explicit resume control let the manager finish setup and drain them. One USB completion **still remained**. |

The USB wait and the selector are separate. While the sender was suspended the manager had released the setup envelope but still held its payload. Neither half of the channel pair completed setup. After dispatch, all five envelopes and their payloads had been released. The four channel turns took selector depth through 1, 2, 2 and 1. No second selector request was needed. Mode 2 and the registered timer were present after setup returned.

The simulated clock advances at chosen points. A real startup sequence could differ. In particular, the repeated diagnostic is present before the USB wait in the suspension case. The test does not establish that the same tasks and timing occur on a camera.

### V71 through V74 at a glance

| Report and screenshots | Starts per pass | What changed |
| --- | ---: | --- |
| [V71](replay/v71-display-observations.md) | 64 | The first matching slot owns initial and later notifications. |
| [V72](replay/v72-display-observations.md) | 64 | The active key gates acknowledgment. The two methods handle the copied value differently. |
| [V73](replay/v73-display-observations.md) | 64 | The channel change follows a supplied Ceres job completion. Submitting the job alone leaves it linked. |
| [V74](replay/v74-display-observations.md) | 80 | A held manager lock can coexist with four queued messages and one pending USB completion. |

Across four rounds, 272 starts per pass included 256 menu checks. Three passes yielded 816 starts and 768 verified menus. The galleries each keep eight menu captures. The screenshots verify stable display pixels. The worker assertions establish the state changes.

### Camera readiness review

| Evidence | Decision for a future test |
| --- | --- |
| V7b and V7c | The retained packages still converge in the offline restart comparison over three memory fill patterns. The original V7b card bytes are unknown. Keep V7b retired. No evidence links this USB scenario to the recorded hang. |
| V8a and V8b | Both retained marker tests passed their loader, task and negative controls offline. The V8b power-on recording supports the five pulses. Task reclamation, repeatability, later stock behavior and a clean shutdown still need separate evidence. |
| Startup map | The private zero-based import recorded one candidate. Both address views explain relative branches. The FE view alone resolves the checked absolute FE destinations. Five service veneers reach the expected copied RAM. Physical aliasing, lifetime of owned memory, earlier bootloader RAM and peer behavior remain open. |
| Recovery | No independent resume was observed in this schedule. Physical watchdog behavior was outside the test. A queued Ceres operation cannot be counted as a proven recovery mechanism. |

To repeat the retained build comparisons locally, use the private build archive and ROM from `platform/5DS.114`. The tests read the packages and run simulated controls. They do not produce a card image.

```sh
python3 -B phase4/test_v7bc.py build "$ROM"
python3 -B phase4/test_v8a.py build/prism-v8a "$ROM"
python3 -B phase4/test_v8a.py build/prism-v8b "$ROM" --v8b
```

The phase checklist moved from 123 of 167 at V70 to 131 of 171 at V74. Four investigation steps and four existing mapping items were completed. Forty items remain open. Before reconsidering hardware, the project still needs an independent review of the mapping and recovery evidence, a compatible minimal build with verified provenance, and an owner-approved plan for startup, abort and stock-operation checks. No new camera package was made.

### V74 validation

Each pass verified 64 menu starts and 16 worker starts. The menu cases ran both the V72 packet checks and the V73 job checks. Four worker schedules each covered both heaps under separate and combined sampling. They produced 64 channel deliveries. Four blocked senders returned with timely completions and four suspended senders required explicit resume in the test. The separate mapping test reproduced both address views on all three passes. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v74-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v74-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v74-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v74-test ROM="$ROM"
python3 -B phase4/test_startup_usb_channel_schedule.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_address_views.py build/prism-v33 "$ROM"
```

### V74 camera checklist

- [x] Run channel delivery through the live simulated manager before the deadline and after suspension, with the lock, worker and pending count checked together.
- [x] Compare both active queue schedules and verify the full ROM import, instruction transition, address references and three RAM copies.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the live origin of the manager setup request and whether its actual task can reach the 15-second deadline. Compare first and repeat diagnostic handling. Seek independent resume or reset evidence and a second mapping review.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V73 Ceres request and completion timing

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v73-camera-checklist) · [8 simulator screenshots](replay/v73-display-observations.md)

**The direct channel change belongs to a Ceres job completion. Submitting the job leaves it pending. With a matching record, explicit completion sends two pairs of manager messages around a sleep request.**

### Where the channel pair comes from

The V70 caller belongs to a Ceres job handler. The firmware labels the case as a request to reboot Ceres. The test checks three distinct steps, with no external device or transport.

| Step | Input or condition | Observed result |
| --- | --- | --- |
| Registered operation callback | Supplied response result 0 or 2 | Calls the installed service with job 31 |
| Same callback | Supplied result 1 or 3 | Calls the error helper and returns 1 |
| Job admission | State query zero and override bit clear | Signals the supplied waiter and leaves the list empty |
| Job admission | Nonzero query or bit 12 set | Links the job and attempts to allocate an eight-byte event |
| Completion of job 31 | No record with mask 16 | Removes the job. No sleep or channel delivery |
| Completion of job 31 | Slot 9 matches mask 16 | Removes the job. Posts message 2 to channels 1 and 0, requests 1,000 ms of sleep, then posts message 1 to channels 1 and 0 |

The test checks both directions of the links with two outstanding jobs, then completes them in either order. A neighboring tag selected only at completion takes the waiter branch. With the matching record, the two job 31 completions each produce a channel pair regardless of which job completes first.

### What happens without a reply

The admitted job is linked before event allocation. A supplied allocation miss reaches a diagnostic log and leaves the job linked at return. When allocation succeeds the temporary event contains the job pointer and one copied word. Both supplied event-service results leave the job linked after the temporary storage is released. **The test supplies completion separately**, including after the allocation miss as a comparison. No automatic retry or eventual completion follows from these observations.

### Relevance to camera testing

The traced caller is a registered operation path. No observed link connects an ordinary startup timeout to that operation or to the later completion. A sleep request and four manager posts provide evidence of a channel transition. They give no evidence that a stalled USB task or the camera recovers independently.

### V73 validation

Each pass verified 64 menu starts. Per pass the test made 256 operation callback comparisons and supplied 1,792 completions including 128 neighboring-tag controls. It observed 832 sleep requests and 3,328 ordered manager posts. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v73-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v73-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v73-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v73-test ROM="$ROM"
python3 -B phase4/test_startup_usb_ceres_job.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V73 camera checklist

- [x] Separate the Ceres operation callback, job admission and job completion from the direct listener and its record lookup.
- [x] Compare service return values, admission conditions, allocation failure, both completion orders and a neighboring job tag.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Run the Ceres completion through the manager queue while the USB sender is active, waiting or suspended. Compare the manager lock, pending count and selector state before and after explicit resume.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V72 queued property delivery and acknowledgment

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v72-camera-checklist) · [8 simulator screenshots](replay/v72-display-observations.md)

**The active property key gates acknowledgment. Both paths pass the last stored handle when the key matches. Path 5 updates channel state and path 6 calls the first registered owner.**

### Acknowledgment depends on the active key

V70 stopped at the acknowledgment entry. This test executes that entry, compares the manager's current key, and checks the arguments passed to the next service. Both producer callbacks receive four bytes for `0x80030017`. The handle stores run in both orders and the two packets are submitted before either is dispatched.

| Last handle stored | Active key | Path 5 service argument | Path 6 service argument |
| --- | --- | --- | --- |
| 57 | `0x80030017` | 57 | 57 |
| 58 | `0x80030017` | 58 | 58 |
| Either | `0x80030016` | No call | No call |

A supplied first post result of 1 leads to a second post service with the same packet. A result of 0 skips that service. Both paths reach the key check afterward. This establishes what the caller sends. It leaves open which registration the receiving service credits and whether the live system supplies different handles.

### Delivery and cleanup

The test flips the input word after each post. Each queued copy retains its original value. The task callback takes the supplied lock, reads the indexed object and calls the dispatch service. A simulator bridge checks the five arguments, then runs the selected firmware method on that packet. The bridge models a synchronous call and returns through the firmware's own cleanup path.

| Method | Checked effect |
| --- | --- |
| Path 5 | Saves the value at offset `0x70` and calls two services with mask 16. Value zero with bit 16 clear also invokes a separate callback. |
| Path 6 | Passes mask 16 and the copied value to the V71 lookup. The callback receives the context of slot 3. The saved word is unchanged. |
| Both | Release the copied payload inside the method. The task then releases the envelope and gives back the lock. |

Both packet orders ended with the same saved value under the supplied services. Neither test supplies a second property change between the two dispatches. The endpoints for path 5 and the path 6 record callback are service stops. These observations alone cannot establish a natural pair of manager channel messages.

### V72 validation

Each pass verified 64 menu starts. The 64 combinations per menu yielded 8,192 packets. The check observed 4,096 acknowledgment service calls and 4,096 fallback posts. Every dispatched method released its payload and every task callback released its envelope. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v72-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v72-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v72-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v72-test ROM="$ROM"
python3 -B phase4/test_startup_usb_property_delivery.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V72 camera checklist

- [x] Check both producer orders, acknowledgment gating, fallback posting, method dispatch and release of the copied channel data.
- [x] Compare both handle orders, both values and both mask states. Confirm each payload survives a changed input and is released before its envelope in the modeled dispatch.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Separate Ceres job submission from completion and check which step reaches the direct listener. Establish what that listener can change during a USB wait.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V71 channel record ownership and initial delivery

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v71-camera-checklist) · [8 simulator screenshots](replay/v71-display-observations.md)

**Registration immediately delivers current values to the first matching slot. Repeating the same mask leaves the old callback and context in place. Removing the first match transfers the next notification to the next matching slot.**

### Which callback receives the first value

The test uses the methods at indices 69, 70 and 71 of the same table that dispatches the property messages. The allocation method reserves a 76-byte record and clears it. Registration writes a one-based slot number, mask, callback and context. It then reads three values from the current state and dispatches the selected bits in order. Delivery scans from the start for each bit.

| Registration order, zero-based slots | Current value supplied | Destination observed |
| --- | --- | --- |
| Slot 9 accepts `0x51` | 11, 22, 33 for bits 1, 16, 64 | Slot 9 three times |
| Slot 3 accepts `0x10` | 22 | Slot 3 |
| Slot 5 accepts `0x11` | 11, 22 | Slot 5 for 11, **slot 3 for 22** |
| Slot 3 repeats `0x10` with a different callback | No initial delivery | Result 1, original callback and context retained |

For mask 16, the next deliveries went to slots 3, 5 and 9 as the earlier slots were removed. With all three removed there was no callback. Releasing an already removed record returned 1. A full table returned no record. After a supplied allocation failure at slot 3, the allocator continued to the next vacant slot, 5. Rebinding slot 3 from mask 16 to 64 stopped its mask 16 deliveries.

### What this changes for startup

A registration can produce a callback without a new peer update. Two records with the same bit can also have different effective owners as records are released. This is a reason to record the slots present at startup before inferring duplicate USB events from two subscriptions. The record callback takes a mask pointer and a value. The V70 direct helper uses a separate listener and a property structure. Its caller lies in a Ceres job handler, which still needs a separate trigger test.

### V71 validation

Each pass verified 64 menu starts. Across those starts the table admitted 768 allocations and 320 bindings. The test verified 512 initial deliveries and 256 subsequent callbacks, including their mask, value and context. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v71-display-observations.md) records identical display inputs under four controller schedules and both heap choices. State checks are recorded separately from the display comparison.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v71-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v71-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v71-test ROM="$ROM"
python3 -B phase4/test_startup_usb_record_owners.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V71 camera checklist

- [x] Trace channel record creation, overlapping registrations, first delivery, replacement and release through the indexed handlers.
- [x] Compare ten occupied slots, a failed allocation, duplicate masks, changed masks, repeated releases and callback arguments.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow queued paths 5 and 6 into their methods and check when the shared handle reaches acknowledgment. Trace the Ceres request that calls the direct listener.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V70 property producers and independent resumption

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v70-camera-checklist) · [8 simulator screenshots](replay/v70-display-observations.md)

**Two property lists overlap. A separate helper requests a one-second pause between channel changes. In the replay, timer checks and a DMA wake left the USB sender suspended.**

### Two queued paths

The property installer supplies two lists to the registration service. Both callbacks store their supplied handle in the same word. The replay delivers 57 and 58 in both orders. Each producer then acknowledges with the last value stored, even when the other callback supplied that value.

| Property | Supplied value | Path 5, ten keys | Path 6, three keys |
| --- | ---: | --- | --- |
| `0x80030016` | 1 | Packet | Packet |
| `0x80030017` | 0 | Packet | Packet |
| `0x80030019` | 16 | Packet | Outside the list |

The incoming four bytes are copied into a separate payload. The task post receives a 24-byte packet. The test checks its first four words, the payload value, the destination, the path number and the acknowledgment arguments. Allocation and task posting are supplied services. This establishes overlap in the lists. It does not show that both callbacks receive the same live update or that the two handles differ on a camera.

### A direct channel path

A separate helper looks for the first record with mask `0x10` among ten supplied records. The test puts a match in each position in turn, and also checks both a pair of matches and a no-match case. The helper calls the installed listener directly when it finds a match.

| Step | Receiver input | Manager posts in order |
| --- | --- | --- |
| First delivery | `0x80030017`, length 4, value 0 | Message 2 on channel 1, then channel 0 |
| Delay | Request to sleep for 1,000 ms | None |
| Second delivery | Same key and length, value 1 | Message 1 on channel 1, then channel 0 |

Without a matching record the helper made no delivery and requested no delay. The direct test stops at the manager post boundary. The V66 paired test used a supplied order. This helper produces the reverse order for that key. **Manager message 2 and USB30Drv command 2 are different operations.** The live caller and record population still need confirmation.

### What could wake the sender

The worker test starts with the V66 timeout and prior diagnostic. It compares completion just before the handler and completion after suspension, with both heap choices and both sampling schedules. Once the worker has finished and the sender is suspended, it advances the task timer service to six offsets from the same starting point.

| Supplied elapsed time | Observed state after dispatch |
| --- | --- |
| 1 ms, 3 s, 4 s, 10 s, 15 s and 180 s | The USB sender and earlier poster remain suspended. The pending count stays at 1. |
| Additional post of mask `0x10` to the live DMA event | The newer DMA worker wakes, clears the bit and sleeps again. The original worker remains on its own event. The sender is still suspended. |
| Explicit V66 resume control | The sender returns, reads status 2 and registers its timer. Cleanup then takes the completion with the worker first. |

The mode stayed zero before the explicit resume. There was no registered USB callback timer to deliver at 15 seconds. These are discrete service and dispatch checks. They leave physical elapsed time, other tasks, reset behavior and independent recovery open.

### V67 through V70 at a glance

| Round | Starts per pass | What the replay established |
| --- | ---: | --- |
| [V67 screenshots](replay/v67-display-observations.md) | 68 | All three registration groups include the selector reply. In the supplied replies the status byte mattered even when the low word differed from the request. |
| [V68 screenshots](replay/v68-display-observations.md) | 68 | The saved callback word can change before forwarding. Clearing the gate alone did not forward a duplicate value. |
| [V69 screenshots](replay/v69-display-observations.md) | 78 | With a pending completion and the same new reply, changing worker order changed which status the sender read and whether it sent request 27. |
| [V70 screenshots](replay/v70-display-observations.md) | 72 | The direct listener and queued paths have distinct delivery conditions. The tested timer and DMA activity did not resume the sender. |

The four rounds total **286 starts per pass**, including 256 verified menus. All three passes matched. The V70 direct listener controls run separately from the start count. The project checklist moved from 119 of 163 items at V66 to 123 of 167 at V70. Each round recorded one completed step and carried the remaining questions forward. The number of open items stayed at 44.

### V70 validation

Each pass verified 64 menu starts and 8 worker starts. The producer controls checked 640 packets. Eight worker starts covered 48 clock checks and eight additional DMA wakes before the explicit comparison. A separate receiver test used 12 record configurations without starting the camera application and verified 11 sleep requests and 44 ordered manager posts. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v70-display-observations.md) records identical display inputs under four controller schedules and both heap choices. Worker checks run separately from the display checks.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v70-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v70-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v70-test ROM="$ROM"
python3 -B phase4/test_startup_usb_recovery_checks.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_usb_direct_listener.py build/prism-v33 "$ROM"
```

### V70 camera checklist

- [x] Compare both property producers, the direct channel path, timer dispatch and a live DMA wake before explicit resume.
- [x] Check both handle orders, ten possible matching records, a no-match control and the two completion orders.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Identify what invokes the direct channel helper, which records are present and where paths 5 and 6 deliver their queued data. Check acknowledgment ownership, natural ordering and any independent resume or reset source.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V69 USB completion reuse and mode selection

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v69-camera-checklist) · [8 simulator screenshots](replay/v69-display-observations.md)

**The next USB selection could use a completion left by cleanup. With the same new reply of 1, the sender selected mode 2 when it ran first and mode 1 when the worker ran first.**

### What crosses the cleanup boundary

V66 left one completion pending when the sender finished cleanup before the worker processed request 25. These tests continue from the same run, including the timeout, registered diagnostic, sender suspension and **explicit** resumption. They keep the task, queue, semaphore and driver records. No test writes a pending count or the mode to simulate the next result.

The driver still reports status 2 after cleanup, while the selected mode has cleared to zero. The next operation puts a second request 24 in the third queue slot. The test changes the order of the sender and worker, then observes the new selection through timer registration.

| Completions before new 24 | Worker relative to take | New reply | Status read | Follow-up 27 | Mode at timer registration | Final status | Pending at end | Starts |
| ---: | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 0 | Before | 2 | 2 | No | 2 | 2 | 0 | 4 |
| 1 | After | 2 | 2 | No | 2 | 2 | 1 | 4 |
| 1 | After | 1 | 2 | No | 2 | 1 | 1 | 4 |
| 1 | Before | 1 | 1 | Yes | 1 | 1 | 0 | 2 |

The last two rows share the combined-sampling cases on both heaps. The third row also includes the two separate-sampling cases. A late status of 1 did not change the already registered mode during the observed worker turn. With an earlier status of 1 the sender queued request 27, consumed its completion and registered mode 1. The worker freed every dispatched request. Activity returned to its starting value, including one outstanding activity in the combined case.

### Readback controls

Five comparisons per menu start cover both directions between 1 and 2, repeated 2, four unsuccessful polls from 2 and a disabled input from 1. The last two retained the previous status. The service inputs are explicit. A subsequent independent mode update, real controller timing and startup entry into this sequence remain open.

### V69 validation

Each pass verified 64 menu starts and 14 worker starts. The menu checks compare 320 pairs of status reads. The main worker test follows 12 selections in three groups of four. The companion test repeats the changed reply with the opposite worker order in both combined-sampling heap layouts. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v69-display-observations.md) records identical display inputs under four controller schedules and both heap choices. Worker checks run separately from the display checks.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v69-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v69-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v69-test ROM="$ROM"
python3 -B phase4/test_startup_usb_reuse_completion.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_usb_fresh.py build/prism-v33 "$ROM"
```

### V69 camera checklist

- [x] Follow the pending completion into the next selection and compare both orders with the same controller reply.
- [x] Check the status at the take, message 27, timer mode, envelope release, lock and remaining completion count.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Check timed dispatch and worker activity for independent sender resumption. Trace both manager property registrations and the direct listener path.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V68 callback gates and output state

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v68-camera-checklist) · [8 simulator screenshots](replay/v68-display-observations.md)

**A callback saved zero while its output stayed at one. Clearing the first gate left the next identical delivery silent. A fresh saved value allowed the change through.**

### Which values control forwarding

V66 supplied three service results. This test executes the getters and the output setter using the same zero input that the registered manager callback received. It varies five independent binary inputs. The downstream notification service remains a checked boundary.

| Saved before | Applied before | First gate | Combinations per menu | Result |
| --- | --- | --- | ---: | --- |
| 0 | Either | Either | 16 | Returns before the checks. The applied word stays unchanged. |
| 1 | 0 | Either | 8 | Saves zero. The applied word already matches. |
| 1 | 1 | 1 | 4 | Saves zero. The first gate stops forwarding. |
| 1 | 1 | 0 | 4 | Stores zero in both words and the output. Calls the notification service with `(3, 24, 0, 0)`. |

The last two inputs vary independently in each row. For input zero they can change which getters run without changing the observed output. All combinations start with a separate output word of 1, which the test reads back using the stock getter. These are independent controls, not a frequency estimate.

### Three manager deliveries

The worker test retains the setup, release, retry and manager checks from V66. It then sends message 8 three more times using the timer entry. The first two deliveries share both callback words without reinitialization.

| Delivery | State supplied before dispatch | Reads and write | Saved, applied, output after |
| --- | --- | --- | --- |
| 1 | Saved and applied both 1. First gate 1. | Reads only the first gate. | 0, 1, 1 |
| 2 | Only the first gate changes to 0. | No getter or setter runs. | 0, 1, 1 |
| 3 | The test explicitly restores saved to 1. | Reads all three gates, stores 0 and sends one notification. | 0, 0, 0 |

Mode and the first manager field stayed at 2. The second field and selector count stayed at zero. The lock was available after each delivery. The last row is a comparison control. We have not seen that transition occur independently on hardware.

### V68 validation

Each pass verified 64 menu starts and 4 worker starts. Each menu ran 32 combinations. Four of the 32 reached the notification service, giving 256 notifications across 2,048 combinations. The four manager starts added twelve message 8 deliveries. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v68-display-observations.md) records identical display inputs under four controller schedules and both heap choices. Worker checks run separately from the display checks.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v68-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v68-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v68-test ROM="$ROM"
python3 -B phase4/test_startup_usb_forwarding.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V68 camera checklist

- [x] Trace the three callback getters and the output setter for input zero.
- [x] Compare a gated delivery, a repeated value and a fresh saved value in the running manager.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Follow a pending completion into the next USB selection. Compare unchanged and changed controller replies, then check independent resumption and property delivery.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V67 selector registration and reply matching

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v67-camera-checklist) · [8 simulator screenshots](replay/v67-display-observations.md)

**All three group lists include the selector reply. In the replay a status-zero reply completed the wait even when its low word described the opposite operation.**

### Which registration includes the reply

The single-key helper and the group installer both supply the same receiver and handle callback. The single-key helper selects only `0x80040052`. The group installer chooses a list using the three low input bits. Each call below starts with its own mask.

| Mask in decimal | Word count | First key |
| --- | ---: | --- |
| 0 | 0 | No registration |
| 1 or 5 | 40 | `0x80020009` |
| 2, 3, 6 or 7 | 44 | `0x80020009` |
| 4 | 41 | `0x80020009` |

All three lists include `0x80030019` at zero-based index 29 and omit `0x80030016` and `0x80030017`. The registration service stops at its call boundary. The test compares every copied word and then calls the handle callback twice with 57 and 58. The second delivery replaces the first.

A separate static review found another installer with two overlapping lists for the manager inputs. The startup caller passes the same argument to the earlier installer and then to the manager installer. Their call order alone does not determine when a worker can run.

### What the receiver uses

After the four V66 waits, each additional request starts with its normal event clear. The supplied response arrives during the change service, before the wait. The test verifies the outgoing word, receiver store, acknowledgment, event history, wait result and selector count.

| Request | Response | Wait | Decision | New count |
| --- | --- | ---: | ---: | ---: |
| Acquire | `0x41000000` | 0 | 0 | 1 |
| Release | `0x4100005F` | 0 | 0 | 0 |
| Acquire | `0x41010000` | 0 | 1 | 0 |
| Acquire | `0x41020000` | 0 | 0 | 1 |
| Release | `0x4101005F` | 0 | 1 | 1 |
| Release | `0x4102005F` | 0 | 0 | 0 |

The acquire request uses low word `0x005F`. Release uses zero. In these six cases the receiver distinguished the status byte despite the opposite low word. The replay starts at property delivery and cannot tell us whether the producer filters or serializes those replies.

### V67 validation

Each pass verified 64 menu starts and 4 worker starts. The registration test exercised 512 group choices, 64 one-key registrations and 128 handle deliveries. Four continuations of the V66 property test checked 24 additional replies. The first pass, repeat and checkout pass matched. The capture check also rejected a changed PNG, a missing image, an extra file and a renamed file. The [gallery](replay/v67-display-observations.md) records identical display inputs under four controller schedules and both heap choices. Worker checks run separately from the display checks.

| First poll ready, nested heap | Queued timeout, default heap |
| --- | --- |
| ![Shoot Preferences with early readiness](replay/v67-nested-ready.png) | ![Shoot Preferences after the timeout](replay/v67-fallback-timeout.png) |

From `platform/5DS.114`, use Python 3.10 or later, Unicorn 2.1.4 and the pinned V33 package. Set `ROM` to the private 1.1.4 ROM1 path. Use a fresh directory for `CAPTURES`. The Make target runs the test without saving screenshots.

```sh
make prism-v67-test ROM="$ROM"
python3 -B phase4/test_startup_usb_routes.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V67 camera checklist

- [x] Check the selector registration lists, saved handle and receiver decisions for both directions.
- [x] Run all eight low-bit masks and compare status bytes 0, 1 and 2 using the inherited wait and event.
- [x] Compare the three passes, eight screenshots, V33 inputs and both README charts.
- [ ] **Next offline.** Trace the callback getters and output write when saved and applied values differ. Follow the next USB selection and check the two property producers, actual reply timing and independent resumption.
- [ ] Verify real property timing, peer retries, USB30Drv command 2 and independent sender or FileMgr resumption.
- [ ] Resolve original worker wake-up, activity release, DMA freshness, sector and cache visibility, arbitration and pending writes.
- [ ] Confirm drive and file readiness, key 2, independent `0x80` and `0xC00` completion, overlap and abort handling.
- [ ] Review watchdog and reset evidence, callback capacity, GUI record lifetime, memory and display ownership.
- [ ] Resolve V7b and obtain a separate recovery review before considering a camera trial. V8b remains the latest hardware observation.

Codex assisted with offline analysis, tests, screenshots, progress tracking and documentation for the personal forks. The V33 package remains unchanged. No camera, SD card or upstream action was taken.

## V66 callback decisions and late completions

**December 30, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v66-camera-checklist) · [8 simulator screenshots](replay/v66-display-observations.md)

**The late USB completion did not wake the suspended sender.** V65 stopped at diagnostic entry. V66 continued into the registered handler, which suspended the task. Completing request 24 before or after suspension left one completion pending. The sender continued only after an explicit resume in the test.

**The callback can finish while DMA activity remains outstanding.** Under the supplied schedule, a property reply with status byte 1 caused message 8 to repeat. A later reply cleared the selector count and reached the registered callback. Combined sampling still left one DMA activity outstanding. The two counts serve different operations.

### Selector 2 and the three-second wait

The menu test exercises the decision that V65 supplied as a service result. Each of 64 verified menu starts covers 14 inputs. Each row below starts with a fresh set of words. The two adjacent words are listed in address order.

| Decision | Starting count | Adjacent words | Observed result |
| --- | ---: | --- | --- |
| Acquire | 0 | 0, 0 | Request `0x4100005F`. A successful reply with status 0 raises the count to 1. A timeout or status 1 leaves it at 0. |
| Acquire | 1 | 0, 0 | Raise to 2 without a request. |
| Acquire | 0 | 1, 0 or 0, 1 | Raise to 1 without a request. |
| Release | 0 or 2 | 0, 0 | Stay at zero or decrement to 1 without a request. |
| Release | 1 | 1, 0 | Drop to zero without a request. |
| Release | 1 | 0, 1 | Request `0x41000000`. A successful reply with status 0 clears the count. |
| Release | 1 | 0, 0 | Request the same word. A timeout or status 1 retains the count. Successful waits with status 0 or 2 clear it. |

The first set of tests supplies the wait result and reply byte. A separate test uses the stock receiver, event operations, task waiter and timer service. It supplies the property delivery and its timing. The property event is distinct from both DMA events.

1. The receiver stored all four test words. A word starting with `0x40` left the flag clear. Words starting with `0x41` set the event flag with mask `0x01` and copied bits 23–16 to the result word.
2. Each request cleared the flag with mask `0x01` before requesting a four-byte change to `0x80020009`. An early acquisition reply set the bit before the wait. An early release reply with status 1 did the same. Both waits returned 0, but the release decision returned 1.
3. With the task blocked, expiration at 3,000 ms removed the waiter. A status-0 reply delivered after expiry but before dispatch set the bit. The resumed wait still returned 9 and the selector count stayed at 1.
4. The following release cleared the bit and blocked again. A status-2 reply 1 ms before its deadline completed the wait with result 0 and cleared the count.

The 3,000 ms event wait, 15,000 ms USB completion wait, separate 15,000 ms callback delay and 4,000 ms idle timer have different owners. The tests vary one order at a time.

### Manager messages and the registered callback

The simulator uses the installer segment that registers the target, the state machine and worker from V65, and a separate manager lock. It supplies the initial records, enable conditions and service results. With property `0x80030016` set to 1, the manager queues message 4. The selected setup path acquires selector 2 before sending USB request 24. The manager holds its lock across these operations. The driver selects mode 2, registers the timer, then the manager sets its first field to 2.

The two manager fields below are at offsets `+0x0C` and `+0x10`. Their initial values are zero. The test invokes the registered timer entry at the nominal delay. The later callback invocations are explicit controls.

| Input | First field | Second field | Effect |
| --- | ---: | ---: | --- |
| Message 4 completes | 2 | 0 | Selector count 1, USB mode 2 |
| Message 8, release reply status 1 | 2 | 0 | Requests a 100 ms sleep, queues 8 again and keeps the count at 1 |
| Reposted 8, release reply status 0 | 2 | 0 | Drops the count to 0 and calls the registered target with 0 |
| Channel 1 message 1, then 1 again | 2 | 1 | Only the first delivery changes the field |
| Channel 1 message 0 | 2 | 2 | The next timer control skips the selector decision and calls the target |
| Channel 1 message 2 | 2 | 0 | The final timer control sees zero count and calls the target without another property request |

The first target call starts with two supplied previous values of 1. It updates both to 0 and reaches one downstream notification with arguments `(3, 24, 0, 0)`. The next two calls see an unchanged first value and return before forwarding. The immediate service results and the zero auxiliary handle are controlled. Sleep requests are recorded without advancing wall time.

#### When a repeated value stops early

Five more calls per start isolate the registered target with input 0. These are direct controls outside the manager queue. “Saved” and “applied” describe two words in the simulator. The service results are supplied in call order.

| Saved, applied before | Service results used | Saved, applied after | Forwarded |
| --- | --- | --- | --- |
| 1, 0 | None | 0, 0 | No |
| 1, 1 | 1 | 0, 1 | No |
| 0, 1 retained from the previous row | None | 0, 1 | No |
| 1, 1 | 0, 1, 0 | 0, 0 | Yes |
| 1, 1 | 0, 1, 1 | 0, 0 | Yes |

The second call saved 0 before its first service returned 1. The third call used the resulting state without resetting either word. Even with all service results now set to 0, the duplicate returned at the first comparison. It never consulted a service. In the final two controls both values of the third result allowed forwarding for input 0. What produces these service results during startup remains open.

### Paired channel delivery

The isolated controls above omit partner messages. The second manager test starts at the registered listener and lets it enqueue both packets before the worker runs. Each packet has its own envelope and payload. The order of property inputs is supplied.

| Input | Manager queue in delivery order | Result |
| --- | --- | --- |
| `0x80030016 = 1` | 4 on channel 0 | Acquires selector 2 and completes USB request 24. |
| `0x80030017 = 1` | 1 on channel 1, then 1 on channel 0 | The first message sets the second field to 1. The partner releases the selector count. |
| `0x80030019 = 0x10` | 0 on channel 1 | The second field becomes 2. |
| `0x80030017 = 0` | 2 on channel 1, then 2 on channel 0 | Clears the second field. The partner requests acquisition. A supplied status 1 causes one sleep request and one repost of 2 on channel 0. Status 0 then raises the count to 1. |
| Explicit timer entry | 8 | Releases the selector count. |
| `0x80030016 = 0` | 5 on channel 0 | Clears the first field, enters cleanup and sends USB request 25. Mode stays 2 until completion, then clears. |

These manager messages use a different queue from USB30Drv. The sender of **USB30Drv command 2** is still unidentified. Neither the property inputs nor their timing were observed on a camera.

### Late completion and cleanup

The test lets the 15,000 ms wait for request 24 expire first. It supplies a priority-24 sender in the next unused task record so the native task lookup can resolve its handle. The earlier startup diagnostic has already been published. This repeat path skips publication and suspends the current sender.

The worker finishes either before the sender reaches the handler or after the task has been suspended. In both cases the worker frees the request, driver status becomes 2 and the newer DMA worker clears its event. The sender remains suspended with mode 0, no registered callback timer and one pending completion. The first DMA event receives no writes.

Only the explicit resume control takes the sender through the diagnostic return. It reads status 2, selects mode 2 and registers the callback timer. The completion count is still 1. The test then calls cleanup, which sends request 25 and waits on the same completion handle.

| Request 24 completes | Request 25 worker runs | Count just before cleanup take | Count after both finish | Starts |
| --- | --- | ---: | ---: | ---: |
| Before suspension | Before take | 1 | 0 | 4 |
| Before suspension | After take | 1 | 1 | 4 |
| After suspension | Before take | 1 | 0 | 4 |
| After suspension | After take | 1 | 1 | 4 |

When the worker goes first, it signals an already pending completion and the count remains 1 until the take. When the take goes first, cleanup returns with request 25 still queued. The worker's later signal leaves a completion pending. Both takes return success. These are balanced test cases across both heaps and both sampling schedules. They do not establish relative frequency on hardware.

The selector reply event has an explicit clear before the next request. In these USB runs the pending semaphore completion survives the diagnostic return until cleanup takes it. Independent resumption, what the next operation does with a remaining completion and physical scheduling remain open.

### V66 validation

| Test | Starts per pass | Observations per pass |
| --- | ---: | --- |
| `usb_decision` | 64 | 896 decisions and 512 property requests after verified menus |
| `usb_reply` | 4 | 32 receiver deliveries, 16 requests, eight blocked waits and four expirations |
| `usb_session` | 4 | Four setups, four reposts, 12 manager calls to the target and four forwarded changes, plus 20 direct target controls |
| `usb_channels` | 4 | 20 property inputs, 36 deliveries, four repeated acquisitions and four cleanups |
| `usb_late` | 16 | 16 suspensions and explicit resumes, eight pending completions after cleanup |
| **Total** | **92** | **64 verified menu starts per pass** |

| Nested heap, first poll ready | Default heap, final transaction timeout |
| --- | --- |
| ![Shoot Preferences after selector decisions with a ready controller](replay/v66-nested-ready.png) | ![Shoot Preferences after selector decisions with a queued timeout](replay/v66-fallback-timeout.png) |

The [eight simulator screenshots](replay/v66-display-observations.md) come from the decision test. The display inputs are fixed, so the menu pixels match even when the controller schedules differ. Queue, event, task and callback results are checked separately.

All five tests matched across two passes and a third run from the checkout. Negative checks rejected 172 altered observations, eight image substitutions and missing, extra or renamed captures. The V65 callback fixture now exposes its manager setup for reuse. Its original test output matched. The two V65 parent trees, 7,334 earlier starts from V34–V65, 326 prior screenshots and 52 inherited groups matched the saved evidence. The eight V33 files matched three saved builds. The verifier rejected eight single-file corruptions.

### Reproduce V66

Run from `platform/5DS.114` with Python 3.10 or later, Unicorn 2.1.4, the pinned V33 package and the private EOS 5DS 1.1.4 ROM1. Set `ROM` to its local path and `CAPTURES` to a fresh directory path for each pass.

```sh
make prism-v66-test ROM="$ROM"
# Individual commands with screenshot collection
python3 -B phase4/test_startup_usb_decision.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_usb_reply.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_usb_session.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_usb_channels.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_usb_late.py build/prism-v33 "$ROM"
# Supplementary check with five independent fixtures
python3 -B phase4/test_usb_observations.py build/prism-v33 "$ROM"
```

The supplementary test uses five additional starts outside the 92-start total. It restores every altered observation before execution continues.

### V66 camera checklist

- [x] Trace the selector-2 counter, property requests, response byte and timed event waits.
- [x] Follow both manager fields through isolated and paired deliveries, registration, retry and cleanup.
- [x] Verify changed and repeated values at the registered callback target, including separate saved and applied values.
- [x] Follow the diagnostic to sender suspension and compare both worker orders around an explicit resume and cleanup.
- [x] Repeat the five tests, compare both galleries and the README progress bars, validate earlier results and recheck V33.
- [ ] **Next offline work.** Trace the sources and timing of the three manager properties and the selector reply. Identify the callback service results when the saved and applied values differ. Check request correlation and what happens to a pending completion on the next operation. Identify any independent sender resume and the source of USB30Drv command 2.
- [ ] Check independent shutdown, cancellation, FileMgr resumption, original worker wake-up and release of the retained activity.
- [ ] Check full subscriber registration, natural report order, peer responses and retries.
- [ ] Resolve controller arbitration, reply ownership, physical DMA freshness, data after timeouts, sector lookup, media update conditions and cache visibility.
- [ ] Resolve drive status, file mode, prepare timing, independent `0x80` and `0xC00` completion, key 2 format, overlap and abort acknowledgment.
- [ ] Check independent watchdog and reset evidence, lost events, GUI record reuse, callback capacity, media writes, live memory and LCD lifetime.
- [ ] Review the V7b incident and define recovery and abort criteria before any separately authorized trial. V8b remains the latest hardware milestone.

Codex assisted with offline analysis, tests, validation, simulator screenshots, progress tracking and documentation for both personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V65 USB completion and recovery

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v65-camera-checklist) · [8 simulator screenshots](replay/v65-display-observations.md)

**The sender can see two outcomes at the same simulated time.** When the worker completed first, the sender consumed the completion and selected mode 2. When the deadline ran first, the sender reached a diagnostic with one completion still pending. The worker finished in both cases. The replay controls the order and stops at diagnostic entry.

**There are two separate 15-second intervals.** The first limits a wait for a USB request. Only after mode selection returns does the caller register the second timer. Its callback posts message 8 to another queue. That message can repeat. None of the paths tested here released the activity left by combined sampling.

### Status reads

After the V33 Shoot Preferences menu, the simulator supplies the pin and register reads for six independent decisions. Each starts with busy clear and a distinctive previous status of 7. The reader uses the full word built from registers 25 and 26. The other two register values stay fixed.

| Supplied replies in order | Return | Busy | Stored status |
| --- | ---: | ---: | ---: |
| 1 | 0 | 0 | 1 |
| 2 | 0 | 1 | 2 |
| `0x10001`, 2 | 0 | 1 | 2 |
| 0, 3, 0, 1 | 0 | 0 | 1 |
| 3, 3, 3, 3 | 1 | 0 | 7 |
| Pin low, no register reads | 0 | 0 | 7 |

A low pin and a valid reply can both return zero. Only the valid reply replaced the previous status. Four invalid replies reached a log call and returned 1. The test distinguishes the two polls by supplying the other flag before the expected one. The `0x4000` poll uses a limit of 10,000. The `0x2000` poll uses 10,000 initially and 100,000 on retries. These are loop limits. No physical elapsed time was measured.

The 64 starts vary the heap, ARM or Thumb entry, event order, notice kind 0 or 14 and four controller schedules. Each executes all six sequences, totaling 384 decisions, 768 reply words and 1,536 calls to the polling routine.

### USB requests and waits

The remaining tests start from two earlier sampling schedules and both heap layouts. Combined sampling leaves one activity outstanding. Separate sampling reaches zero with an idle timer pending. The tests run the stock queue and semaphore code with extra table records, allocated memory and separate stacks supplied by the fixture. They enter setup directly, enable the outer gate and supply two zero service returns to select this path. Natural USB detection and task creation are outside the test.

The creation sequence sets up a lock with one token, a completion semaphore with none and a ten-entry queue. In the first schedule, the test switches stacks just after each send. The worker receives the 12-byte request, processes it and frees it before the sender takes the completion.

| Reply during request 24 | Selection messages | Mode | Cleanup message |
| --- | --- | ---: | ---: |
| 1 | 24, 27 | 1 | 25 |
| 2 | 24 | 2 | 25 |
| 0, 0, 0, 2 | 24 | 2 | 25 |

For 27 the test supplies a low pin on the second read. The first status remains 1. The lock take uses 180,000 ms. The completion waits for 24 and 27 each use 15,000 ms. Cleanup waits 10,000 ms for 25. All 28 completion takes returned zero with no remaining token. The tests check message order, queue slots, lock and completion counts, status, timer registration and release.

Request 24 signals bit 16 on the newer DMA worker's event. The worker wakes, clears the bit and waits again. The original event receives no writes. The USB gate suppresses a new idle timer on the return to zero. Explicit cleanup cancels the newly registered 15-second timer, clears the driver gate and idle inhibition, sends 25 and clears the selected mode. This sequence by itself leaves the 4-second idle timer unarmed.

### Two orders at the same deadline

A second schedule puts a supplied priority-24 sender to sleep on the empty semaphore before running the USB task. The test checks its wait links and exact due time. At that time it delivers the worker turn and timer service in each order. The priority-21 DMA worker runs before the sender resumes in both cases.

| First at 15,000 ms | Wait result | Completion left | Driver status | Mode | Last observation |
| --- | ---: | ---: | ---: | ---: | --- |
| Worker | 0 | 0 | 2 | 2 | The sender registers the separate 15-second timer. |
| Timer | 9 | 1 | 2 | 0 | The sender reaches the diagnostic with argument `0x20C`. No callback timer has been registered at this point. |

Each row matched four times. No simulated time passes inside the worker turn. The diagnostic body, later handling of the token and whether either ordering occurs in normal startup remain open.

### Cleanup and the second end call

The other caller of the shared end first runs cleanup. In four controls with no saved operation, the end sent no signal. In four more cases the test paused a mode-2 operation just after its begin. Both saved and held flags survived cleanup, even though mode was now zero. The shared end cleared both flags and signaled the newer worker.

Only the two separate-sampling runs with that saved operation requested the 4,000 ms idle timer. Combined sampling returned to one outstanding activity. The interrupted operation is an explicit control. This does not show that the two operations normally overlap.

### What the callback delivers

The test checks both callback slots at timer registration, advances simulated time by 15,000 ms and invokes the registered entry explicitly. It supplies a manager and separate queue. The constructor and dispatch routines use the stock state table. The callback sends a 16-byte envelope carrying message 8 and a 24-byte payload. The receiving task delivers the payload to the handler in state 0. The two fields below are byte offsets in the manager.

| `+0x0C` | `+0x10` | Supplied decisions | Observed result per invocation |
| ---: | ---: | --- | --- |
| 2 | 0 | 1, 1, 0 | Two sleep requests and two reposts, then the optional callback check |
| 1 | 0 | 1 | One sleep request, no repost or optional callback check |
| 2 | 1 | Skipped | Immediate optional callback check |
| 2 | 0 | 0 | Immediate optional callback check |

The handler requests 100 ms of sleep before each check for a repost. The test records the request without advancing time. Four controls share the nominal timestamp in each run. They represent separate inputs, with 16 explicit invocations, 24 deliveries and 8 reposts overall. The optional callback pointer is zero. The queue drains, the selected mode remains 2 and neither the activity count nor the idle timer changes. This establishes no independent recovery.

### V65 validation

| Test | Starts per pass | Checks |
| --- | ---: | --- |
| `usb_status` | 64 | Six decisions after each verified menu, with both polling limits checked |
| `usb_exchange` | 4 | 12 mode selections, 12 cleanups, 28 messages and 28 completion takes |
| `usb_pending` | 8 | Four successful handoffs and four timeout diagnostics |
| `usb_close` | 4 | Eight cleanup paths, four saved ends and two idle timer requests |
| `usb_callback` | 4 | 16 explicit callback entries, 24 deliveries and eight reposts |
| **Total** | **84** | **64 verified menu starts per pass** |

| Nested heap, first poll ready | Default heap, final transaction timeout |
| --- | --- |
| ![Shoot Preferences after the status checks with first-poll readiness](replay/v65-nested-ready.png) | ![Shoot Preferences after the status checks with a queued timeout](replay/v65-fallback-timeout.png) |

The [eight simulator screenshots](replay/v65-display-observations.md) come from the status test. All show the same menu because display inputs stay fixed. Separate assertions check driver state, message contents, task selection, timers and completion counts.

All five tests matched over two passes and a third run from the checkout. Negative checks rejected 57 altered observations, eight image substitutions and missing, extra or renamed captures. Both V64 parent trees, 7,250 earlier starts from V34–V64, 318 earlier screenshots and 52 inherited groups matched the saved evidence. All eight V33 files matched three saved builds. The verifier rejected eight single-file corruptions.

### Reproduce V65

Run from `platform/5DS.114` with Python 3.10 or later, Unicorn 2.1.4, the pinned V33 package and the private EOS 5DS 1.1.4 ROM1. Set `ROM` to its path and `CAPTURES` to a fresh directory path for each pass.

```sh
make prism-v65-test ROM="$ROM"
# Individual commands with screenshot collection
python3 -B phase4/test_startup_usb_status.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_usb_exchange.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_usb_pending.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_usb_close.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_usb_callback.py build/prism-v33 "$ROM"
```

### V65 camera checklist

- [x] Trace driver status reads, retry limits and the low-pin and invalid-reply paths.
- [x] Connect mode selection, queue delivery, worker dispatch, completion takes and cleanup. Compare both orders at the deadline.
- [x] Follow the second end with and without a saved begin. Check both DMA events and the outstanding count.
- [x] Follow the registered timer to message 8 and check reposts. Review the 26 direct sites for a sender of 2.
- [x] Repeat the five tests, check both galleries, compare prior results and recheck V33.
- [ ] **Next offline work.** Trace the manager fields, decision service and optional callback registration. Follow the diagnostic and pending completion. Find what initiates setup, whether the ordering occurs naturally and whether another path sends 2.
- [ ] Check independent shutdown, cancellation, FileMgr resumption, original worker wake-up and release of the retained activity.
- [ ] Check full subscriber registration, natural report order, peer responses and retries.
- [ ] Resolve controller arbitration, reply ownership, physical DMA freshness, data after timeouts, sector lookup, media update conditions and cache visibility.
- [ ] Resolve drive status, file mode, prepare timing, independent `0x80` and `0xC00` completion, key 2 format, overlap and abort acknowledgment.
- [ ] Check independent watchdog and reset evidence, lost events, GUI record reuse, callback capacity, media writes, live memory and LCD lifetime.
- [ ] Review the V7b incident and define recovery and abort criteria before any separately authorized trial. V8b remains the latest hardware milestone.

Codex assisted with offline analysis, tests, validation, simulator screenshots, the progress chart and documentation for both personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V64 grouped reports and USB driver signals

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v64-camera-checklist) · [8 simulator screenshots](replay/v64-display-observations.md)

**A matching sample can be old.** In the resumed sweep, the comparison accepted all 128 initial blocks when the emulator signaled completion without writing any new bytes. An unchanged bad word also survived 127 partial transfers. The two results held both with first-poll readiness and after five misses. Actual DMA contents remain unknown.

**The group 4 report can arrive before a request in the simulator.** The receiver accepted the supplied value even before either drive update, and again with an unsent request in the queue. This leaves peer behavior and the timing of an actual response open.

### All 26 fields of the grouped report

The test enters the group 2 item 13 listener after the V33 menu. The descriptor walk processes a 39-byte body followed by a trailer. This table uses decimal byte offsets and item numbers in the order consumed.

| Body bytes | Group and items | Observed interpretation |
| --- | --- | --- |
| 0–2 | 1 · 51 | Three bytes, least significant first |
| 3–5 | 1 · 32, 33, 34 | Three one-byte values |
| 6–11 | 1 · 35, 36, 37 | Three pairs, most significant byte first |
| 12–15 | 1 · 55, 46, 44, 61 | Four one-byte values |
| 16–19 | 1 · 66, 67, 70, 68 | Four one-byte values resolved through a linked list |
| 20–22 | 3 · 12, 13, 14 | Three one-byte values |
| 23–29 | 3 · 66 | One seven-byte copy |
| 30–34 | 1 · 126, 124, 137, 142, 144 | Five one-byte values |
| 35–38 | 1 · 145, 156 | Two pairs, least significant byte first |

The fixture retains the V63 drive owner. For the remaining fields it supplies storage and slot bindings, invokes the common record constructor and executes the last four list insertions. The other list entries, complete registration sequence and optional output callbacks are outside the test. The list resolves items 70 and 68 in the opposite order to their table rows.

Each of 64 runs produced 26 updates with the notification flag clear. Numeric updates used four bytes and the long field used seven. FileMgr received 11 messages for group 1 items 32–37, 55 and 44 and group 3 items 12–14. The queue depth after each removal ran from ten to zero. Item 124 also reached its subscriber and stored 31. The first drive value established state. No power request or acknowledgment remained queued.

The 64 runs vary the two heaps, ARM or Thumb entry, which event bit comes first, notice kind 0 or 14 and four controller schedules. The trailer is 0 with ARM entry and 1 with Thumb entry. V63 varied that flag separately on the isolated drive path.

### Report order and serial clocks

Eight interrupt replays cover two heaps, two source orders and two ways of clocking the output. The grouped path here isolates the drive field to keep the V63 subscriber set. Each run supplies the same sequence, swapping the direct and grouped sources A and B.

| Input | Observed result |
| --- | --- |
| Group 4 item 1 supplies 5 | The owner stores 5 before any power request. |
| A supplies drive 1, then B supplies 1 | FileMgr receives both. Repeating 1 skips the change log and power request. |
| Group 4 supplies 5 again | No power request has been issued. |
| B supplies 2, then group 4 supplies 5 | One request is either transmitted or still queued when 5 arrives. |
| A supplies 1, then group 4 supplies 0 | The second request likewise precedes the supplied value. The owner now stores 0. |

Each run sent two power requests, two direct drive acknowledgments and four group 4 acknowledgments. The test checks the bytes in every queued slot before transmission and the output words and retirement indices afterward. Only the direct drive path forwarded its notification flag. The group 4 owner accepted both repeated and changed values. No dependence on a completed outbound transfer appeared in these runs. Peer causality, retries and natural order remain unknown.

### Data after readiness misses

After the queued timeout, the test explicitly resumes FileMgr at 25,158 ms of simulated time, after the idle callback. Controller replies take 38 ms and block completion interrupts follow 1 ms later. The initial sweep leaves the supplied 292-byte reference in the same buffer. The second sweep suppresses the host preload and supplies bytes only at individual completions. A memory hook checks every comparison read and rejects any emulated CPU store to the block during the comparison run.

| Second sweep, zero-based | Bytes supplied at completion in the mixed case | Words read per block | Mismatches |
| --- | --- | ---: | ---: |
| 0–127 | None | 73 | 0 |
| 128–255 | Full block with the last byte changed, then 127 matching 288-byte prefixes | 73 | 128 |
| 256–383 | One full matching block, then no writes | 73 | 0 |
| 384–511 | Full block with the first byte changed, then no writes | 1 | 128 |

The full-transfer control supplied 512 matching blocks and had zero mismatches. Each mixed run had 256. Raw and filtered tables agreed in both cases. With no transition inside any 128-sample group, both cases returned `0xFFFFFFFF` and left the alignment marker clear. The idle timer request came at 45,948 ms for first-poll readiness and 46,150 ms after five misses. These checks establish what the comparator read under supplied buffer reuse. They cannot establish whether hardware transfers, invalidates or preserves those bytes.

### USB driver and conditional signals

The paired operations from V63 have distinct callers. Three tests start at idle after the two startup posts. They use both heap layouts, with earlier sampling either combined or separate. Dispatch of the signaled DMA worker is deferred until the current operation ends.

- **Conditional caller.** Seven supplied operation statuses choose two response helpers. Each helper returns either 0 or 1 in the replay. Both returns pass through the shared end before the caller returns. Mode 1 sends no signal. Mode 2 sends bit 16 once, even when the response helper returns 1 and the diagnostic runs.
- **Unconditional caller.** The first operation runs with the held flag set. It releases the flag and sends bit 16 before the first sleep request. When supplied status and readiness select a second operation, that operation runs with the flag clear. There is no second signal. Sleep arguments are checked without advancing the clock.
- **USB30Drv dispatch.** Messages 2 and 24 both enter the unconditional caller. Both give the completion handle and 24 also signals a second handle. A supplied value of 28 takes the out-of-range branch to the queue deletion call. The replay stops before task retirement. The sender of 2 and natural use of the exit branch remain unknown.
- **Mode selection.** With the outer gate clear the caller writes mode 1. With it set, the caller reads driver status into the mode word, even when the driver skips sending a message. When the send conditions hold, it queues message 24 and waits. Status 1 adds message 27 after that wait. A separate explicit call then consumes the stored mode. The test supplies driver state and service results. The sender and dispatch tests run separately.

In each active pair the newer DMA worker clears bit 16 and waits again. Activity goes from 1 to 2 to 1 after combined sampling, or from 0 to 1 to 0 after separate sampling. The original event receives no writes.

**Mode selection also changes the idle timer.** With the USB gate enabled the caller sets the word at `0x5BAC`. The first active pair after separate sampling cancels the pending timer. On the return to zero, the set word suppresses the usual 4,000 ms timer request. Subsequent active pairs see no timer to cancel. With the other cleanup condition supplied as zero, the clear routine resets the word, queues message 25, waits and clears the mode. It makes no timer request itself. A final explicit unconditional pair then requests the timer on its return to zero. In the combined case the count never reaches zero. These paths establish no independent FileMgr resume, cancellation of the retained count or camera shutdown recovery.

### V64 validation

| Test | Starts per pass | Checks |
| --- | ---: | --- |
| `whole_report` | 64 | 1,664 field updates and 704 FileMgr deliveries |
| `report_order` | 8 | 64 incoming frames, 64 outbound transfers and 864 serial interrupts |
| `sample_input` | 8 | 4,096 completions and comparisons, 16 result tables |
| `signal_callers` | 4 | 112 responses, 8 unconditional calls, 64 signals and clears |
| `usb_dispatch` | 4 | 12 messages, 8 signals and 4 queue deletion calls |
| `mode_source` | 4 | 20 selections, 16 messages, 12 conditional signals and 4 clears |
| **Total** | **92** | **72 verified menu starts per pass** |

| Nested heap, first poll ready | Default heap, final transaction timeout |
| --- | --- |
| ![Shoot Preferences after the full report with a ready controller](replay/v64-nested-ready.png) | ![Shoot Preferences after the full report with a queued timeout](replay/v64-fallback-timeout.png) |

All [eight simulator screenshots](replay/v64-display-observations.md) come from the complete grouped report test. The display inputs stay fixed, so the menu images match. The other tests check memory, queue, interrupt and task state directly.

All six tests matched across two passes and a third run from the checkout. Negative checks rejected 62 altered observations, eight image substitutions and missing, extra or renamed captures. Both V63 parent trees, 7,158 startup cases from V34–V63, 310 earlier screenshots and 52 inherited groups matched the saved evidence. All eight V33 files matched three saved builds. The verifier rejected eight single-file corruptions.

### Reproduce V64

Run from `platform/5DS.114` with Python 3.10 or later, Unicorn 2.1.4, the pinned V33 package and the private EOS 5DS 1.1.4 ROM1. Set `ROM` to its path and `CAPTURES` to a fresh directory path for each pass.

```sh
make prism-v64-test ROM="$ROM"
# Individual commands with screenshot collection
python3 -B phase4/test_startup_whole_report.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_report_order.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_sample_input.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_signal_callers.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_usb_dispatch.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_mode_source.py build/prism-v33 "$ROM"
```

### V64 camera checklist

- [x] Trace all 26 grouped fields, the four linked owners, the seven-byte copy and 11 FileMgr messages.
- [x] Compare direct and grouped drive order and group 4 delivery before and after outbound clocks.
- [x] Check full, partial and unchanged sample data after first-poll readiness and five misses.
- [x] Follow both signal callers, USB30Drv dispatch and mode selection. Check the original event and retained activity.
- [x] Repeat all six tests, verify both galleries, compare prior results and recheck V33.
- [ ] **Next offline work.** Trace the USB mode and cleanup callers, the driver status writers and any sender of message 2. Connect the sender, task and completion waits. Follow the other conditional end caller and check for independent cancellation, shutdown or task resumption.
- [ ] Check full subscriber registration and natural report order. Establish whether the peer responds or retries and what can wake the first DMA worker or release its count.
- [ ] Resolve controller arbitration, reply ownership, physical DMA freshness, data after timeouts, sector lookup, media update conditions and cache visibility.
- [ ] Resolve drive status, file mode, prepare timing, independent `0x80` and `0xC00` completion, key 2 format, overlap and abort acknowledgment.
- [ ] Check independent watchdog and reset evidence, lost events, GUI record reuse, callback capacity, media writes, live memory and LCD lifetime.
- [ ] Review the V7b incident and define recovery and abort criteria before any separately authorized trial. V8b remains the latest hardware milestone.

Codex assisted with offline analysis, tests, validation, screenshots and documentation for both personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V63 drive reports and resumed sampling

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v63-camera-checklist) · [8 simulator screenshots](replay/v63-display-observations.md)

**Two serial reports can update the same drive property.** A grouped report clears the notification flag before walking subscribers. A direct report passes the trailing flag through. Both can generate the power request. Only the flagged direct drive report opened a subscriber acknowledgment count in these tests.

**FileMgr completed the remaining 17 requests after an explicit resume.** In all ten runs, a second pass compared 512 samples and activity returned to zero. The first DMA worker remained asleep. An automatic resume and a physical peer response remain unverified.

### Drive publication and serial output

The tests use the V33 menu startup, the group-one owner for `0x8000001D`, the first two group-four owner rows and the original queues. A listener sends message 10 to the property manager at priority 20. FileMgr at priority 25 receives message 1 for each drive update. The emulator supplies storage, lock results and the six reports below. In the group-two report the test isolates the drive entry among 26 lookups. The other 25 records have no modeled subscribers.

| Input in order | Value and trailing flag | Observed action | Outgoing transfer |
| --- | --- | --- | --- |
| Group 2 item 13 | 1, flag 0 | Byte 3 of the body establishes drive state 1 | None |
| Group 2 item 13 | 2, flag 1 | The grouped update passes flag 0 and length 4 | Power request |
| Group 1 item 32 | 1, flag 0 | The direct update passes flag 0 and length 1 | Power request |
| Group 1 item 32 | 2, flag 1 | The direct update passes flag 1 and length 1 | Power request, then drive acknowledgment |
| Group 4 item 1 | 3, flag 0 | The owner updates `0x80020001` | None |
| Group 4 item 1 | 5, flag 1 | The owner updates the same property and posts message 5 with token 0 | Group-four acknowledgment |

For the flagged drive change the manager processed its own message 6 with three acknowledgments outstanding. Adding a second drive registration raised the count to four. Both drive nodes used the latest token. The manager processed the power and drive acknowledgments first. FileMgr's acknowledgment let the manager retire the key before FileMgr unlocked. The extra node left the serial output unchanged.

The interrupt test repeats the serial installation after the menu using the startup arguments. It delivers each frame through the registered request and word interrupts. The fixture sender yields after the listener queues the notice. The test then supplies a low request level and clocks every output word with zero input. These were the complete transfers, including padding.

| Transfer | Bytes in order | Per start |
| --- | --- | ---: |
| Power request | `06 05 04 01 00 00` | 3 |
| Drive acknowledgment | `08 06 00 00 01 20 00 00` | 1 |
| Group-four acknowledgment | `08 06 00 00 04 01 00 00` | 1 |

The two inbound group-four values are test inputs. They show how the registered owner handles a report. They provide no evidence that a physical peer answers the request, which report it uses, how long it waits or whether it retries.

### FileMgr after the explicit resume

The V62 queued case reaches diagnostic `0x451` at 6,114 simulated ms. The late completion at 21,120 ms leaves FileMgr suspended. V63 continues the explicit resume control either immediately or after the requested idle callback and its controller reply. All subsequent controller completions take 38 ms and each sampling block takes 1 ms in this model.

**The controller setup changes the result.** The earlier fixture returned success for the pin and controller routines without running them. V63 compares that control with execution of both routines in the emulator. After idle the controller setup wrote 1 to the modeled enable register at `0xD209066C`. Only the first request took the enable path. The subsequent 16 requests and the sampling post all saw the register set.

| Resume and supplied readiness | Polls after resume | First request | Last wrapper | Second sweep starts | New idle timer requested |
| --- | ---: | ---: | ---: | ---: | ---: |
| 21,120 ms, before idle | 0 | 38 ms | 21,766 ms | 21,866 ms | 41,834 ms |
| 25,158 ms, first poll ready | 1 | 114 ms | 25,880 ms | 25,980 ms | 45,948 ms |
| 25,158 ms, five misses | 5 | 316 ms | 26,082 ms | 26,182 ms | 46,150 ms |
| Control with setup skipped, first poll ready | 18 | 114 ms | 27,096 ms | 27,272 ms | 47,240 ms |
| Control with setup skipped, five misses each time | 90 | 316 ms | 30,530 ms | 30,908 ms | 50,876 ms |

Both controls resumed at 25,158 ms with the register still zero. This caused a fresh readiness check before every request and again before sampling. Those repeated polls were a fixture effect. Each missed poll added a 10 ms wait after the reply. Even five misses let the worker continue with supplied replies and block data. Data freshness, actual readiness and hardware timing remain open.

After the last wrapper the task waited 100 ms and posted bit 32. FileMgr then returned to an empty receive. At the start of each 128-comparison group the sampling code wrote zero and then one to the same enable register. All ten runs therefore ended with the register set, including the controls. The newer worker finished all 512 comparisons, released the last count and requested an idle timer. Both workers were waiting on their respective events. The original diagnostic poster remained suspended throughout.

### Other wake and resume paths

The argument-driven resume call from V62 belongs to a named task-control entry. It converts a supplied argument when one is present. The reviewed registration and call sites do not establish that startup supplies FileMgr's ID.

A separate test follows two paired operations after the combined and separate startup sweeps. The conditional begin stores 1 for mode 2 and 0 for mode 1. Mode 1 produces no signal. Both the enabled conditional pair and an unconditional pair clear the held flag, acquire one count, signal bit 16 on the current event and release their own count. Dispatch is deferred until the pair returns. The newer worker clears the bit and sleeps again. The original event receives no writes.

| Earlier sampling | Activity across each active pair | Timer behavior |
| --- | --- | --- |
| Two posts combined in one sweep | 1 → 2 → 1 | No new timer |
| Two posts handled separately | 0 → 1 → 0 | The existing timer is canceled and another requested |

The caller mode, pair timing and gap between begin and end are controlled. A natural shutdown or cancellation path that releases the outstanding count or signals the earlier event is still unknown.

### V63 validation

| Test | Starts per pass | Checks |
| --- | ---: | --- |
| `publish_drive` | 64 | 384 reports through the listener, 192 power requests and 128 serial acknowledgments |
| `drive_serial` | 4 | 336 serial interrupts, 24 incoming frames and 20 outgoing transfers |
| `resumed_setup` | 10 | 170 remaining requests and 10 complete second sweeps |
| `paired_signal` | 4 | 4 inactive pairs and 8 bit-16 signals and clears |
| **Total** | **82** | **68 verified menu starts per pass** |

| Nested heap, first poll ready | Default heap, final transaction timeout |
| --- | --- |
| ![Shoot Preferences in the ready replay](replay/v63-nested-ready.png) | ![Shoot Preferences in the timeout replay](replay/v63-fallback-timeout.png) |

Both passes matched. All [eight simulator screenshots](replay/v63-display-observations.md) came from the listener test. They show the same menu because the display inputs are fixed. The other tests record serial, queue and scheduler state. Negative checks rejected 47 altered observations, eight image substitutions and missing, extra or renamed captures.

Both V62 parent trees, 7,076 V34–V62 startup cases, 302 earlier screenshots and 52 inherited test groups matched the saved evidence. All eight V33 files matched three saved builds. The verifier rejected eight single-file corruptions.

### Reproduce V63

Run from `platform/5DS.114` with Python 3.10 or later, Unicorn 2.1.4, the pinned V33 package and the private EOS 5DS 1.1.4 ROM1. Use a fresh capture directory for each pass.

```sh
make prism-v63-test ROM="$ROM"
# Individual commands with screenshot collection
python3 -B phase4/test_startup_publish_drive.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_drive_serial.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_resumed_setup.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_paired_signal.py build/prism-v33 "$ROM"
```

### V63 camera checklist

- [x] Trace grouped and direct drive updates through the listener, owner, subscribers and both queues. Compare notification flags and duplicate registrations.
- [x] Check group-four handling, outgoing words and retirement of all five serial slots per interrupt replay.
- [x] Review the argument-driven resume caller and follow explicit FileMgr resumption through the remaining requests, sampling and sleep.
- [x] Compare the two bit-16 producers, earlier event and outstanding count after combined and separate sweeps.
- [x] Repeat the four tests, verify both galleries, compare prior results and recheck V33.
- [ ] **Next offline work.** Trace the other grouped entries and the ordering of direct and grouped reports. Check whether a group-four report correlates with an outstanding request. Check data validity after the five misses. Follow the paired operations' callers and any independent shutdown, cancellation or task resume.
- [ ] Establish whether the physical peer responds or retries, which producer runs at startup, what wakes the first worker and what releases the retained count.
- [ ] Resolve controller arbitration, reply ownership, readiness, data after timeouts, sector lookup, media update conditions and cache visibility.
- [ ] Resolve drive status, file mode, prepare timing, independent `0x80` and `0xC00` completion, key 2 format, overlap and abort acknowledgment.
- [ ] Check independent watchdog and reset evidence, lost events, GUI record reuse, callback capacity, media writes, live memory and LCD lifetime.
- [ ] Review the V7b incident and define recovery and abort criteria before any separately authorized trial. V8b remains the latest hardware milestone.

Codex assisted with offline analysis, tests, validation, screenshots and documentation for both personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V62 property queues and FileMgr resumption

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v62-camera-checklist) · [8 simulator screenshots](replay/v62-display-observations.md)

**FileMgr only resumed when the test explicitly requested it.** In the 38 ms replay, the late completion left a semaphore token for the suspended task. Four seconds later the idle callback woke the newer DMA worker. FileMgr stayed suspended. An explicit DryOS resume let it read the completed result and post another request. An independent startup source for that resume remains unknown.

The property replay answered a separate timing question. The power subscriber's request reached a serial transmit slot while the drive key was active. The property manager handled the final acknowledgment before FileMgr released its lock. A physical peer response remains unverified.

### Property request and queue order

The ordered test presents `0x8000001D` values `1 → 1 → 2 → 1 → 2 → 1 → 2`. The initial value and its repeat produce no power change. Each subsequent transition requests a four-byte zero for `0x80020001`. A second drive registration precedes the third transition. The power subscriber still sends once per change.

Message 6 carries four words, `1`, the requested key, length `4` and value `0`. The test executes the first two group-four registration rows. Row 1 installs the owner that reads the low byte and appends a zero byte. The serial builder adds length, group and item, giving `05 04 01 00 00`.

| Ordered case | Observed result |
| --- | --- |
| Before installing the owner | The manager logs `0xB08` and frees the request. |
| Enabled, slot 0 | The slot becomes ready, both length fields are 6, the index advances to 1 and the signal word becomes `0xC0003`. |
| Transmit gate closed | The builder copies the two data bytes and skips the ring. |
| Inhibit set | The builder returns before the copy. |
| Enabled, slot 49 | The same payload is queued and the index wraps to 0. |

The ordered test accepts sends at the service boundary. A second test uses the actual message builder, queue operations, context switches and waiting workers from the same startup. It supplies a key pointer, value 2 after value 1, size 4 and notification flag 1. The earlier registration and first value use the ordered fixture. The sender's priority and the point where it yields are controlled. The two workers keep their startup priorities.

| Execution order | Pending acknowledgments with one / two drive nodes |
| --- | --- |
| Property manager at priority 20 handles message 2. It posts to FileMgr, queues its own change, then queues the power and drive acknowledgments. | 3 / 4 at the end of the walk |
| The same worker handles message 6. The change is freed while the shared drive key is active. | 3 / 4 |
| The manager processes the power acknowledgment and one or two drive acknowledgments. | 1 / 1 |
| FileMgr at priority 25 handles message 1 and posts its acknowledgment. The manager preempts FileMgr and retires the key. | 0 / 0 before FileMgr unlocks |

With sender priority 19, the builder returned before the manager ran. At 25, the sender regained control with only FileMgr's acknowledgment pending. In these two cases the test then moved the sender to priority 26. Starting at 26 allowed both workers to finish before the builder returned. Both heaps and both registration counts gave the same processing order. The replay supplies envelope storage and lock results. It does not establish which task publishes this change on a camera.

### The next controller completions

V61 left FileMgr and the newer DMA task waiting on the same controller semaphore again. V62 supplies one reply per outstanding start at the indicated interval, or allows both kernel deadlines to expire. The clock starts at the initial setup. Device arbitration and ownership of a real reply remain unknown.

| Interval | FileMgr reply | DMA reply | Readiness retry if the value is zero | Diagnostic if the value is 17 | Comparisons by then |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 43 ms | 1,086 ms | 1,090 ms | 1,096 ms, after DMA reply | 6,086 ms | 115 |
| 44 ms | 1,088 ms | 1,113 ms | 1,098 ms, before DMA reply | 6,088 ms | 112 |
| 46 ms | 1,148 ms | 1,159 ms | 1,158 ms, before DMA reply | 6,148 ms | 108 |
| 47 ms | 1,151 ms | 1,182 ms | 1,161 ms, before DMA reply | 6,151 ms | 105 |

- **Value 17.** FileMgr queues a request while sampling continues. With one-ms block completions and the same supplied controller interval, the queued request is still pending at the 5,000 ms deadline. Activity is 2 and event bits `0x24` are set. These tests stop at diagnostic `0x451`.
- **Value zero.** FileMgr enters a 10 ms delay. In the 43 ms case the replay stops at the next sample before the retry is due. In the other three cases the retry starts before the DMA reply, and both tasks wait together again after the next block.
- **No replies to this pair.** Both 1,000 ms takes return 9. FileMgr observes the existing register value, `0x0B0B` at 43 and 44 ms or zero at 46 and 47 ms. Sampling continues through another supplied block. The test establishes what software read from emulator memory. It cannot determine whether the controller supplies current data after a timeout.

### FileMgr after the late completion

The resume controls use V61's separate 38 ms schedule with four initial readiness misses. The earlier diagnostic had already set the report flag. The tests retain FileMgr's context at the suspension switch and monitor the original event throughout the continuation.

| Elapsed time | Observed transition |
| ---: | --- |
| 6,114 ms | FileMgr reaches `0x451`. The repeat diagnostic suspends it. |
| 21,120 ms | The DMA callback stores zero and gives the request semaphore. Its count is 1. Both the earlier poster and FileMgr remain suspended. Activity reaches zero and requests a 4,000 ms timer. |
| 25,120 ms | In the timer case the test delivers the requested callback. It posts bit 8 to the current event. The newer worker issues the idle command. |
| 25,158 ms | The supplied reply completes the idle command. The newer worker sleeps again. The posted token and both suspensions remain. |

**Explicit control.** At 21,120 ms or after idle service at 25,158 ms, the test calls the resume service with FileMgr's recorded task ID. DryOS clears its suspension. FileMgr returns from the diagnostic, deletes the semaphore with its token still posted, reads the zero result and posts the next request. The newer worker takes control with event bit 4 and activity 1. The earlier poster stays suspended. The control stops at this handoff.

### Activity after another sweep

One millisecond after normal FileMgr and DMA sleep, the test dispatches `fpga_tuning` by name through the populated registry. The callback posts bit 32 to the current handle. Only the newer worker runs. Each run adds 512 comparisons. The original event has no observed writes from the second setup through the final wait.

| Initial posts | Activity before, during and after the added sweep | Final simulated time | Timer |
| --- | --- | ---: | --- |
| Combined into one sweep | 1 → 2 → 1 | 4,160 ms | No new idle timer |
| Serviced in separate sweeps | 0 → 1 → 0 | 15,723 ms | Existing timer canceled and a new one requested |

The added sweep balances its own increment. The existing count of one survives. Both the named dispatch time and the completion schedule were supplied. A natural producer for the first worker's old event and an independent release of that count remain open.

### V62 validation

| Test | Starts per pass | Primary checks |
| --- | ---: | --- |
| `power_change` | 64 | 448 shared notifications, 320 changes and 128 populated transmit slots |
| `property_queues` | 12 | 78 envelope deliveries and 12 active-key retirements |
| `next_wait` | 24 | 32 replies and 16 expirations in the paired waits, 8 later request deadlines |
| `resume_control` | 4 | 4 late completions, 2 idle callbacks and 4 explicit resumes |
| `later_tuning` | 4 | 4 named dispatches and 2,048 additional comparisons |
| **Total** | **108** | **76 verified menu starts per pass** |

| First-poll readiness | Last queued transaction times out in the ordered replay |
| --- | --- |
| ![Simulated Shoot Preferences with nested heap](replay/v62-nested-ready.png) | ![Simulated Shoot Preferences with default heap](replay/v62-fallback-timeout.png) |

Both passes matched. The [eight simulator screenshots](replay/v62-display-observations.md) come from the ordered `power_change` runs. Their display inputs are identical. Worker and controller timings come from the other tests. Negative checks rejected 36 changed observations, eight image substitutions and missing, extra or renamed captures.

Both V61 parent trees, 6,968 V34–V61 startup cases, 294 earlier screenshots and 52 inherited test groups matched the saved evidence. All eight V33 files matched three saved builds. The verifier rejected eight single-file corruptions.

### Reproduce V62

Run in `platform/5DS.114` with Python 3.10 or later, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation ran the five commands directly. Use a fresh capture directory per pass.

```sh
make prism-v62-test ROM="$ROM"
# Individual commands with screenshot collection
python3 -B phase4/test_startup_power_change.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_property_queues.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_next_wait.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_resume_control.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_later_tuning.py build/prism-v33 "$ROM"
```

### V62 camera checklist

- [x] Trace the power request, owner registration, transmit gates, payload and wraparound.
- [x] Follow publication, change and acknowledgment delivery on both stock worker queues under three sender priorities.
- [x] Continue the repeated controller wait with ready, zero and expiry outcomes. Follow the ready cases to the queued deadline.
- [x] Check the delayed completion and idle callback for automatic resumption. Compare explicit FileMgr resumes before and after idle service.
- [x] Trace another named tuning request, the original event and the remaining activity count through worker sleep.
- [x] Repeat all five tests, check both galleries and the V61 baselines, and verify the unchanged V33 package.
- [ ] **Next offline work.** Identify the actual publisher and flag for `0x8000001D`, follow peer handling of group 4 item 1 and check the independent sources of task resumption. Follow the next request after the explicit resume. Check later shutdown or cancellation for release of the original event and activity count.
- [ ] Establish controller arbitration, reply identity, readiness, latency and post-timeout data validity. Trace the sector lookup, media update gate and cache visibility.
- [ ] Establish drive status, file mode, prepare reply timing and independent completion of `0x80` or `0xC00`. Check peer timing, retries, key 2 format, notification overlap and abort acknowledgment.
- [ ] Seek independent cancellation, watchdog or reset evidence. Resolve lost events, GUI record reuse, callback capacity, media writes, live memory and LCD lifetime.
- [ ] Review the V7b incident and define recovery and abort criteria before any separately authorized trial. V8b remains the latest hardware milestone.

Codex assisted with V62 offline tests, analysis, validation, screenshots and documentation for the personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V61 property delivery and DMA worker waits

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v61-camera-checklist) · [8 simulator screenshots](replay/v61-display-observations.md)

**The queued request eventually completed, but FileMgr stayed suspended.** Its timeout entered the diagnostic handler after a previous report. The handler suspended the current task. The DMA worker later stored the result and gave the request semaphore. That give left a token available and did not resume FileMgr.

The other paths had different outcomes. Both matching drive subscriptions received the same notification. A controller timeout allowed sampling to continue. When FileMgr finished drive setup normally, both DMA workers slept and the combined sweep still left one activity count outstanding.

### Drive property delivery

The ordered test runs the registration builder in the first initializer. FileMgr skips the second initialization on this path. After the menu appears, the test passes the first packet to the property worker, checks all four keys, repeats the builder call with the same arguments and delivers the keys again.

A second test takes the two 32-byte packets from each timed startup that actually repeated setup. It passes their contents in order to a separate manager replay with the same heap, entry mode and notification settings. The receiver uses those packets in place of its own send. This checks the actual messages across two emulator instances. Their arrival times in a shared live queue remain unknown.

**Both nodes stayed linked.** Registration published a new drive token. Delivery visited the older node first. Both drive calls then acknowledged with the current token. The property worker accepted each acknowledgment, decremented the pending count once and released the active key on the final one.

| Key | Observed effect of the supplied four-byte value |
| --- | --- |
| `0x8000001D` | Value 1 set a flag. Value 2 left it set. FileMgr and the power subscriber also received this key. |
| `0x8000002A` | Inputs 1, 2, 3 and 4 selected 0, 1, 2 and 1. Input 5 left 1 unchanged. |
| `0x80050022` | Stored the supplied word. |
| `0x80050011` | Stored 1 when bit 1 was set and 0 when it was clear. |

For the shared key, the walk reached FileMgr first, the power subscriber second and the drive nodes last. FileMgr queued a message. The replay let the walk finish before dispatching the file worker, so its acknowledgment arrived last. The total pending count was three with one drive registration and four with two.

In the matched comparison the shared key received `1 → 2 → 1 → 1` before and after the second registration. Drive calls increased from four to eight. The power subscriber requested zero for `0x80020001` twice in each sequence, on the two changes after the first value. The replay ends that request at the setter. The same three other inputs also produced the same final drive fields in both sequences.

### Queued request after the deadline

The V60 slow case supplied 38 ms controller replies, four initial readiness misses and 1 ms block completions. The older poster had already reached diagnostic `0x165` on its late startup give. That left the report flag set and the poster suspended.

| Elapsed time | Observation |
| ---: | --- |
| 1,114 ms | The newer worker finished one request and entered sampling. FileMgr queued the next request with a 5,000 ms wait. |
| 6,114 ms | After 128 comparisons the wait expired at diagnostic `0x451`. Bits 4 and 32 were set. Activity was two. |
| 6,114 ms | The registered handler took its repeat path, skipped another diagnostic property send and requested suspension with FileMgr’s own task ID. The scheduler selected idle. |
| 21,082 ms | The newer worker finished 512 comparisons, released one count and dequeued the waiting request. |
| 21,120 ms | The callback wrote the result to the original caller’s result slot and gave its semaphore. The semaphore had no waiter and its count became one. The worker released the last activity count and requested the idle timer. |

The queue was empty, all 32 short records were available and both DMA workers were asleep. The original poster and FileMgr still had the suspended state. FileMgr never reached its next instruction after the diagnostic, which leads to semaphore deletion and result retrieval. No independent resume or reset was supplied.

### Remaining controller waiter

V60 stopped after one simulated success on interrupt 270 woke FileMgr first. The newer worker still had a 1,000 ms wait on the same controller semaphore. V61 follows that worker through three continuations per latency.

| Reply interval | First FileMgr wake | Additional reply to the wait list | Worker timeout with no further reply | FileMgr’s next direct read if resumed immediately |
| ---: | ---: | ---: | ---: | ---: |
| 43 ms | 1,043 ms | 1,046 ms | 2,003 ms | 1,043 ms |
| 44 ms | 1,044 ms | 1,068 ms | 2,024 ms | 1,044 ms |
| 46 ms | 1,092 ms | 1,112 ms | 2,066 ms | 1,102 ms |
| 47 ms | 1,094 ms | 1,134 ms | 2,087 ms | 1,104 ms |

- **FileMgr held, additional reply.** The worker’s take returned 0. It waited for a 292-byte block.
- **FileMgr held, no reply.** DryOS expired the worker’s own timer. Its take returned 9, ran the error reporting path and reached the same block wait.
- **FileMgr resumed, additional reply.** After the direct write it issued a read immediately. In the two read cases the unchanged zero input caused a 10 ms sleep before another read. FileMgr joined the wait list behind the worker. The next controlled interrupt woke the worker, leaving FileMgr first.

All three cases then received a supplied block completion on interrupt 222 one millisecond later. The worker performed one comparison and started the next sampling transfer. In the resumed cases FileMgr was still waiting, so the two tasks shared the semaphore again in the opposite order from the previous take. The replay stops there. Wait order cannot identify which transfer a real completion belongs to, and reaching a comparison after a timeout does not establish data freshness.

### FileMgr and the two workers

The next test lets FileMgr continue from the first constructor’s return. It completes drive setup with two device records, requests updates for `0x80000020` and `0x80000021` and enters state 2. Its next receive blocks on an empty queue. Device services and property acceptance are supplied. The clock advances at scheduled waits and interrupts.

| Controlled profile | FileMgr blocks | Last sweep ends | Activity at idle | Idle timer |
| --- | ---: | ---: | ---: | --- |
| 47 ms initially, then 2 ms | 1,142 ms, after 18 comparisons | 2,623 ms | 1 | Inactive |
| 38 ms setup, four initial misses, 8 ms sampling | 6,506 ms, before the second sweep’s first comparison | 11,114 ms | 0 | Requested for 4,000 ms |

In both profiles the old worker’s saved context remained untouched. A write monitor on its event recorded no firmware stores from the 1,000 ms handoff through the final sweep. The newer worker returned to the replacement event. FileMgr stayed on its receive queue. The extra FileMgr progress did not release the count left by the combined posts.

**Separate event controls after idle.** The test supplies three posts of bit 16 in interrupt context. No natural producer for the second post has been identified.

1. Posting to the current handle woke only the newer worker. It cleared the bit and waited again.
2. Posting explicitly to the saved original handle woke only the original worker. It polled the current handle and joined the newer worker on that wait list. Bit 16 stayed set on the original event.
3. Posting again to the current handle woke both workers. The newer one ran first and cleared bit 16. The older one polled after the clear. Both returned to the current wait list.

The controls caused no further controller starts or changes to activity and timer state. The two-worker wake depends on the supplied old-handle post.

### V61 validation

| Test | Starts per pass | Checked result |
| --- | ---: | --- |
| `delivery` | 64 | 64 menus, 128 registrations, 704 notifications and 1,152 drive callbacks |
| `forwarded` | 8 | Four timed senders and four ordered receivers, 56 notifications and 84 drive callbacks |
| `queued_report` | 2 | Two suspended FileMgr callers and two late completions |
| `waiter` | 24 | 16 extra controller replies, eight expirations and eight repeated joint waits |
| `file_resume` | 4 | Eight device records, four empty receives and six completed sweeps |
| `worker_events` | 4 | 12 controlled posts, 16 wakes and eight clears |

Each pass covered 106 starts including 68 menu checks. The ordered matrix crosses two heap configurations, ARM and Thumb entry, both notification orders and kinds 0 and 14. Each timed case uses complementary starts. The nested heap uses ARM, bit `0x10` first and kind 14. The default heap uses Thumb, the opposite order and kind 0.

| Ready on the first poll | Last queued transfer reaches the ordered test timeout |
| --- | --- |
| ![Simulated Shoot Preferences with first-poll readiness](replay/v61-nested-ready.png) | ![Simulated Shoot Preferences on the ordered timeout path](replay/v61-fallback-timeout.png) |

The [eight simulator screenshots](replay/v61-display-observations.md) come from the ordered `delivery` cases. The timed tests inspect scheduler state separately. Both passes matched. Negative checks rejected 29 altered observations or inputs, eight substituted images and missing, extra or renamed captures.

Both V60 parent trees, 6,862 earlier V34–V60 startup cases, 286 earlier screenshots and 52 inherited groups matched the saved evidence. Fifteen startup tests and nine inherited groups initially exhausted host memory. They were rerun separately with reduced concurrency and compared byte for byte. V33 matched all eight files from three saved builds. Its verifier rejected eight single-file corruptions.

### Reproduce V61

Run in `platform/5DS.114` with Python 3.10 or later, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation ran the six commands directly. Use a new capture directory for each pass.

```sh
make prism-v61-test ROM="$ROM"
# Individual commands with screenshot collection
python3 -B phase4/test_startup_delivery.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_forwarded.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_queued_report.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_waiter.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_file_resume.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_worker_events.py build/prism-v33 "$ROM"
```

### V61 camera checklist

- [x] Trace both drive registrations, all four keys, token ownership and acknowledgment retirement.
- [x] Compare identical inputs before and after the second packet, including both other recipients of the shared key.
- [x] Follow diagnostic `0x451` through suspension, delayed callback, semaphore state and activity release.
- [x] Follow the remaining controller waiter through a reply, timeout and immediate FileMgr progress.
- [x] Run FileMgr to an empty receive. Check both DMA tasks at idle and compare current and original event posts separately.
- [x] Repeat the tests, check both galleries, recheck the V60 baselines and verify the unchanged V33 package.
- [ ] **Next offline work.** Follow the `0x80020001` request and property queue timing. Check for an independent FileMgr resume, a real source for the old handle, later activity release and the next controller completion.
- [ ] Establish physical controller arbitration, interrupt identity, natural readiness and latency. Trace the sector lookup, media update gate and cache visibility.
- [ ] Establish drive status, file mode, prepare reply timing and independent completion of `0x80` or `0xC00`. Check peer timing, retries, key 2 format, notification overlap and abort acknowledgment.
- [ ] Seek independent cancellation, watchdog or reset evidence. Resolve lost events, GUI record reuse, callback capacity, media writes, live memory and LCD lifetime.
- [ ] Review the V7b incident and define recovery and abort criteria before any separately authorized trial. V8b remains the latest hardware milestone.

Codex assisted with V61 offline tests, analysis, validation, screenshots and documentation for the personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V60 duplicate workers and controller timing

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v60-camera-checklist) · [8 simulator screenshots](replay/v60-display-observations.md)

**The replay created two workers named FpgaDMA.** They waited on different events. Both setups wrote the same three interrupt slots. With a fixed controller response time, FileMgr and the newer worker could issue separate starts before either received a completion. A single controlled completion woke FileMgr first.

The replay also reproduced two sampling posts without adding a FileMgr sleep. When the posts shared one sweep, a later short request and a drive callback each left one activity count outstanding. When the posts produced separate sweeps, the count returned to zero. Both results depend on supplied timing.

### What the second setup registers

V59 supplied both task creations and interrupt registrations. V60 runs the task factory, ready lists, task entry trampoline, interrupt installer and board enable routines. It keeps the original worker, timers and queue table live while the first drive constructor reaches the same initialization guard. The clock charges no elapsed time to FileMgr work before that guard. The earlier worker can still be in its last 100 ms wait when the sequencer times out at 1,000 ms.

| Resource | Result on the second call | Evidence boundary |
| --- | --- | --- |
| Task named FpgaDMA | Same priority 21, entry and argument. Different task ID and stack. The new task ran before the creator returned. | The test supplies free records, 8 KiB stack storage and context restoration. |
| Task capacity | With no free record or a failed second stack allocation, the creator reached diagnostic `0xB1` before reinstalling interrupts. On stack failure it returned the record to the free list. | Stops at diagnostic entry. Both shortages were controls. |
| Event | The original worker remained on the old event. The new worker used the replacement event. Both were asleep on their respective events after later work. | Native waits and task selection. No forced release of the first worker. |
| Interrupts 270, 222, 186 | Both calls stored each handler and zero argument in the same line slot and issued an enable store. | The board setup supplied the 432-line limit through its own code. Registers were simulated. |
| Eight named callbacks | The repeat freed the previous eight values through the allocator interface. Lookup returned the replacement values, including `fpga_tuning`. The table still had eight keys. | Isolated table, supplied storage and free service. No tuning dispatch injected. |
| Drive hook | The same target was stored twice in a single slot. | Checked the initialized slot, both stores and later dispatch. |
| Property registrations | Each setup submitted a distinct 32-byte packet with the same four keys and callback pair. | The replay accepted each send. Downstream subscription and delivery remain open. |

### Timing without an added FileMgr delay

The first setup issues two direct transfers and 19 queued requests when readiness succeeds immediately. The final 100 ms wait expires without interrupt 186 in the timed cases. At a fixed response time of `L` milliseconds, the initial post then occurs at `21 × L + 100`. The replay accounts for kernel timeouts and interrupt times. It charges no wall time to unblocked instruction execution.

At 39 ms per reply, changing just the GPIO input moves startup across the sequencer deadline. In the second row the 20,000th read sees ready and the firmware still executes its midpoint sleep before testing the result.

| Supplied GPIO readiness | Firmware sleep | Last queued completion | FileMgr guard | First sampling post |
| --- | ---: | ---: | --- | ---: |
| Read 1 | None | 819 ms | 919 ms, set, skipped | 919 ms |
| Read 20,000 | 100 ms | 919 ms | 1,000 ms, clear, repeated | 1,019 ms |

The second setup in the delayed case entered the controller while the initial worker was finishing. The first sampling request arrived before the direct reply due at 1,039 ms. The same 21 controller configuration stores ran on both initializations. No observed configuration change establishes the 47 to 2 ms speed change used for the combined sweep below.

### Controller wait order

The direct caller and sampling worker both wrote the controller and used the same completion semaphore. The tests checked the command words, wait list, timeout list and task selected by DryOS. The V51 diagnostic suspended the first poster after its late startup give. Logging, task lookup context and diagnostic message acceptance remain supplied.

| Constant response time | First post | FileMgr request still pending | Scheduled reply |
| ---: | ---: | --- | ---: |
| 43 ms | 1,003 ms | Direct write | 1,043 ms |
| 44 ms | 1,024 ms | Direct write | 1,044 ms |
| 45 ms, timer first | 1,045 ms | Direct write | 1,045 ms |
| 45 ms, interrupt first | 1,045 ms | Direct read | 1,090 ms |
| 46 ms | 1,066 ms | Direct read | 1,092 ms |
| 47 ms | 1,087 ms | Direct read | 1,094 ms |

In the 45 ms cases the test let the scheduler run between the two inputs at 1,045 ms. It stopped once both callers were waiting. For the other four rows it delivered one success interrupt through the installed vector at the earlier deadline. FileMgr returned success from the take. The newer worker still owned a pending timeout and remained the only waiter. No read value was attributed to either transaction.

**Software issued both starts before completion.** The wait list orders the notifications. These tests cannot determine whether the physical controller queues, replaces or rejects a second start, or which transfer a hardware interrupt would identify.

### Serialization through the worker

With four initial readiness misses and 38 ms controller replies, the firmware ran four 10 ms sleeps and completed the first 19 queued requests at 990 ms. The second initializer saw ready on its first poll. Its first queued request was already running when the original worker posted at 1,090 ms. The newer worker completed that request at 1,114 ms before entering sampling.

- **38 ms sampling replies.** The next queued request waited behind the sweep. Its 5,000 ms wait expired at 6,114 ms after 128 comparisons. Both bits 4 and 32 were set, one request remained queued and the activity count was two. Execution stopped at diagnostic `0x451`, with the next controller reply due at 6,144 ms.
- **8 ms sampling replies.** With the same setup timing, the sweep released its count at 5,722 ms. The pending request completed at 5,760 ms, inside its wait. FileMgr completed all 19 requests at 6,406 ms and posted at 6,506 ms. A second sweep ended at 11,114 ms.

Both profiles use a supplied one-millisecond block completion after each sampling reply. They demonstrate serialization when work reaches one DMA worker. The direct transfers above take a different route.

### Outstanding activity after sampling

| Controlled timing | Startup posts | Sweep releases | Later short request | Drive A callback |
| --- | --- | --- | --- | --- |
| 47 ms first setup, 2 ms thereafter | 1,087 and 1,142 ms | One at 2,623 ms | 1 → 2 → 1 | 1 → 2 → 1 |
| 38 ms setup with four initial misses, 8 ms sampling | 1,090 and 6,506 ms | Two at 5,722 and 11,114 ms | 0 → 1 → 0 | 0 → 1 → 0 |

In the first row, the second post arrived after 18 comparisons while bit 32 was still set. The worker completed 512 comparisons and released once. In the second row each sweep completed 512 comparisons. The later short request ran through the replacement queue, its callback and the worker's own release. In both rows the test held FileMgr at the constructor return during the final sweep.

A separate replay continued through the drive lookup and callback. A supplied key selected a fixture record containing the drive letter A. The callback acquired one count and posted bit 16. The newer worker cleared it and returned to sleep before the callback released its count. A missing drive produced no activity. The test supplies the lookup inputs, drive lock and call time.

The balanced path cancelled and rearmed the 4,000 ms idle timer around later work. The combined path kept the timer inactive. No independent release of the remaining count appeared in these paths. Its lifetime during ordinary FileMgr progress and hardware recovery is still unknown.

### V60 validation

| Test | Starts per pass | Checked result |
| --- | ---: | --- |
| `vectors` | 64 | 192 interrupt installations and 64 verified menus |
| `workers` | 14 | 24 DMA tasks, 72 interrupt installations, eight joint waits and two types of resource shortage |
| `cadence` | 8 | 14 controller setups, two skipped setups and six joint waits |
| `outstanding` | 4 | Eight startup posts, six sweeps and four later short requests |
| `drive_activity` | 4 | Repeated the activity profiles, checked eight property packets, four empty lookups and four drive wakes |

Each pass covered 94 starts. The ordered menu cases cross both heaps, ARM and Thumb entry, both notification orders and kinds 0 and 14. Each concurrent profile uses two complementary starts. The nested heap uses ARM, bit `0x10` first and kind 14. The default heap uses Thumb, opposite order and kind 0.

| Ready on the first poll | All five polls missed |
| --- | --- |
| ![Simulated Shoot Preferences on the ready path](replay/v60-nested-ready.png) | ![Simulated Shoot Preferences after the fifth miss](replay/v60-fallback-exhausted.png) |

The [eight screenshots](replay/v60-display-observations.md) verify the ordered menu cases only. Both runs matched. Negative checks rejected 24 altered observations, eight substituted images and missing, extra or renamed captures.

Both V59 parent trees, 6,768 earlier V34–V59 startup cases, 278 screenshots and 52 inherited groups matched the saved evidence. Seven startup tests and four inherited groups initially ran out of host memory. They matched on separate reruns with more frequent Python garbage collection. V33 matched all eight files from three saved builds and its verifier rejected eight single-file corruptions.

### Reproduce V60

Run in `platform/5DS.114` with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation ran the five Python commands directly. Use a fresh capture directory on each pass.

```sh
make prism-v60-test ROM="$ROM"
# Individual commands with screenshot collection
python3 -B phase4/test_startup_vectors.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_workers.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_cadence.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_outstanding.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_drive_activity.py build/prism-v33 "$ROM"
```

### V60 camera checklist

- [x] Check task identity, stacks and registration under duplicate names, record exhaustion and stack allocation failure.
- [x] Verify interrupt slots and enable writes, named callback replacement, property packets and the drive hook.
- [x] Compare the GPIO midpoint sleep, constant latency, readiness retries and both orders at the timer tie.
- [x] Trace the shared semaphore, a single wake, serialized work and the queued request deadline.
- [x] Follow the outstanding count through worker sleep, a later request and drive A dispatch.
- [x] Repeat the tests, verify both galleries and recheck the V59 baselines and unchanged V33 package.
- [ ] **Next offline work.** Trace how the property manager handles the two matching registrations. Follow the queued request diagnostic, the remaining controller waiter and both DMA tasks during later FileMgr work.
- [ ] Look for independent evidence of controller arbitration, interrupt identification, natural readiness and latency. Check activity release beyond the drive callback and whether the original event is ever signalled again.
- [ ] Trace the sector lookup value, media update gate and cache visibility. Establish drive status, file mode, prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Verify peer timing, retries, key 2 format, notification overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, live memory and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V60 offline tests, analysis, validation, screenshots and documentation for the personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V59 concurrent sampling and sector consumers

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v59-camera-checklist) · [8 simulator screenshots](replay/v59-display-observations.md)

**The two startup callers can post to the same sampling event in the replay.** With the supplied controller latency changing from 47 to 2 ms, both initializers finished their 19 requests. The second post arrived during the first sweep. The worker completed one sweep and left one activity count outstanding. No tuning command was injected. Whether a camera can produce these timings remains open.

### Two startup posts on one clock

V58 parked the first worker during FileMgr registration. `test_startup_concurrent.py` keeps the startup, property, FileMgr and DMA queues on one lookup table. It continues the original timer list across the one-second startup timeout. At the first drive constructor it charges a supplied FileMgr delay using a real timed task sleep before the second flag read. The first worker and controller can run during that delay.

The first worker has completed 19 requests but is still in its final 100 ms wait when startup times out. Its sampling post precedes a late give to the deleted startup semaphore. The V51 diagnostic path suspends that worker. The replay supplies diagnostic output, task lookup context and acceptance of the diagnostic message. It follows the remaining tasks without delivering that message to a peer.

Each row ran twice. Times are in milliseconds from the start of the simulated schedule. The fourth column records bit 32 posts, including the first worker's post.

| Controller latency before and after the FileMgr delay | FileMgr delay | Second flag read | Post times | Observation |
| --- | ---: | ---: | --- | --- |
| 43 throughout | 4 | 1,004 | 1,003 | Flag set. Drive call skips setup |
| 47 throughout | 88 | 1,088 | 1,087 | Flag set. Drive call skips setup |
| 43 throughout | 1 | 1,001 | 1,003 | New worker begins sampling while the earlier controller reply is due at 1,044 |
| 47 throughout | 3 | 1,003 | 1,087 | Controller reply still pending until 1,097 |
| 47 then 2 | 3 | 1,003 | 1,087 and 1,145 | 19 samples compared by the second post |
| 47 then 2 | 42 | 1,042 | 1,087 and 1,184 | 32 samples compared by the second post |

When FileMgr reads zero, it creates a second set of queues, an event and a second DMA task. The initial DMA task stays on its original event. The first initializer reads the current event handle when posting, so its request reaches the new task. The second initializer has already passed the flag check and posts to that same event.

In the two schedules with two posts, the second sequence finished its queued requests at 1,045 or 1,084 ms. Both 100 ms waits expired. The second post raised the count from 1 to 2 while bit 32 was already set. The new task completed 512 comparisons, cleared the bit and released one count at 2,623 ms. No idle timer was armed at that boundary. FileMgr stays at the constructor return while the last comparisons run.

**Limits.** The test supplies free objects, task records, successful duplicate task and handler registrations, service responses and interrupt times. It uses the existing property and file task replays. The elapsed FileMgr time is a model input. In the two fixed-latency overlap cases the test stops when the sampling path requests the controller while another reply is pending. It assigns no completion order to those competing requests. Neither a natural repeat rate nor an independent recovery follows from these observations.

### When activity is released

`test_startup_release.py` places the registered callback on a separate stack at three instruction boundaries at 1,581 ms. This controlled test isolates the effect of event ordering from the startup schedules above.

| Callback placement | Pending bit and count before callback | Sweeps | Final count | Timer service |
| --- | --- | ---: | ---: | --- |
| Before clearing bit 32 | Set, 1 | 1 | 1 | None |
| After clearing the bit, before decrement | Clear, 1 | 2 | 0 | Armed at 3,117 ms |
| After decrement | Clear, 0 | 2 | 0 | Armed and cancelled at 1,581 ms, rearmed at 3,117 ms |

The worker decrements once after clearing the sampling event. A post before that clear can share the pending bit. After the clear a new post survives for the next iteration. The tests show when a balanced count returns to zero. They found no independent release of the count left by the first case.

### Drive enable through release and setup

`test_startup_drive_enable.py` verifies the startup data copy and loads the first drive's initialized word at `0xEE94` from that image. It starts at zero. The worker runs both drive start and stop routines, with the short register operations and delay services supplied. The test checks their arguments and the stores to the pin register and enable word. Start requests delays of 1, 50 and 30 before storing 1. Stop changes the pin state and stores 0.

- Initial prepare enabled the drive. Command 10 released the slot and left the word at 1. A later attach ran start again even with 1 already present.
- Failed identification stopped the drive. A duplicate prepare reported phase 5 status 0 with enable still zero and the device stop word at `+0x50` still 1.
- Another release preserved zero. Successful attachment restored enable and cleared the stop word.

This first-drive word is separate from the controller enable register at `0xD209066C` and from the read failure word at `+0x54`. The 64 starts include 176 later commands and 128 setup calls. The host supplies later command arrivals, drive services, identification outcomes and later bridge returns.

### DMA allocation and cache operations

Both sector tests execute the allocation and free wrappers used by the consumers. For 512 and 1,024 bytes the allocator requests 576 and 1,088 bytes respectively. The underlying allocation service supplies storage. The wrapper aligns the address to 32 bytes, runs a data cache invalidation loop on the aligned address between two barriers and sets bit `0x40000000` in the returned address. The tests observe 16 or 32 consecutive line operations per allocation.

The transfer engine receives that alias and the byte count on both attempts. A data synchronization barrier precedes controller start. Both consumers access the alias after the read returns. Free removes the alias bit and uses the stored original pointer. The traced allocation invalidation ran once before both attempts. No second call to that loop appeared on retry.

Unicorn uses separate mappings for the address checks. The host supplies bytes to the alias and checks a separate pattern at the aligned address. This verifies which addresses the firmware uses. It cannot establish physical aliasing, cache coherence or which bytes a real DMA engine would replace.

### Which partition entry is used

`test_startup_consumer.py` runs the first drive's partition reader through its one-sector read, mode 4 queue, failed first row, retry and parsing. The first attempt supplies a partition starting at sector 24 with length 120. A complete valid retry supplies start 48 and length 200. The blank control supplies no data on either attempt. The host supplies a normal retry completion in all cases.

| Retry response | Retry bytes supplied | Result after a count of one |
| --- | ---: | --- |
| Ready on poll 1 | 512 valid bytes | Selected 48 and 200 |
| All five polls miss | 512 valid bytes | Selected 48 and 200 |
| All five miss | First 256 bytes only | Selected 24 and 120 from the first attempt |
| All five miss | None | Selected 24 and 120 from the first attempt |
| All five miss | None, blank control | Rejected the signature |
| All five miss | 512 with a bad signature | Rejected the signature |
| All five miss | 512 with unsupported type | Rejected the type |

The parser starts at offset 510, checks the signature and, when it matches, reads the first partition record at offsets 446–461. A 256-byte prefix leaves both areas intact. The consumer can reject some invalid contents even when the count is correct. A valid earlier entry passed these checks in the model.

### The relative two-sector check

`test_startup_pair_data.py` supplies a partition start of 24 and requests two sectors there. All ten runs returned a sector count of two after five readiness misses on retry. The following check compares a word from buffer offset 1,000 with a supplied lookup value. The test leaves the media update gate at zero and stops with an error if execution reaches the media update call.

| Supplied contents or service | Observed action |
| --- | --- |
| Complete retry with matching word | Compared equal, no edit |
| First sector replaced, second sector retains the first attempt's word | Replaced bytes 1,000–1,003 in RAM |
| Both attempts leave the zero-filled buffer untouched | Replaced the same four bytes in RAM |
| Nonzero halfword at offset 17 | Skipped the second-sector copy and comparison |
| Lookup reports failure | Returned an error without editing the buffer |

These cases use a separate read from the partition test. The host selects the starting offset, lookup result, payloads and completion signals. No write to media was executed. The tests show how downstream code treats the supplied contents. Physical stale reads and persistence of the RAM edit remain unverified.

### V59 validation

| Test | Starts per pass | Verified observation |
| --- | ---: | --- |
| `drive_enable` | 64 | Worker commands, enable transitions and menu |
| `consumer` | 14 | 28 block completions, 224 cache line operations and partition outcomes |
| `pair_data` | 10 | 20 block completions, 320 cache line operations and RAM edits |
| `release` | 6 | 12 sampling posts, 10 sweeps and timer operations |
| `concurrent` | 12 | 16 startup sample posts and four completed sweeps with two posts each |

Both passes matched across 106 starts each. The 64 menu cases cover both heaps, ARM and Thumb entry, both notification orders and notice kinds 0 and 14. Each remaining profile uses two complementary starts. One uses nested heap, ARM entry, bit `0x10` first and kind 14. The other uses the default heap, Thumb entry, opposite order and kind 0.

| Duplicate prepare while disabled | Release and successful reattachment |
| --- | --- |
| ![Simulated menu after failed identification and a duplicate prepare](replay/v59-nested-failed.png) | ![Simulated menu after the drive was enabled again](replay/v59-fallback-again.png) |

The [eight menu screenshots](replay/v59-display-observations.md) matched on both runs. The drive assertions establish the different states behind the identical menus. The checks rejected 20 altered observations, eight substituted images and missing, extra or renamed files.

Both V58 parent trees, 6,662 V34–V58 startup cases, 270 prior captures and 52 inherited groups matched the saved baselines. All eight V33 files matched three saved builds. The verifier rejected eight single-file corruptions.

### Reproduce V59

Run from `platform/5DS.114` with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands with a fresh capture directory on each pass.

```sh
make prism-v59-test ROM="$ROM"
# Individual tests with screenshot collection
python3 -B phase4/test_startup_drive_enable.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_consumer.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_pair_data.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_release.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_concurrent.py build/prism-v33 "$ROM"
```

### V59 camera checklist

- [x] Verify the V58 parents, earlier logs, prior screenshots and the unchanged V33 files.
- [x] Run both startup callers on one timer list with elapsed FileMgr time. Check event ownership, diagnostic suspension, repeated posts and the sweep result.
- [x] Compare repeat delivery before the event clear, after the clear and after the activity release.
- [x] Trace drive enable and stop through slot release, failed identification, duplicate prepare and reattachment.
- [x] Verify DMA allocation, cache line range, alias use, partition selection and the two-sector RAM comparison.
- [x] Repeat all five groups and check eight menu captures independently of drive status.
- [ ] **Next offline work.** Check duplicate task and interrupt registration behavior, controller serialization and the source of the latency change. Follow FileMgr beyond the constructor during sampling and trace the original waiting DMA task.
- [ ] Trace ordinary tuning and release callers, outstanding count lifetime, the lookup value and the origin of the media update gate. Check available evidence for transfer completion, physical aliasing and cache visibility.
- [ ] Establish file mode, drive status, prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Verify peer timing, retries, key 2 format, natural notification overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V59 host tests, analysis, validation, simulator captures and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V58 sampling, drive reuse and idle recovery

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v58-camera-checklist) · [8 simulator screenshots](replay/v58-display-observations.md)

Two startup paths call the same initializer. In 80 ordered starts they produced one sampling request each time. After the one-second startup wait expired, the drive constructor could reach the second call while the first worker still had work pending. The timed test stops at that branch. Whether both calls can post a request in ordinary startup remains open.

### Two initializer calls

`test_startup_natural.py` connects the V52 device worker and the V47 FileMgr drive registration in one replay. The worker runs the 19 transactions, posts bit 32 at `0xFE3E07A0` and sets `0x5B90` to 1 before giving the startup semaphore. FileMgr then constructs the first drive. Its call through `0xFE2F2062` reaches the same initializer at `0xFE3E0314`. The flag is already 1, so the second call skips setup.

All five worker profiles gave this order, including exhausted polling and the final 100 ms wait expiring. That short wait is separate from the outer 1,000 ms startup wait. The test supplies task launch, services and interrupts.

`test_startup_guard_order.py` follows the V53 timed waiter from cleanup into that same constructor. Each profile runs twice. Times are milliseconds on the replay clock.

| Profile | Time at second check | First worker | Second call |
| --- | ---: | --- | --- |
| early, during, quiet, signal, inside | 42, 50, 121, 950, 982 respectively | Flag 1, sample event pending | Skips setup in all ten starts |
| final | 1,000 | 19 transfers complete, final wait pending until 1,003 | Enters setup |
| fifth | 1,000 | 16 transfers complete, next controller input at 1,006 | Enters setup |
| transfer | 1,000 | 18 transfers complete, next controller input at 1,008 | Enters setup |

In the six timeout starts the outer wait returned 9. The second call took the flag-zero branch at `0xFE3E032A` before the first sample post. The fixture parks the transfer tasks at cleanup, restores the outer queue lookup table for FileMgr and charges no time to FileMgr. It checks that the flag, event word, timer head and deadline survive this handoff. The 3, 6 and 8 ms intervals are times to the next scheduled input. They offer no measurement of how fast FileMgr can run on a camera. The test stops before a second setup completes or posts anything.

### Named sampling requests

`test_startup_tuning.py` replaces V56's direct callback with the firmware's name registration, lookup and indirect dispatch. The initially empty table receives eight names during initialization and a ninth during the later drive call. The fourth entry maps `fpga_tuning` to `0xFE3E0278`. Registration alone did not invoke it.

| Supplied name dispatch time in ms | Completed sweeps | Last completion in ms | Activity count at end |
| --- | ---: | ---: | ---: |
| None | 1 | 1,581 | 0 |
| 810, during sampling | 1 | 1,581 | 1 |
| 1,581, after the worker slept | 2 | 3,117 | 0 |
| 1,575 and 1,581 | 2 | 3,117 | 1 |

A second post during the sweep set an already pending bit. It added activity without adding a sweep. After sleep, dispatch by name started another sweep. The host supplied name arrivals, allocation, logging, a table without locking and controller timing. Local review found one exact name string, one callback pointer and no direct Thumb call to this callback. Indirect callers and constructed names remain possible. No ordinary producer of the repeat command was observed.

### Drive object reuse

`test_startup_reuse.py` starts with FileMgr's first prepare, follows the worker through binding and setup, then supplies failed preflight polls and an unsuccessful recovery to latch a read failure. It submits later requests through the prepare and release routines. The worker finds the same list node and device object each time. Across 64 starts it processed 176 later commands and ran setup 128 times including the initial calls.

| Later commands | What the worker did | Final stop word `+0x50` | Final read failure `+0x54` |
| --- | --- | ---: | ---: |
| Prepare (8) again | Same node already attached. Skipped setup and reported phase 5 status 0 | 0 | 1 |
| Release (10), then 8 | Cleared the slot link, preserved the failure, then ran setup on the same object | 0 | 0 |
| 10, then 8 with failed identification, then 8 | Bound before setup. Setup cleared the read failure and stopped the drive on error. The duplicate skipped setup | 1 | 0 |
| Same sequence, then 10 and successful 8 | Released and attached again. Setup cleared the stop condition | 0 | 0 |

The failed identification produced phase 5 status 1. The following duplicate reported status 0 with the stop word still set and `+0x40` still 1. A successful duplicate reply alone cannot confirm a fresh setup. The test supplies the later request times, queue transport, locks, device services, geometry and parsing. It records later replies at the bridge and supplies its return. Only the original FileMgr wait is exercised. A release and prepare pair exists in the local code. Its ordinary trigger remains open.

### Activity after idle

`test_startup_wake_idle.py` continues V57's balanced case after the idle timer fires. At 7,121 ms the controller enable register is zero and the activity count is zero. A supplied short request wakes the task. The firmware restores 19 pin registers, enables the controller and checks for readiness value `0x11`.

| Supplied readiness | Delays | Poll return and time in ms | Short callback and new timer request in ms |
| --- | ---: | --- | ---: |
| First poll | 0 | 0 at 7,125 | 7,127 |
| Third poll | 2 | 0 at 7,149 | 7,151 |
| All five miss | 5 | 1 at 7,183 | 7,185 |

Even after five misses the task dequeued the request. With the supplied interrupt it delivered the callback, returned the count from 1 to 0, restored the 32 free entries, emptied the command queue and requested another 4,000 ms timer. The alignment marker stayed 1. The controller enable register is separate from the first drive's enabled word in RAM. This balanced case leaves the V57 question of who releases an outstanding count open.

### Sector data after readiness misses

`test_startup_freshness.py` watches a separate mode 4 one-sector read with a final sample error. Both transfers program the same destination and size of 512 bytes. The first block completes at 1,595 ms and the row returns 1 at 1,597 ms. The replay supplies a normal retry completion and varies the bytes written by the simulated DMA engine.

| Retry readiness | Bytes supplied on first attempt and retry | Buffer at caller return | Reported count |
| --- | --- | --- | ---: |
| Poll 1 | 512, 512 | All retry data at 1,616 ms | 1 |
| Five misses | 512, 512 | All retry data at 1,674 ms | 1 |
| Five misses | 512, 256 | New first half and first attempt's second half | 1 |
| Five misses | 512, 0 | First attempt's data | 1 |
| Five misses | 0, 0 | Original fill pattern | 1 |

The retry row returned 0 in every case. CPU memory hooks saw no reads or writes of the sector contents through the sector caller's return. The harness checked each buffer separately from the count. The completion path alone cannot establish data freshness. The variations above are controlled inputs. Whether hardware can signal completion with missing bytes, how caches behave and what the next consumer verifies remain unknown.

### V58 validation

| Test | Starts per run | Observation |
| --- | ---: | --- |
| `reuse` | 64 | Drive commands and verified menu |
| `natural` | 80 | Registration, guard and verified menu |
| `guard_order` | 16 | Second initializer branch |
| `tuning` | 8 | 72 registered names and eight explicit callbacks |
| `wake_idle` | 6 | 18 readiness polls and six subsequent timer requests |
| `freshness` | 10 | 20 block completions and ten final counts |

Each of two passes produced 144 verified menus and 40 observations before the menu. The menu cases cover both heaps, ARM and Thumb entry, both notification orders and notice kinds 0 and 14. Other profiles use two complementary starts each. One uses nested heap, ARM entry, bit `0x10` first and kind 14. The other uses the default heap, Thumb entry, opposite order and kind 0.

| Duplicate prepare after a failed read | Release and successful prepare |
| --- | --- |
| ![Simulated menu with the failure word retained](replay/v58-nested-duplicate.png) | ![Simulated menu after setup cleared the failure word](replay/v58-fallback-rebind.png) |

The logs and [eight screenshots](replay/v58-display-observations.md) matched on repeat. The images show menu stability after the drive checks. Twenty altered observations were rejected. The capture checks rejected missing, extra, renamed and substituted files.

The V57 trees, 6,478 V34–V57 startup cases, 262 previous screenshots and 52 inherited groups matched their baselines. Parallel execution exhausted host memory in eight startup groups and eight inherited groups. Those 16 groups matched on rerun with fewer jobs active. All eight V33 files matched three saved builds and eight single-file corruptions were rejected.

### Reproduce V58

Run from `platform/5DS.114` with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands with a fresh capture directory on each pass.

```sh
make prism-v58-test ROM="$ROM"
# Individual tests with screenshot collection
python3 -B phase4/test_startup_reuse.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_natural.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_guard_order.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_tuning.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_wake_idle.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_freshness.py build/prism-v33 "$ROM"
```

### V58 camera checklist

- [x] Check the V57 parents, earlier logs, prior screenshots and the unchanged V33 files.
- [x] Follow both startup calls, including the second guard after timeout. Separate normal startup posts from explicit repeat dispatch by name.
- [x] Trace the same drive object through duplicate prepare, release, failed identification and successful setup. Compare both state words and the later replies.
- [x] Follow a short request after idle through controller restart, readiness misses, callback, count and timer request.
- [x] Compare the reported sector count with the actual simulated buffer in five transfer cases.
- [x] Repeat all six groups and check eight menu captures independently of drive status.
- [ ] **Next offline work.** Run FileMgr and the pending worker on shared queues with elapsed time. Follow the second initializer beyond its guard and count actual posts. Locate ordinary name dispatch and drive release callers.
- [ ] Trace the first drive's enabled state, later release of outstanding activity, transfer status and the next sector consumer. Check data visibility and cache handling.
- [ ] Establish file mode, drive status, prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Verify peer timing, retries, key 2 format, natural notification overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V58 host tests, analysis, validation, simulator captures and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V57 sector recovery and read completion

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v57-camera-checklist) · [8 simulator screenshots](replay/v57-display-observations.md)

A retry can succeed after the recovery helper reports an error. The read wrapper checks how many sectors actually completed. The drive worker can finish its FileMgr wait with an error. Those are three different outcomes. In a separate scheduler test, one outstanding activity count survived another complete request and the task went back to sleep without requesting an idle timer.

### Recovery after the third failure

V56 supplied the recovery return. `test_startup_sector_recovery.py` now runs the helper at `0xFE2F15F0` from entry through return inside a one-sector read. All five cases start in mode 4 and supply three row failures. A fourth row, if reached, receives a successful response.

| Drive response | Recovery path | Helper return | Result of the original read |
| --- | --- | ---: | --- |
| Ready | Start, reset, identify, select timing | 0 | Fourth row completed one sector in mode 4 |
| First presence check fails | Returned before starting the drive | 1 | Drive remained enabled in this fixture. Fourth row completed one sector |
| Readiness never indicated | Three starts, three stops, 1,500 readiness polls | 1 | Disabled. Three more preliminary polls failed, zero sectors and failure word set |
| Device disabled at first reset poll | Started, issued the first two reset values and stopped at the poll | 1 | Three more preliminary polls failed, zero sectors and failure word set |
| Identification reports error status | Completed reset and issued identification. Read no identification words | 1 | Drive remained enabled. Fourth row completed one sector |

The restart uses the same readiness routine as the first drive worker. On success it clears device offset `+0x50` and sends a short command using the low half of `+0x8C`. Reset sends register 14 values 6, 2 and 0 with two requested delays of 10 and two polls with limit 5,000. Identification sends command `0xEC`, polls and checks status before reading 256 halfwords. With the synthetic identity used here the timing and feature steps issue `0xE3` and `0xEF` and set both mode fields to 1. The current retry still used mode 4. A fresh read selected mode 6.

At `0xFE2F19C6` the caller continues its loop for either helper result. The next poll determines whether it can reach a row transfer. The reset interruption deliberately changes the simulated enabled word. The two successful retries after errors use supplied positive responses. Their frequency on real media is unknown.

**Model boundary.** Recovery supplies zero as the base for the geometry output. The test temporarily models writable low RAM, checks four geometry words there and restores the previous bytes and page permissions. Setup uses a stack buffer. The live mapping remains unverified. Register responses, comparison, delays, locks, row preparation and transfers are simulated. No sector payload is read or validated.

### How callers consume sector counts

`test_startup_counts.py` follows the comparison at `0xFE2BF18C`. An exact count becomes status 0. A short count becomes 1. The relative entry adds the device base at `+0x64` before the same comparison. The test uses a base of 24 sectors.

| Read path | Completed / requested | What the caller observed |
| --- | --- | --- |
| Exact and partial controls | 257 / 257 and 256 / 257 | Status 0 and 1 respectively. The partial read latched the failure word |
| Sector-zero check | 0 / 1 | Released the 512-byte buffer and returned 1 before checking the sector signature |
| Relative two-sector check | 0 / 2 at sector 24 | Released the 1,024-byte buffer and returned 1 before parsing |
| Large read loop | 256 / 4,096 | Logged failure, ran cleanup, released the buffer and returned 0 |
| Large read loop after one full pass | 4,096 / 4,096 then 256 / 4,096 | Advanced by 4,096 sectors, then took the same cleanup path and returned 0 |
| Direct command `0x1002` | 0 / 1 | Passed zero to the diagnostic, kept the allocated buffer and returned its own status 0 |

The large loop is a separate registered read entry. Its outer zero means that the loop exited through cleanup. The tests supply the device handle, allocation and ancillary services. No ordinary startup invocation of this loop was established.

### From a failed read to FileMgr

`test_startup_read_event.py` starts with the V47 drive command pending. It supplies a ready drive, setup fields and zero completed sectors at the sector entry. The wrapper, consumer, drive handler, callback and FileMgr paths execute in the replay. The two-sector case supplies a successful earlier sector-zero check.

- A failed sector-zero check took the worker error path before the second bridge call.
- A failed two-sector check returned 1 through the second bridge call. Both paths reached drive stop, set `+0x50`, delivered FileMgr message `(6, 1, 1)` and published value 2 for `0x80000020`.
- The remaining sequencer mask changed from `0x102000` to `0x100000`. Completion of `0x2000` records that FileMgr handled the error. The tests do not connect an arbitrary later partial read to a new worker message.

### What clears the failure word

`test_startup_reopen.py` watches actual writes to `+0x54` on a reused device object. Six failed rows set it to 1 at `0xFE2F19D4`. Another read returned before lock acquisition. Explicitly invoking successful recovery as a control left the word set and the next read still returned early.

Setup at `0xFE2F2074` clears the word at `0xFE2F20A8` **before** reset and identification. The watch recorded the same 1 → 0 transition on successful setup, failed identification and two failed resets separated by a drive restart. Only successful setup returned the device pointer and was followed by a successful mode 6 read. The reused object retained its prior `+0x40` value of 1 even on setup failure. Neither field alone establishes readiness.

A separate preflight starts with `+0x50` set and `+0x54` clear. Successful recovery cleared `+0x50` before mode selection. Failed presence returned before the lock and left `+0x50` set. These calls were scheduled by the harness. Whether a later drive event naturally repeats setup on the same object remains open.

### Outstanding activity and idle service

`test_startup_activity.py` extends the two V56 schedules that each complete two sampling sweeps. After the second sweep the host submits one short request. The task takes the next pool record, executes its callback, releases one count, restores the pool and sleeps.

| Sampling requests | Count before → during → after the short request | Timer behavior |
| --- | --- | --- |
| Initial and after task sleep | 0 → 1 → 0 | Cancelled the existing timer at 3,117 ms and requested another at 3,119 ms |
| Initial, during the first sweep and after sleep | 1 → 2 → 1 | No timer request or cancellation. No queued short work remained |

For the balanced case the host delivered the requested callback after 4,000 ms. Bit 8 woke the task at 7,119 ms. The callback retired the timer handle while the task waited for the controller. After the supplied interrupt at 7,121 ms the task cleared controller state, updated 19 simulated pin registers, cleared bit 8 and slept. The alignment marker remained 1. The replay never injects an unrequested timer in the case with an outstanding count.

The separate startup copy checked the initialized values of the timer handle at `0x5BA0` and count at `0x5BA4` against the full copied range. They start at `0xFFFFFFFF` and zero. The test establishes the result of that copy in isolated memory. It gives no evidence of an automatic reset. Arrival times, controller responses, timer registration and interrupt delivery are controlled inputs.

### V57 validation and screenshots

| Test | Starts per run | Checked result |
| --- | ---: | --- |
| Sector recovery | 80 | 80 helper calls, 304 row requests, 4,096 identification words |
| Count consumers | 112 | 128 sector calls and 112 count comparisons |
| Reused device | 80 | 48 observed sets and clears, 32 preflight reads |
| First-drive errors | 32 | 32 error replies and 32 completions of `0x2000` |
| Activity | 4 | 8 sweeps, 4 later requests, 2 idle callbacks and a separate startup copy per run |
| **Total** | **308** | **304 verified menus and 4 scheduler observations before rendering** |

The first four tests cover both heaps, ARM and Thumb entry, both earlier completion orders and notice kinds 0 and 14. The scheduler uses two complementary starts per profile. One uses nested heap, ARM entry, bit `0x10` first and kind 14. The other uses the default heap, Thumb entry, opposite order and kind 0.

| Ready drive, fourth row completed | Readiness exhausted, zero sectors completed |
| --- | --- |
| ![Simulated menu after a mode 4 retry](replay/v57-nested-ready.png) | ![Simulated menu after three failed drive starts](replay/v57-fallback-unready.png) |

Both runs produced matching logs and [eight matching screenshots](replay/v57-display-observations.md). The harness resumes startup after each isolated read check, so the images show menu stability. Twenty altered observations were rejected. The screenshot checks rejected missing, extra, renamed and substituted files.

The two V56 trees, 6,170 V34–V56 startup cases, 254 prior screenshots and 52 inherited test groups matched. One V53 pipeline run stopped at emulator memory allocation under parallel load. Its rerun with fewer jobs active matched the previous log byte for byte. All eight V33 files matched three saved builds and eight single-file corruptions were rejected.

### Reproduce V57

Run from `platform/5DS.114` with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands with a fresh capture directory on each pass.

```sh
make prism-v57-test ROM="$ROM"
# Individual tests with screenshot collection
python3 -B phase4/test_startup_sector_recovery.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_counts.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_reopen.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_read_event.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_activity.py build/prism-v33 "$ROM"
```

### V57 camera checklist

- [x] Verify both V56 parents, earlier test outputs, previous screenshots and V33 file identity.
- [x] Trace third-failure recovery, preflight, readiness, reset, identification, mode selection and retry.
- [x] Compare exact, short and zero counts. Follow both first-drive read errors into FileMgr and check `0x2000` completion.
- [x] Watch the failure word through a second read, successful recovery and three setup outcomes.
- [x] Check a later short request, the outstanding activity count, timer service and the initialized count.
- [x] Reproduce the five test groups and verify eight menu captures separately from read outcomes.
- [ ] **Next offline work.** Locate ordinary sources of repeated sampling and later drive setup. Trace object reuse, the origin of the device enabled state, activity changes after idle and data freshness after readiness misses.
- [ ] Establish file mode, drive status, prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Verify peer timing, retries, key 2 format, natural notification overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V57 host tests, analysis, validation, simulator captures and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V56 sector retries and repeated sampling

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v56-camera-checklist) · [8 simulator screenshots](replay/v56-display-observations.md)

The sector caller retried the same sector when the row wrapper returned 1. In the scheduler replay a final sample error reached that caller, the retry completed and the caller reported one sector. A separate test found that a sampling request during a sweep produced one sweep in total. A request after the task went back to sleep started a second sweep.

### How the caller handles a row error

**Clarification to V55.** V55 entered at the argument setup with mode 2 supplied. V56 starts at the sector caller’s entry, `0xFE2F164C`. The caller selects mode 4 when the word at device offset `+0x90` differs from 1. When it equals 1, offset `+0x94` selects mode 6 for value 1 and mode 5 otherwise. All three modes use the queue for bit 2. The V55 mode 2 case remains a test of the other queue.

`test_startup_decisions.py` supplies the drive state, lock, preparation, status, row and recovery responses. The caller checks the low bit of the row return. A clear low bit advances the buffer and sector number by the completed chunk. A set low bit keeps both offsets unchanged. A failed preliminary poll and an odd row result count toward the same retry limit.

| Controlled input | Mode | Observed result |
| --- | ---: | --- |
| Row returns 0 | 4 | One sector completed on the first attempt |
| 1, 1, 0 | 5 | Two retries at the original offset, one sector completed |
| 1, 1, 1, 0 | 6 | Called recovery after failure 3, then completed one sector |
| Six results of 1 | 4 | Returned zero and set the device failure word at `+0x54` |
| First chunk succeeds, then six failures | 5 | Returned 256 of 257 sectors and set the failure word |
| 1, 1, 0, 1, 0 | 4 | The successful 256-sector chunk preserved the earlier failure count. Attempt 4 triggered recovery. All 257 sectors completed |
| Failed poll, row 1, failed poll, row 0 | 6 | Retried even after the recovery helper returned 1 |
| Row returns 2 | 6 | Clear low bit, all 257 sectors counted in one request |

The third failure reset the local counter and called the recovery helper once. Three further failures ended the call. After either terminal case a new call with the same device state returned zero before taking the lock. These tests check the reported count and device state. They use no media backend.

### From the last sample to the retry

`test_startup_sector.py` connects the complete caller to the mode 4 wrapper, semaphore, transfer task and callback. The caller enters at a supplied 42 ms, when the transfer task is waiting on the first of 512 samples. The first row stays queued until sampling ends. The table uses simulated milliseconds.

| Input | First row return | Readiness result on retry | Second row return | Caller’s completed count |
| --- | --- | --- | --- | ---: |
| All sample statuses normal | 0 at 1,593 | — | — | 1 |
| Final sample error, ready on poll 1 | 1 at 1,597 | 0 at 1,601 | 0 at 1,616 | 1 |
| Final sample error, ready on poll 3 | 1 at 1,597 | 0 at 1,625 | 0 at 1,640 | 1 |
| Final sample error, five polls miss | 1 at 1,597 | 1 at 1,659 | 0 at 1,674 | 1 |

With final interrupt status 2 the task entered local reinitialization at 1,578 ms. The mode 4 transfer cleared the error at 1,595 ms before reinitializing again. Its callback and waiting wrapper both returned 1. The caller immediately submitted the same buffer, sector 12 and count 1 under the original lock. The retry used a separate five-poll check with a 10 ms delay after each miss. Even after the fifth miss the task proceeded to service the row. With a normal supplied block response it returned 0. This distinction matters when interpreting an apparent success.

The replay supplies the caller’s arrival, outer lock and preparation services, task contexts, clock, data and interrupt status. No instruction time is charged. The tests do not establish the natural overlap frequency, actual latency or validity of returned media data.

### Drive worker retries

The first-drive worker and the sector recovery helper both call the readiness routine at `0xFE2E357A`. The worker replay follows the first-drive path through FileMgr. The sector decision test supplies the recovery helper’s result. Whether a sector error leads to a separate worker message remains open.

`test_startup_drive_retry.py` runs the start and stop routines that V47 supplied as services. The start routine made four short register 26 requests and set its enabled word. Returning either 0 or 1 from those four wrappers produced the same start sequence. The separate register 4 poll decided readiness.

| First-drive scenario | Start calls | Readiness polls | 10 ms waits requested | Stop entries | FileMgr reply |
| --- | ---: | ---: | ---: | ---: | --- |
| Immediately ready | 1 | 1 | 0 | 0 | Success |
| Ready on first poll of attempt 3 | 3 | 1,001 | 1,000 | 2 | Success |
| Never ready | 3 | 1,500 | 1,500 | 4 | Error |

The fourth stop entry on exhaustion saw the drive already disabled and issued no further short requests. Both success and error replies satisfied the earlier FileMgr completion check for `0x2000`. Poll totals exclude the initial register check. The delays are requested values, with no physical timing measurement.

### What requests another sweep

`test_startup_resample.py` observed registration of `fpga_tuning` during initialization. The callback and the startup path both increment the activity counter and set event bit 32. Calling the drive setup routine again with `0x5B90` already set skipped device initialization and posted no sampling event. The test invokes the registered callback at controlled times. No ordinary startup caller of that callback has been established.

| Callback timing after the initial request | Sweep ends (ms) | Final activity count | Timer observations after sampling |
| --- | --- | ---: | --- |
| No callback | 1,581 | 0 | Requested a 4,000 ms timer. Its callback posted bit 8 |
| During the sweep at 810 ms | 1,581 | 1 | No timer requested |
| After task sleep at 1,581 ms | 1,581 and 3,117 | 0 | Requested, cancelled on the new request, then requested again |
| During at 1,575 ms and after sleep at 1,581 ms | 1,581 and 3,117 | 1 | No timer requested |

Reasserting an already set bit left one pending event. Completion cleared bit 32 and decremented the counter once. The extra count was still present when the task slept, including after a later complete sweep. The test stops at that observation. It supplies timer registration, cancellation, the critical-section exit service and callback arrival. The timer-only control stops when bit 8 wakes the task.

### What resets the alignment marker

A successful initial sweep set `0x5B94`. A later sweep without a usable interval retained 1 and made 509 diagnostic calls. Re-entering guarded device setup also retained the marker. In `test_startup_marker_reset.py`, local device reinitialization left both `0x5B90` and `0x5B94` untouched when ready on poll 1, ready on poll 3 and after all 50 polls missed.

**One verified clearing path is the startup data copy.** On a separate simulated CPU, the stock copy loop restored the initialized data range from `0x4000` up to, but excluding, `0x1A770`. The store at `0xFE0A00E8` overwrote both pre-set words with zero. The test stopped before the subsequent zero-fill loop. A physical reset, independent watchdog action and other in-session clearing paths remain unverified.

### V56 validation and screenshots

| Replay | Starts per run | Checked outcome |
| --- | ---: | --- |
| Sector decisions | 128 | 496 attempts, 464 row requests and 80 recovery calls |
| Drive worker | 96 | 224 drive starts, 80,064 readiness polls and 80,000 waits |
| Local restart | 48 | Both markers retained. One separate startup copy cleared both words |
| Repeated sampling | 8 | 16 sample requests, 12 sweeps and 8 guarded setup calls |
| Scheduled sector caller | 8 | 14 mode 4 requests and 6 retries |
| **Total** | **288** | **272 verified menus and 16 observations before rendering** |

The first three groups cover both heaps, ARM and Thumb entry, both earlier completion orders and notice kinds 0 and 14. Each scheduler profile uses two complementary starts. One uses the nested heap, ARM entry, bit `0x10` first and kind 14. The other uses the default heap, Thumb entry, opposite order and kind 0.

| One sector completed on the first attempt | 256 of 257 sectors counted, failure latched |
| --- | --- |
| ![Simulated menu after a full return](replay/v56-nested-clean.png) | ![Simulated menu after a partial return](replay/v56-fallback-partial.png) |

Both runs produced matching logs and [eight matching screenshots](replay/v56-display-observations.md). Twenty altered observations were rejected. The screenshot checks rejected missing, additional, renamed and substituted files. Both V55 trees, 5,882 V34–V55 starts, 246 earlier captures and 52 inherited test groups matched. All eight V33 files matched three saved builds. Eight single-file corruption checks were rejected.

### Reproduce V56

Run from `platform/5DS.114` in the Magic Lantern fork with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation used these individual commands with a fresh capture directory per run.

```sh
make prism-v56-test ROM="$ROM"
# Individual tests with screenshot collection
python3 -B phase4/test_startup_decisions.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_drive_retry.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_marker_reset.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_resample.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_sector.py build/prism-v33 "$ROM"
```

### V56 camera checklist

- [x] Verify V55 trees, previous logs and screenshots, V33 identity and repeatability.
- [x] Trace caller mode selection, retry decisions, offset progress, partial counts and failure persistence.
- [x] Connect a final sample error to the mode 4 caller and its queued retry. Check first-drive start, stop, polling and FileMgr results.
- [x] Compare repeat callbacks during sampling and after task sleep. Check the timer and both markers across local reinitialization and the startup copy.
- [x] Include eight menu captures and verify the caller outcomes separately.
- [ ] **Next offline work.** Trace the sector recovery helper end to end, consumers of partial counts and the device failure-word clear. Check ordinary sources of repeat callbacks, later activity counter changes, timer service and data freshness after unsuccessful readiness polls.
- [ ] Identify file mode and drive status producers, real prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Establish peer timing, retries, key 2 format, natural notification overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V56 host tests, analysis, validation, simulator captures and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V55 error clearing and request scheduling

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v55-camera-checklist) · [8 simulator screenshots](replay/v55-display-observations.md)

A sample error can reach a later row request in the simulator. When the last sample reported an error, the short request completed with the flag still set. The first row transfer cleared the flag and returned 1 to its waiting caller. The next row transfer returned 0. In a separate replay, the alignment marker enabled diagnostics on the next sweep and could remain set even when that sweep failed.

### What clears the sample error

Interrupt 222 with status 2 set the word at `0x5B38`. A normal status 1 and the sample routine’s local reinitialization left it set. `test_startup_clear.py` kept the state from two samples and entered one of three transfer routines. At each checked branch the low bit of the semaphore result OR the error word selected the cleanup path. That path stored zero **before** cleanup and returned 1.

| Transfer in the replay | Zero store | Observed cleanup |
| --- | --- | --- |
| Linear, 128 bytes | `0xFE3DE68C` | Stopped the block operation |
| Two 64-byte rows, mode 2 | `0xFE3DE3FA` | Entered local reinitialization, which stopped the block operation and polled readiness |
| List with two 64-byte entries | `0xFE3DE870` | Stopped the block operation and released the active list state |

In 64 starts the flag changed from 1 to 0 with a successful take. In 16 timeout controls the supplied take result was 9 and the routine wrote zero to an already clear word. The other 16 controls completed without a store. A subsequent 128-byte transfer returned 0 without another clear in all 96 cases. The isolated test supplies the transfer entry, controller replies and take results while sampling bit 32 is still set. The scheduler test below checks the handoff through the queues.

### What reads the alignment marker

`test_startup_marker.py` dispatched a second sampling event with device RAM retained. Each second sweep read `0x5B94` once before the filter, once at each interior position and once at each row end. A nonzero marker enabled a diagnostic wrapper for all 509 reads. The calls covered one opening, 504 filtered values (positions 1–126 in four rows) and four row endings. Each formatting call had a corresponding flush. The test supplied those two services and checked the call order and interior values. It produced no device output.

| First sweep | Second sweep | Marker before → after second sweep | Second return | Diagnostic calls |
| --- | --- | --- | --- | ---: |
| All comparisons matched, no interval | Alignment passed | 0 → 1 | `0` | 0 |
| Alignment passed | Alignment passed | 1 → 1 | `0` | 509 |
| Alignment passed | All comparisons matched, no interval | 1 → 1 | `0xFFFFFFFF` | 509 |
| Alignment passed | Three unsuccessful checks | 1 → 1 | `0xFFFFFFFF` | 509 |
| Alignment passed | Isolated match filtered out | 1 → 1 | `0xFFFFFFFF` | 509 |
| All comparisons matched, no interval | Three unsuccessful checks | 0 → 0 | `0xFFFFFFFF` | 0 |

Only success wrote 1 at `0xFE3DF742`, after the diagnostic decisions. Of 80 second sweeps ending with the marker set, **48 had failed**. The latest return value distinguishes those failures. The earlier initialization flag at `0x5B90` remained set. Other consumers and the marker’s lifetime across device restarts remain open.

### How requests wait during sampling

`test_startup_scheduling.py` resumes the transfer task after 19 startup requests. A simulated priority-25 caller uses the startup task slot at the 42 ms cleanup boundary. The priority-21 transfer task waits for controller and block interrupts during 512 matching comparisons. Requests enter through firmware wrappers at selected waits. The replay executes the queue operations, semaphore waits, task selection, interrupt handlers and callbacks. It supplies the task contexts, caller entry times, clock, data and interrupts.

- Short requests use event bit 4 and a pool of 32 records. The synchronous wrapper requested a 5,000 ms wait.
- The two row queues share eight records. Mode 2 selected bit 1 and mode 4 selected bit 2. The synchronous row wrapper requested a 60,000 ms wait.
- The first-drive routine issued a synchronous register 26 write. A second caller entered at its argument setup and requested one 512-byte row. Both reached the instruction following the call. The replay stops there for those callers.

| Profile | Submission order | Post times (ms) | Bit 32 cleared (ms) | Callback times in service order (ms) | Synchronous return (ms) |
| --- | --- | --- | ---: | --- | --- |
| Reverse arrival | Mode 4, mode 2, short | 42, 810, 1,575 | 1,578 | 1,580, 1,587, 1,602 | — |
| Short read | Short | 42 | 1,578 | 1,580 | 1,580 |
| First drive | Short | 42 | 1,578 | 1,580 | 1,580 |
| One 512-byte row | Mode 2 | 42 | 1,578 | 1,585 | 1,585 |
| Two 64-byte rows | Mode 2 | 42 | 1,578 | 1,585 | 1,585 |
| Mixed | Mode 4, short, mode 2 | 42, 810, 1,575 | 1,578 | 1,580, 1,587, 1,602 | 1,587 |
| Mixed with final sample error | Mode 4, short, mode 2 | 42, 810, 1,575 | 1,580 | 1,582, 1,591, 1,606 | 1,591 |

All three profiles with requests on every queue serviced **short → mode 2 → mode 4**. The event word retained the request bits when bit 32 cleared. The synchronous mode 2 caller resumed at the next transfer wait, before the mode 4 callback. At the next queue scan all three queues were empty, both pools were full and the event word was zero.

**Last-sample error.** Only the supplied final sample status changed from 1 to 2. At 1,578 ms local reinitialization began with the flag set. At 1,582 ms the short callback still saw it set. At 1,589 ms the mode 2 path reached its zero store with the flag set and then entered reinitialization with it clear. The callback and waiting caller both received 1. Mode 4 completed with 0. The row interrupts had normal status throughout.

**Timing limits.** Interrupt 270 arrived 2 ms after each controller request. Interrupt 222 followed 1 ms later for each sample. The simulated clock charges no instruction time. Each reinitialization received a ready response on its first poll. The results show how these requests are scheduled once queued. Whether these callers arrive naturally during a sweep on a 5DS remains unknown.

### V55 validation and screenshots

| Replay | Starts per run | Checked outcome |
| --- | ---: | --- |
| Paired sweeps | 96 | 192 sweeps, 32,576 diagnostic calls, 96 verified menus |
| Error clearing | 96 | 64 prior errors cleared, 16 zero-to-zero stores, 96 clean follow-ups |
| Scheduling | 14 | 26 callbacks, 12 synchronous returns, both pools restored |
| **Total** | **206** | **96 menus and 110 observations before rendering** |

The first two tests used both heap paths, ARM and Thumb entry, both earlier completion orders and notice kinds 0 and 14. Each of the seven schedules used two starts. One used the nested heap, ARM entry, bit `0x10` first and notice kind 14. The other used the default heap, Thumb entry, the opposite order and kind 0.

| Second sweep passed and set the marker | Second sweep failed with the marker still set |
| --- | --- |
| ![Simulator menu after first alignment success](replay/v55-nested-acquire.png) | ![Simulator menu after failure with a prior success](replay/v55-fallback-failed.png) |

Two runs matched on logs and [all eight captures](replay/v55-display-observations.md). The checks rejected 18 altered observations and missing, substituted, additional or renamed screenshots. Both V54 trees, 5,676 V34–V54 starts, 238 earlier screenshots and 52 inherited test groups matched. All eight V33 files matched three saved builds. Eight single-file corruption checks were rejected.

### Reproduce V55

Run from `platform/5DS.114` in the Magic Lantern fork with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands with a fresh capture directory per run.

```sh
make prism-v55-test ROM="$ROM"
# Individual tests with screenshot collection
python3 -B phase4/test_startup_marker.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_clear.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_scheduling.py build/prism-v33 "$ROM"
```

### V55 camera checklist

- [x] Verify both V54 trees, earlier logs and images, and V33 package identity.
- [x] Trace the three transfer cleanup paths and verify clean follow-up transfers.
- [x] Check marker reads, filtered diagnostic values and retained success across two sweeps.
- [x] Follow short and row requests through sampling, callbacks and synchronous returns. Carry a final sample error into queued service.
- [x] Compare menu pixels independently of the marker and include eight simulator captures.
- [ ] **Next offline work.** Follow the callers after return 1, including retries and propagation to the drive worker. Locate ordinary submission points relative to sampling and the source of repeated sample events. Check marker reset and other consumers.
- [ ] Identify file mode and drive status producers, real prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Establish peer timing, retries, key 2 format, natural notification overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V55 host tests, analysis, validation, simulator captures and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V54 sample selection and queued work

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v54-camera-checklist) · [8 simulator screenshots](replay/v54-display-observations.md)

The transfer task finishes its sample sweep and any alignment checks before clearing event bit 32. In the scheduler replay, short requests posted during the sweep raised bit 4 and stayed queued until bit 32 cleared. A separate error-status test showed that a normal second interrupt could still lead to another local reinitialization. The simulated menu looked the same across different alignment outcomes.

### How the sweep selects a position

`test_startup_sweep.py` continues the V52 transfer task at a controlled pause after the 19 startup transactions. The routine compares 292 bytes at each of 128 positions in each of four groups. A match produces 0 and a mismatch produces 1. The test supplies the buffer contents, controller service, queues and waits. The firmware performs the comparisons, filtering, selection and alignment checks.

1. The filter visits positions 1 through 126. It changes a match between two mismatches to a mismatch. Two adjacent matches survived in the tested window.
2. The next pass records the first two transitions in each group. For a completed interval it calculates the width and the midpoint, rounding down. Further transitions did not change that record.
3. With no second transition in any group, the routine releases the buffer and returns `0xFFFFFFFF`. That includes a table of all matches.
4. For a mismatch interval bounded by matches, the earliest starting position wins. Ties kept the lower group index. The next check uses the group two places away modulo four and the selected midpoint. With only bounded match intervals, the tested selection retained the initial group index 3.

Group and position indices start at zero. In the competing case, groups 1 and 2 first changed at position 14. Group 1 changed back at 35, so the check used position 24 in group 3. In the wrap case the selection went from group 3 to group 1. An independent scan of the filtered rows checked the two transition positions, initial value, width, midpoint and interval type.

| Input pattern | Source → checked group | Position | Additional comparisons | Marker at return |
| --- | --- | ---: | ---: | ---: |
| All matches | None | — | 0 | 0 |
| Single transition | None | — | 0 | 0 |
| Isolated match between mismatches | None after filtering | — | 0 | 0 |
| Earlier interval in group 3 | 3 → 1 | 24 | 1 | 1 |
| Two adjacent matches in each group | 3 → 1 | 11 | 1 | 1 |
| Competing intervals | 1 → 3 | 24 | 1 | 1 |
| First check shifted, next equal | 1 → 3 | 24 | 2 | 1 |
| First check shifted, next two different | 1 → 3 | 24 | 3 | 0 |

**Alignment.** A one-halfword shift in the 16-byte region starting at offset `0x70` led to adjustment 6. A further mismatch led to adjustment 7. A matching check set the marker at `0x5B94` and returned 0. The three-check failure returned `0xFFFFFFFF` with the marker clear. Both paths requested that event bit 32 be cleared. These values describe the observed branch decisions. The physical meaning of the settings remains open.

### When queued requests resume

`test_startup_drain.py` uses the V53 scheduler and keeps the startup task at its 42 ms cleanup boundary. The transfer task is already waiting for the first controller response. An asynchronous caller posts ordinary short requests through the firmware submission routine at selected waits. The replay runs the queue operations, interrupt handlers, semaphore operations, transfers and callbacks. It supplies task context restoration, the clock, peripheral data and interrupt arrivals.

| Schedule | Request posts (ms) | Bit 32 cleared (ms) | Callback times (ms) |
| --- | --- | ---: | --- |
| Uniform data, empty queue | — | 1,578 | — |
| Uniform data, three requests | 42, 810, 1,575 | 1,578 | 1,580, 1,582, 1,584 |
| One extra alignment check | 42, 1,578 | 1,581 | 1,583, 1,585 |
| Same check, interrupt 222 first | 42, 1,066 | 1,068 | 1,070, 1,072 |

In the first three schedules, interrupt 270 arrived 2 ms after each controller request and interrupt 222 followed 1 ms later. That gives 512 × 3 ms plus the initial 42 ms, with another 3 ms for an alignment check. In the last schedule, 222 arrived after 1 ms and its token was available when 270 arrived after 2 ms. All times use a simulated clock with no charge for instructions. They are examples of ordering, with no measured 5DS latency or natural arrival rate.

With work pending, the event word held 36 during sampling, then 4 after the clear. The task consumed the requests in posting order. All 32 short request records were free at the next queue scan, the command queue was empty and the event word was zero. The empty-queue and three-request runs reached the clear at the same time. The timing experiment used asynchronous submissions and left the other queues empty.

### How an error affects the next sample

`test_startup_sample_status.py` supplies interrupt 222 status words for two consecutive samples. A normal status of 1 after status 2 left the recorded error flag at `0x5B38` set. Both semaphore takes returned 0. The task still entered local device reinitialization twice, each time receiving a ready response on the first poll.

| Interrupt status words | Flags at the two returns | Local reinitialization times (ms) |
| --- | --- | --- |
| 1, 1 | 0, 0 | None |
| 2, 1 | 1, 1 | 45, 50 |
| 1, 2 | 0, 1 | 48 |
| 2, 2 | 1, 1 | 45, 50 |

The first supplied buffer matched and the second differed. The comparison returned 0 then 1 in all four cases. The flag remained set through the second comparison when either interrupt reported an error. The test stops there. It leaves the eventual clear, real data freshness and independent recovery open.

### V54 validation and screenshots

| Replay | Starts per run | Checked outcome |
| --- | ---: | --- |
| Isolated sweep | 128 | 65,536 comparisons plus 128 alignment checks, 64 marked successes, 128 verified menus |
| Scheduler and queue | 8 | 4,096 comparisons plus 4 alignment checks, 14 queued requests serviced |
| Two consecutive samples | 64 | 128 successful sample takes, 80 local reinitializations |
| **Total** | **200** | **128 menus and 72 earlier observations** |

The isolated sweep and status tests covered both heap paths, ARM and Thumb entry, both earlier completion orders and notice kinds 0 and 14. For each scheduler scenario, one start used the nested heap, ARM entry, bit `0x10` first and notice kind 14. The other used the default heap, Thumb entry, the opposite order and kind 0. The scheduler and status tests stopped before rendering.

| First alignment check matched | All three alignment checks failed |
| --- | --- |
| ![Simulated Shoot menu after a match](replay/v54-nested-center.png) | ![Simulated Shoot menu after three unsuccessful checks](replay/v54-fallback-failed.png) |

Two runs produced matching logs and [eight matching screenshots](replay/v54-display-observations.md). Sixteen altered observations were rejected. The screenshot checks rejected missing, extra, renamed and substituted files. Both V53 trees, 5,476 V34–V53 starts, 230 earlier screenshots and 52 inherited test groups matched. All eight V33 files matched three previous builds. Eight single-file corruption checks were rejected.

### Reproduce V54

Run from `platform/5DS.114` in the Magic Lantern fork with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands with a fresh capture directory per run.

```sh
make prism-v54-test ROM="$ROM"
# Individual tests with screenshot collection
python3 -B phase4/test_startup_sweep.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_drain.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_sample_status.py build/prism-v33 "$ROM"
```

### V54 camera checklist

- [x] Verify both V53 trees, earlier logs and images, and V33 package identity.
- [x] Follow all 512 samples through filtering, transition selection, paired-group checks and alignment retries.
- [x] Verify event bit 32 clearing and short request processing with the scheduler and both interrupt orders.
- [x] Check interrupt 222 error status, semaphore results and local reinitialization across two samples.
- [x] Compare rendered pixels and alignment results independently. Include eight simulator captures.
- [ ] **Next offline work.** Find what clears the sample error flag and what consumes the alignment marker. Trace normal callers during sampling, synchronous waits and other queues. Check which timings have evidence from ordinary startup.
- [ ] Identify file mode and drive status producers, real prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Establish peer timing, retries, key 2 format, natural notification overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V54 host tests, analysis, validation, simulator captures and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V53 startup timing and drive replies

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v53-camera-checklist) · [8 simulator screenshots](replay/v53-display-observations.md)

Startup can finish its one-second wait with a transfer still in progress or with all 19 transfers complete and the device worker in its last wait. Both orders occurred with the same task priorities. The simulator controls the response times. Ordinary 5DS latency and the likelihood of either order remain unknown.

### Startup and device work on one clock

`test_startup_pipeline.py` connects the device worker, FpgaDMA and the startup task on the same DryOS timer list. The replay follows the direct write and readiness reads, then the native queue operations, transfer callbacks and repeated waits up to startup cleanup. The three task priorities are 17, 21 and 25 respectively. Startup enters its wait when first scheduled. The GPIO check passes on its first sample.

| Interval per controller request | Ready read | Interrupt 186 at | Queued requests finished | Startup cleanup at | Device state at cleanup |
| ---: | ---: | ---: | ---: | ---: | --- |
| 2 ms | 1 | 11 ms | 19 | 42 ms | Earlier signal consumed |
| 1 ms | 1 | 50 ms | 19 | 50 ms | Signal during final wait |
| 1 ms | 1 | Absent | 19 | 121 ms | Final wait expired |
| 42 ms | 1 | Absent | 19 | 982 ms | Final wait expired |
| 42 ms | 5 | Absent | 16 | 1,000 ms | Transfer 17 pending |
| 43 ms | 1 | Absent | 19 | 1,000 ms | Final wait pending |
| 43 ms | 1 | 950 ms | 19 | 950 ms | Signal during final wait |
| 48 ms | 1 | Absent | 18 | 1,000 ms | Transfer 19 pending |

With readiness on read one, the final wait begins after 21 responses. At 42 ms each, that is 882 ms. A further 100 ms fits. At 43 ms each it begins at 903 ms, leaving 97 ms. A signal at 950 ms changes the outcome. At the same 42 ms interval, four extra reads and four 10 ms delays also put startup first. These are examples under a uniform simulated interval. The replay charges no time for instructions and excludes simultaneous deadlines.

**Queue use.** Interrupt 270 released the controller wait. The transfer callback then released the device worker, which could submit another request before the old record returned to the pool. The low point was 30 of 32 free records across all eight schedules. No queue exhaustion occurred.

**Final signal.** Interrupt 186 supplied a separate semaphore. Both a successful take and timeout status 9 led to event bit 32, the initialization flag and the outer signal. In 80 starts the transfer task began its next sample before startup resumed. In the other 48 starts the startup wait returned 9 and cleanup deleted the startup semaphore with either a transfer (32) or the final wait (16) pending. The test stops there. It does not run a late return through the V51 diagnostic.

### What the first follow-up sample measures

`test_startup_followup.py` repeats the 2 ms interval case with cleanup at 42 ms and parks the sequencer there. The transfer task has already started the first 292-byte sample. Interrupt 270 at 44 ms releases the controller wait. Interrupt 222 has a separate semaphore. At 43 ms it leaves a signal for the second take, while at 45 ms it wakes a waiting task. Without 222, the second wait has a deadline of 1,044 ms.

On expiry, the task ran local device reinitialization and polled for readiness up to 50 times. The first ready reply ended polling at 1,046 ms. Readiness on the third poll ended it at 1,070 ms. Fifty unsuccessful polls with 10 ms delays ended at 1,644 ms. Each poll used the same 2 ms controller interval.

**The sample result describes the comparison.** After all 50 unsuccessful polls, a prefilled matching buffer still returned 0 after 73 words. Changing word 37 returned 1 at that word. The test supplied buffer contents independently of interrupt arrival. It cannot establish whether hardware delivered fresh data. Event bit 32 remained set at the observation point. This local retry gives no evidence of a camera watchdog, a system reset or peer recovery.

### Which drive replies release FileMgr

`test_startup_replies.py` continues V52 preparation with two drives present. It supplies event 15 at the registered callback after prepare, then follows message 6 through the actual FileMgr queue and worker. Each reply sets that drive's done flag and requests five property updates. With both drives requested in mode 0, either order completes on the second reply. With only drive 1 or drive 2 requested, one reply suffices. When drive 2 was required and its reply was withheld, only `0x2000` remained after the other stage signal.

Modes 1 and 2 took an additional comparison path with equal lookup results supplied. In the matched mode 2 pair, a drive 2 error changed the requested status from 1 to 2. Both runs released `0x2000` and reached the same menu. This establishes completion accounting. Media availability, the timing of real replies and persistence of property updates remain unverified. The earlier `0x80` completion preceded the replies in every case.

| Drive 2 then drive 1 | Drive 2 reported an error |
| --- | --- |
| ![Reverse reply order in the simulator](replay/v53-nested-reverse.png) | ![Simulated menu after a drive error](replay/v53-fallback-error.png) |

### V53 validation and screenshots

| Test | Starts per run | Observation |
| --- | ---: | --- |
| Startup timeline | 128 | 80 with follow-up started, 48 with device work pending |
| First follow-up sample | 128 | 112 comparisons including 64 after timeout, 16 waiting for interrupt 222 |
| Drive replies | 128 | 112 verified menus, 16 waiting for drive 2 |
| **Total** | **384** | **112 menus and 272 earlier observations** |

Each of the 24 schedules covered both heap paths, ARM and Thumb entry, both earlier completion orders and startup notice kinds 0 and 14. Two runs produced matching logs and [eight matching screenshots](replay/v53-display-observations.md). Twenty-one altered observations failed their checks. Missing, additional, renamed and substituted screenshots were rejected.

Both V52 trees, 5,092 V34–V52 starts, 222 earlier screenshots and 52 inherited test groups matched. All eight V33 files matched three prior builds. Each single-file corruption check was rejected.

The simulator supplies task records, context restoration, worker retirement, clock readings, peripheral values, interrupt entry and selected services. It runs the task bodies, queue operations and deadlines within those limits. The drive replay is separate from the timing experiments.

### Reproduce V53

Run from `platform/5DS.114` in the Magic Lantern fork with Python 3, Unicorn 2.1.4, the verified V33 package and the private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands with a fresh capture directory for each run.

```sh
make prism-v53-test ROM="$ROM"
# Individual tests with screenshot collection
python3 -B phase4/test_startup_pipeline.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_followup.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_replies.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V53 camera checklist

- [x] Verify both V52 trees, earlier logs and screenshots, and V33 package identity.
- [x] Connect direct checks, queue handoff and repeated waits on one timer list. Measure free records and identify outstanding work at startup cleanup.
- [x] Trace interrupt 186, the final 100 ms wait and event bit 32. Separate interrupts 270 and 222 during the first sample.
- [x] Follow local retry through readiness and exhaustion. Compare matching and changed buffers after timeout.
- [x] Replay drive replies in both orders, with one requested drive, a reported error and a missing second reply. Check the queue, property calls and menu.
- [ ] **Next offline work.** Follow the remaining sample loop, how results are used, when bit 32 clears and what happens to queued work. Check error status and which delays have evidence from ordinary startup.
- [ ] Identify the producers of file mode and drive status, actual prepare reply timing and independent completion of `0x80` or `0xC00`.
- [ ] Establish 5DS peer timing, retries, key 2 format, natural overlap and abort acknowledgment. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V53 host tests, analysis, validation, simulator captures and documentation for the personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V52 transfer timing and drive readiness

**December 29, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v52-camera-checklist) · [8 simulator screenshots](replay/v52-display-observations.md)

**The order in which the waits start matters.** The controller and startup each have a one-second timeout. In the schedule with a 100 ms poll delay, startup began waiting first. At one second it deleted its semaphore while the controller task and the device worker were both asleep. When both one-second timers expired together, the controller task ran first.

The timer test supplied the clock and device inputs. It shows how startup can finish first without overriding the scheduler. We have no measurement of how long a 5DS takes to respond. The complete initialization, shared timer, serial and drive tests below are separate replays.

### Who completes the device request

The device worker creates a priority-21 task named `FpgaDMA`. The initializer creates two 32-entry queues and three eight-entry queues. It puts 32 short request records into the free queue and eight longer records into another pool. Event bit 4 tells the transfer task to service the short queue.

1. Before the queued requests, initialization issues a direct write and checks for a read result of `0x11`. A mismatch leads to a 10 ms delay, including after the fifth unsuccessful read.
2. Each of the next 19 calls creates its own semaphore. The worker posts a descriptor with a callback and waits up to five seconds. The transfer task takes that descriptor, starts the controller operation and waits up to one second on a different semaphore.
3. The registered handler for interrupt 270 clears the controller status and signals its semaphore. The transfer task invokes the descriptor callback. That callback stores the result and signals the five-second wait. The transfer task returns the descriptor to its pool.
4. The final queued read is compared with `0x0B0B`. Another 100 ms wait follows on a third device semaphore, associated with interrupt 186. The test supplied a timeout for that last wait in every profile. The initialization flag still became 1.

| Supplied input | Direct reads | 10 ms delays | Calls to handler 270 | Observed outcome |
| --- | ---: | ---: | ---: | --- |
| Ready on first read | 1 | 0 | 21 | All 19 callbacks ran |
| Ready on fifth read | 5 | 4 | 25 | All 19 callbacks ran |
| Five mismatches | 5 | 5 | 25 | The check logged failure and the caller continued |
| Error status on the last queued read | 1 | 0 | 21 | The handler flagged the status and the read returned the supplied value |
| Timeout on the last queued read | 1 | 0 | 20 | No final interrupt. The callback delivered zero from the simulated data register and the comparison logged a mismatch |

The readiness poll succeeded on sample one. The queue services, allocation, delay results, selected register values, interrupt arrival and switches were supplied. The test ran the submission code, task body, controller operation, interrupt handler, callback and return paths. Across 80 starts, the test checked 1,520 queued callbacks. The flag alone cannot establish successful device communication.

### Three waits on one timer list

The second test used DryOS scheduling and semaphore operations for the first queued write. The task priorities were 17 for device initialization, 21 for the transfer task and 25 for startup. We restored contexts at the selected switches. The harness supplied the ready task records, queue handoff, time readings and any interrupt arrival. Times below are measured from the first simulated wait or delay.

| Schedule | Startup due | Controller due | Transaction due | Observation |
| --- | ---: | ---: | ---: | --- |
| Aligned, no interrupt | 1,000 ms | 1,000 ms | 5,000 ms | Both one-second waits expired. The transfer task ran first, processed its timeout and woke the device worker. |
| Startup starts 20 ms later | 1,020 ms | 1,000 ms | 5,000 ms | The transfer timed out. The first transaction returned while startup still waited. |
| Worker sleeps for 100 ms first | 1,000 ms | 1,100 ms | 5,100 ms | Startup returned 9 and deleted its semaphore with both other waits still pending. |
| Same sleep, supplied interrupt before expiry | 1,000 ms | 1,100 ms | 5,100 ms | The handler woke the transfer task. The first transaction returned while startup still waited. |

The sleep is the delay primitive used at the midpoint of the readiness poll. We isolated it from the direct checks and subsequent work to test ordering. These 64 starts stop at cleanup or the first transaction return. They establish neither the real start offsets nor whether all remaining work finishes before cleanup.

### What the abort sender finishes

The third test continued V51's controlled diagnostic with the worker suspended. It entered the request and word handlers with simulated registers and idle input. With no request, the abort remained queued. After two output words the slot was active and the cursor was four bytes into the frame. With four clock completions the slot became free, the read cursor advanced and a further idle request produced no repeat. With the sender disabled the queue stayed empty.

All 64 starts reached the same simulated menu. The test rechecked the worker state and retained code 29 after rendering. The local transfer gives no evidence of an acknowledgment, cancellation, watchdog operation or reset on the peer.

| Two words emitted, slot active | Four clock completions, slot free |
| --- | --- |
| ![Simulated menu while local transmission is incomplete](replay/v52-nested-partial.png) | ![Simulated menu after the local sender released the slot](replay/v52-nested-complete.png) |

### When FileMgr clears the skip flags

We delivered kind-13 properties with drives 1 and 2 enabled and present. Drive 3 was disabled and absent. The count completed before prepare in all 128 starts. The tests supplied the property values and retained the service boundary at each drive request. No storage operations ran.

| File mode | Drive values | Status with bit 1 set | Flags after message 0 | Flags after prepare | Requests |
| ---: | --- | --- | --- | --- | --- |
| 0 | 000 | None | 111 | 111 | None |
| 0 | 111 | None | 000 | 000 | 1 and 2 |
| 0 | 010 | None | 101 | 101 | 2 |
| 0 | 000 | Drive 1 | 111 | 011 | 1 |
| 0 | 000 | Drive 2 | 111 | 101 | 2 |
| 1 | 010 | None | 000 | 000 | 1 and 2 |
| 2 | 000 | Drive 1 | 000 | 000 | 1 and 2 |
| 1 | 000 | None | 111 | 111 | None |

Each digit represents one drive in order. A zero drive value set its skip flag. In the tested modes 1 and 2, message 0 cleared all three flags if an enabled drive was unskipped or a present drive had the tested status bit. Mode 1 retained the flags when both enabled drives were skipped and that bit was clear. During prepare, status bit 1 (mask `0x02`) cleared the individual flag, requested status zero and drive value one, and allowed that drive's request.

When both drives were skipped, prepare completed immediately. When a request went out, the test stopped with only `0x2000` outstanding because no drive reply was supplied. These cases do not establish an independent completion of `0x80`.

### V52 validation and screenshots

| Test | Starts per run | Verified menus | Earlier observations |
| --- | ---: | ---: | ---: |
| Device initialization and transfer task | 80 | 80 | 0 |
| Shared timer list | 64 | 0 | 64 |
| Diagnostic serial output | 64 | 64 | 0 |
| Present drives and skip flags | 128 | 32 | 96 |
| **Total** | **336** | **176** | **160** |

Each schedule covered both heaps, ARM and Thumb entry, both earlier completion orders and startup notice kinds 0 and 14. Two runs produced matching logs and [eight identical simulator images](replay/v52-display-observations.md). Sixteen altered observations were rejected. The screenshot checks rejected missing, renamed, additional and substituted files.

We compared both V51 parent trees, 4,756 previous V34–V51 starts, 214 earlier screenshots and 52 inherited test groups. The V33 package matched all eight files in three previous builds. Eight single-file corruption checks failed as expected.

### Reproduce V52

Run in `platform/5DS.114` of the Magic Lantern fork with Python 3, Unicorn 2.1.4, the verified V33 package and private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands with a fresh capture directory per run.

```sh
make prism-v52-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_fpga.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_timeline.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_abort.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_media.py build/prism-v33 "$ROM"
```

### V52 camera checklist

- [x] Recheck both V51 commits, previous tests and screenshots, and V33 package identity.
- [x] Follow the direct readiness checks, all 19 queued transfers, handler 270 and descriptor callbacks.
- [x] Compare three DryOS waits with aligned and staggered origins. Check the result with and without an interrupt.
- [x] Trace the abort through the local serial handlers and verify the suspended worker after rendering.
- [x] Compare skip flag clearing and prepare requests with two drives present.
- [ ] **Next offline work.** Connect the direct checks, actual queue handoff and repeated waits on one timeline. Follow interrupt 186 and event bit 32, including the final wait and completion timing. Determine which delays can arise during ordinary startup.
- [ ] Trace the sources of the file mode and drive status values and actual replies to prepare. Check which events can independently complete `0x80` or `0xC00`.
- [ ] Establish 5DS peer timing, retries, key 2 format, natural overlap and acknowledgment of the abort. Seek independent cancellation, watchdog or reset evidence.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V52 host tests, analysis, validation, simulator captures and documentation for the personal forks. V33 is unchanged. No camera or SD operations or upstream submissions were made.

## V51 device waits and diagnostic delivery

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v51-camera-checklist) · [8 simulator screenshots](replay/v51-display-observations.md)

**Startup can delete its semaphore while the device worker is still waiting for a transfer.** The first device transaction used a five-second wait. Startup used a separate one-second wait. With completion still outstanding at one second, DryOS woke startup and left the worker asleep. The actual device latency and the offset between those waits remain unknown.

**A visible menu can coexist with a suspended worker.** In a separate replay of the V50 late return, the diagnostic suspended the device worker. The sequencer continued. With the sender enabled, the property manager queued an abort request. The simulated peer never replied. The screenshots establish what the local renderer displayed under those conditions.

### Which task runs at the deadline

We used the captured priorities, a supplied low-priority task and the DryOS ready rows. Activation selected the priority-17 worker over the priority-25 sequencer. The tests ran the delay and semaphore primitives and the shared timer list. The harness supplied clock readings and restored task contexts at switch boundaries. Both waits start at the same simulated time to isolate their durations.

| Timer service and remaining work | Selected first | Startup wait result | Tokens at deletion |
| --- | --- | ---: | ---: |
| 100 ms or one nanosecond before one second | Worker | 0 | 0 |
| At one second or one nanosecond later, both timers due | Worker | 9 | 1 |
| Worker resumes at 100 ms and is still runnable at one second | Worker | 9 | 1 |

When both tasks became ready, the higher-priority worker gave the semaphore before startup could delete it. Expiry preserved the timeout result even with a token available. The two one-nanosecond offsets test the comparison in software. They do not measure the camera clock. This test isolates the 100 ms poll delay and the final give. The worker's other services and retirement were supplied.

### The longer device wait

On a successful poll, initialization calls the same transaction wrapper 19 times. The wrapper creates a separate semaphore, submits a request with a callback and waits up to 5,000 ms on that semaphore. This is distinct from both the midpoint delay and the later 100 ms take in V49.

V51 entered the first of those calls, checked the request descriptor, and ran the two waits and their timers. The transfer queue, buffer allocation, signal service and interrupt arrival were supplied. The response controls invoked the callback recorded in the descriptor.

| First transfer completion | Observation |
| --- | --- |
| Just before one second | The callback woke the worker. With subsequent work modeled as immediate, startup returned 0. |
| After expiry, before rescheduling | Both tasks were ready. The worker ran first. With subsequent work modeled as immediate, startup returned 9 and deleted a semaphore holding one token. |
| Still outstanding at cleanup | The sequencer deleted its own semaphore. The worker remained on the other semaphore with its five-second timer still armed. |
| Supplied just after cleanup | The callback woke the worker. The first transfer returned the supplied result and released its own semaphore. The replay stopped before the second transfer. |

The last two schedules reached cleanup without manually selecting the sequencer over a ready worker. A later transfer response is sufficient to explain how the worker could still be running after deletion. We have no measurement of whether the first or any subsequent 5DS transaction actually spans this interval. These tests stop at cleanup or first transfer return. The diagnostic test below starts separately from V50's controlled late return.

### Worker suspension and the abort request

1. Startup registered the diagnostic handler. When the worker tried to give the already deleted semaphore, the handler identified the current task and submitted value 29 for `0x80030002`.
2. The handler requested suspension of the worker. DryOS removed its priority-17 ready entry, recorded suspended state 2 and selected the sequencer. The startup mask was still `0x106080`.
3. The manager processed the diagnostic after the first sequencer registration. The existing owner retained 29 and translated it into an abort request for `0x80030001`. V37 tested this translation with a directly supplied value. V51 used the packet created by the registered handler and followed the second owner.
4. That owner submitted a group-3, kind-3 notice. With the initialized sender gate enabled, the transmit cursor advanced and the RAM signal word changed. With the gate disabled, neither changed. Neither schedule included a peer or a physical transport.

The replay modeled task-name lookup, logging, diagnostic output, allocation and acceptance of both manager posts. It dispatched the captured packets in order and restored the selected sequencer context. It used a separate task lookup for the worker. The worker stayed suspended through the menu check. The local queue entry establishes no peer action, cancellation, watchdog operation or reset.

### Drive values during delivery

The next test changed the three group-three drive values in the kind-13 body. The previous test held them at 1. Each update supplied a full body to the decoder, with the same eleven selected fields as V50. The changes were scheduled between manager registrations or file dispatches. The test kept the presence fields clear.

| Change | Values read by drives 1, 2 and 3, in order | Final skip flags |
| --- | --- | --- |
| Zero between the first two manager registrations | `0`, `0`, `0` | 1, 1, 1 |
| Zero after subscription, before drain | `00`, `00`, `00` | 1, 1, 1 |
| Zero then one before drain | `111`, `111`, `111` | 0, 0, 0 |
| Restore one after the first drive reads zero | `011`, `111`, `111` | 1, 0, 0 |
| Restore one after all three read zero | `011`, `011`, `011` | 1, 1, 1 |
| Change to zero after all three read one | `10`, `10`, `10` | 1, 1, 1 |

Each digit represents one delivery. Queued pointers shared the current values, so restoring one before drain hid the transient zero. Once a zero set a skip flag, later ones left that flag set through the tested drain. In all six schedules the count completed before prepare. A naturally occurring partial update and the effect with media present remain open.

### V51 validation and screenshots

| Test | Starts per run | Verified menus | Earlier observation points |
| --- | ---: | ---: | ---: |
| Shared clock and task priorities | 80 | 80 | 0 |
| First transfer and startup wait | 64 | 0 | 64 |
| Worker diagnostic and manager delivery | 64 | 64 | 0 |
| Drive changes during registration and drain | 96 | 96 | 0 |
| **Total** | **304** | **240** | **64** |

Each schedule covers both heaps, ARM and Thumb entry, both earlier completion orders and startup notice kinds 0 and 14. The 64 transfer tests deliberately stop before FileMgr construction. In 32 of them, the first transaction was outstanding at deletion.

| Abort queued, ready on sample 20,001 | Sender disabled, poll limit reached |
| --- | --- |
| ![Simulator after the abort request entered the transmit queue](replay/v51-nested-queued-ready.png) | ![Simulator with the disabled sender and the worker suspended](replay/v51-nested-disabled-limit.png) |

The [eight captures](replay/v51-display-observations.md) have identical pixels. We compared the two runs by log and PNG bytes and checked both V50 parent trees, 4,452 earlier V34–V50 starts, 206 prior screenshots and 52 inherited test groups. Eight V33 files matched three earlier builds. Validation rejected all eight single-file corruptions, 16 altered test observations and missing, extra, renamed or substituted screenshots.

### Reproduce V51

Run from `platform/5DS.114` in the Magic Lantern fork with Python 3, Unicorn 2.1.4, the verified V33 package and private EOS 5DS 1.1.4 ROM1. Windows validation used the individual commands. Choose a fresh capture directory per run.

```sh
make prism-v51-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_clocked.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_device_wait.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_report.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_changes.py build/prism-v33 "$ROM"
```

### V51 camera checklist

- [x] Revalidate both V50 parents, previous startup and display checks and V33 identity.
- [x] Compare the worker delay, transfer wait and startup deadline on one timer list. Check which task resumes first.
- [x] Trace the registered diagnostic to worker suspension and the abort request to the local serial queue.
- [x] Change the three drive values before subscription and during drain. Check each delivery and the count completion.
- [ ] **Next offline work.** Trace the transfer worker and completion source, including the remaining transactions and start times of both waits. Check whether ordinary device traffic can span cleanup. Follow the abort notice beyond enqueue and seek independent recovery evidence.
- [ ] Check drive changes with media present and trace what clears the skip flags. Establish real 5DS peer order and retries for `0x4006`, `0x4007` and kind 13, the live key 2 format and any independent stage-one `0x80` completion.
- [ ] Resolve natural overlap, peer timing, independent `0xC00` delivery after a duplicate, watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V51 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V50 worker deadline and FileMgr delivery

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v50-camera-checklist) · [8 simulator screenshots](replay/v50-display-observations.md)

**When the device worker returned after semaphore deletion, the replay reached a diagnostic.** We stopped at its entry veneer. That leaves the real disposition, including any recovery, unknown. A return after timeout but before deletion preserved the timeout result and still reached the simulated menu.

**The busiest tested FileMgr queue used 59 of 2,000 slots.** Two extra kind-13 messages added 22 entries behind the count. A deliberate dispatch hold through prepare was still required to leave the earlier `0x80` pending in these worker tests. The last property owner registered in stage three, after the earlier wait had already cleared.

### Worker return and cleanup

The tests use the priority-17 device worker and the outer 1,000 ms startup wait. We scheduled the worker at three points and supplied two device outcomes at each. A ready bit on sample 20,001 set the initialization flag. Remaining clear for 40,000 samples left it clear. Both paths requested a delay at sample 20,000. The conversion produced zero seconds and 100,000,000 nanoseconds. The clock and the service return were simulated.

| Worker gives the semaphore | Wait result | Observed endpoint |
| --- | --- | --- |
| While the task waits | 0 | The waiter became runnable. Startup deleted the semaphore and reached the menu. |
| After timeout, before deletion | 9 | The give succeeded and left one token. Startup logged the timeout, deleted the semaphore and reached the menu. |
| Immediately after deletion | 9 | The same handle still occupied the startup field. The slot was free. The lower give returned −1 and the wrapper entered the diagnostic path. |

The final case stopped with mask `0x106080`, one captured manager send and no FileMgr completion. This is earlier than the isolated `0x80` wait. The fixture supplies task switches, device register values, other service results and expiry. The small window before deletion is a controlled schedule. No elapsed device time, natural overlap, reset or camera behavior was measured.

### Registration and repeated publications

We followed five more group-three owners. Three start at 1 and leave the per-drive skip flags clear. The other two start at zero. One consumes an initialized flag on the first delivery and the other updates a FileMgr flag from bit 2. The code now accounts for all 37 subscription keys in the following schedule.

- At registration, 36 keys have values. One synchronous copy leaves 35 queued defaults. Initialization and prepare bring the queue to 37. The test starts with no prefill.
- The remaining key, `0x80030015`, has a subscription but no value or owner at this point.
- For `0x80030028`, we separately supplied zero to three updates after registration. Each update posted a message, even for repeated 4s. With 4 followed by 0 before drain, every queued delivery including the initial one read 0 from the same address. With 4, 0, 4 they all read 4. A queue entry preserves the pointer. It does not preserve a separate copy of each intermediate value.

### Kind 13 and queue depth

The 5DS group-2 kind-13 decoder maps **11 of its 26 fields** to the file owners tested here. These include three presence bytes, three two-byte status fields, two other group-one values and three group-three drive values. We executed lookup, update, publication and worker delivery for those fields. The other 15 lookups and unrelated subscribers were bounded. The test supplied one body before registration, then repeated the same values after subscription and before the file worker drained.

| Additional bodies | Dispatch | Depth before count | Peak depth | Stage-one count |
| ---: | --- | ---: | ---: | --- |
| 0 | Ordinary | 28 | 37 | Completed |
| 1 | Ordinary | 28 | 48 | Completed |
| 2 | Ordinary | 28 | 59 | Completed |
| 2 | Held until after initialization | 29 | 59 | Completed |
| 2 | Held through prepare | 30 | 59 | Pending |

Before subscription the decoder issued no FileMgr posts. After subscription each body produced eleven, even with the same values. In the last control, reselecting drive index 2 returned early inside the selection helper. The queue still received the repeated requests. The 59 entries describe the tested schedule. They provide no upper bound on live traffic.

The 32 descriptors for kind 0 and the 60 for kind 14 contained none of these eleven group and code pairs. This narrows what either notice can supply directly. The adjacent IPC registrations for `0x2048` and `0x2049` lead to separate manager messages 20 and 21. The inspected setup calls install handlers and set table values. We found no evidence there of a request for `0x4006` or `0x4007`. The V48 receiver and V49 sender checks still use synthetic input. The external processor, live key 2 contents, arrival order and retry behavior remain unknown.

### The last property owner

Stage three constructs the service for `0x80030015` and posts a 32-byte registration. The manager fills the existing record with a four-byte 1, posts a FileMgr update and returns the owner token via the registered callback. We ran this delivery immediately after construction and separately after FileMgr message 3 completed. In both schedules the update left the file state, completion history and startup mask unchanged. The masks were `0x4080` before the two later completions and zero afterward. Only message 3 supplied the later FileMgr `0x80`. This service cannot release the earlier stage-one wait along the observed startup path.

### V50 validation and screenshots

| Test | Starts | Verified menus | Pending `0x80` | Diagnostic stops |
| --- | ---: | ---: | ---: | ---: |
| Worker deadline | 96 | 64 | 0 | 32 |
| Owners and direct publications | 96 | 80 | 16 | 0 |
| Kind-13 delivery | 80 | 64 | 16 | 0 |
| Stage-three owner | 128 | 128 | 0 | 0 |
| **Total per run** | **400** | **336** | **32** | **32** |

Each schedule covers both heaps, ARM and Thumb entry, two earlier completion orders and startup notice kinds 0 and 14. These are four separate tests. The two pending groups deliberately hold dispatch through prepare.

| Worker wakes the waiter, device ready | Worker returns before deletion, poll limit reached |
| --- | --- |
| ![Shoot menu after wake](replay/v50-nested-wake-ready.png) | ![Shoot menu after timeout and before deletion](replay/v50-nested-before-limit.png) |

The [eight simulator captures](replay/v50-display-observations.md) have identical pixels, even when the initialization flag stayed clear. We compared the logs and PNG bytes across two runs. Review checked both V49 parent trees, 4,052 earlier V34–V49 starts, 198 prior captures and 52 inherited test groups. Eight V33 files matched three earlier builds. All eight single-file corruptions, 12 changed test observations and missing, extra, renamed or substituted screenshots were rejected.

### Reproduce V50

Use Python 3, Unicorn 2.1.4, the verified V33 package and private EOS 5DS 1.1.4 ROM1. Run from `platform/5DS.114` in the Magic Lantern fork. Windows validation used the individual commands with a fresh capture directory per run.

```sh
make prism-v50-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_deadline.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_owners.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_fields.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_deferred.py build/prism-v33 "$ROM"
```

### V50 camera checklist

- [x] Revalidate V49, earlier startup tests, V33 identity and display evidence.
- [x] Compare worker return before expiry, after timeout and after deletion. Stop at the diagnostic boundary.
- [x] Account for the remaining six FileMgr owners. Test repeated values, queued pointers and the stage-three callback.
- [x] Check kind-13 delivery before and after subscription. Compare the kind-0 and kind-14 tables and review adjacent IPC handlers.
- [ ] **Next offline work.** Check normal priority and timer scheduling at the deadline. Identify what the diagnostic handler reports and whether any independent recovery is documented. Test kind-13 changes during registration and drain, including drive flags and partial updates.
- [ ] Establish 5DS peer behavior for `0x4006`, `0x4007`, key 2 and kind 13. Check actual arrival order, retries, a natural delay through prepare and independent stage-one `0x80` completion.
- [ ] Resolve natural overlap, peer timing, independent `0xC00` delivery after a duplicate, watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V50 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V49 startup requests and completion

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v49-camera-checklist) · [8 simulator screenshots](replay/v49-display-observations.md)

**The earlier `0x80` wait remained pending in both recovery tests.** A second FileMgr callback uses the same bit, but startup has to pass the earlier wait before it can request that callback. The timer and media reply examined here advance a separate shutdown sequence.

**A successful semaphore wake can coexist with an uninitialized device.** When the ready bit first appeared on read 40,000 or stayed clear throughout, the device flag stayed clear. The task still woke startup. The simulated menu appeared in both cases.

**The larger registration burst still had ample queue space.** With eight additional defaults, the ordinary replay used 25 slots before the count and peaked at 32 of 2,000. Only a deliberately held dispatch put prepare ahead of the count in the worker test. A natural delay remains unconfirmed.

### External inputs and local sends

The primary image contains both receivers and several senders. The external processors were absent. The tests use supplied records and clock edges and never open a physical transport.

| Path | Reproduced on the primary processor | What remains unknown |
| --- | --- | --- |
| Group 2 serial request | Stage zero queued kind 0. A supplied request interrupt and three word interrupts shifted out six bytes. The transmit cursor advanced once. There was no manager notification from transmission alone. | Whether a 5DS peer answers with kind 13 and in which order. |
| Group 2 presence | The same synthetic 44-byte kind-13 frame reached the drive owners after transmission, while the request was queued, and with the sender gate disabled. Both modeled drives replied. | The receiver accepts all three schedules. Actual peer behavior could restrict them. |
| Property IPC | The V48 receiver processed two synthetic group-zero records. A separate transport callback produced event 35. Before listener installation the event populated a buffer with no send. Repeating it after installation reached `0x4807` with 1,472 bytes. | No reply with identifier `0x4006` or `0x4007` was observed. |

The serial request matches the initialization request in the 70D reference in `qemu-eos/hw/eos/mpu_spells/70D.h` at `4b667a1d3c08ab7a55835d15ddbd884fa754946d`, lines 5–8. That script includes kind 14 before kind 13. It suggests an order to check on the 5DS. The reference model and the supplied V49 presence schedules are separate evidence.

The IPC replay executes the transport registration fragment, event handler, stage-one listener construction and list dispatch. It supplies a memory-backed read, two alternative service states and an outbound service return. The startup mask stayed at `0x102080` across the later event. The earlier `0x4006` path contributes `0x10` before stage zero, so the stage-one listener cannot initiate that prerequisite in this startup order. The inbound words, startup signal order and transport events were scheduled separately. No live key 2 format or peer retry was inferred.

### Device poll and semaphore

The priority-17 task now executes device initialization inside the V48 semaphore-wake test. Each trial starts with the sequencer blocked. The task samples bit 16 of a simulated input, counts the sample and evaluates the two count boundaries before testing its value.

| First ready sample | Delay service with argument 100 | Initialization flag | Outer waiter |
| --- | --- | --- | --- |
| 1 or 19,999 | Skipped | Set | Woke |
| 20,000 | Called even on this ready sample | Set | Woke |
| 20,001 or 39,999 | Called | Set | Woke |
| 40,000 or never | Called | Clear | Woke |

On the successful path the test checked a second input, 19 calls to the device service and the inner semaphore take with argument 100. In the 20,001 case that take returned a supplied status 9 and the flag was still set. Re-entry after success skipped the poll. The last two cases exited before the device service calls. The outer give followed the return in every case. Poll counts cannot establish elapsed time or whether the real device finishes before the one-second startup deadline.

### FileMgr queue pressure

The replay installs eight four-byte owners from the serial tables before the 37-key subscription. The rows cover three presence values, three status values and two other defaults. The prior 23 delivered defaults include one synchronous string copy. With the eight additions the subscriber queued 30 defaults. Initialization and prepare brought the total to 32. All 40 worker messages, including eight manager messages, were consumed and released.

| Schedule | Slots occupied before count | Outcome |
| --- | ---: | --- |
| Ordinary or CPU interrupt mask only | 25 | Count completed first |
| Dispatch released before initialization | 25 | Count completed first |
| Dispatch released between initialization and prepare | 26 | Count completed first |
| Dispatch released after prepare | 27 | Earlier `0x80` remained pending |

No slots were prefilled. Even one delivery for each of the 37 keys, less the synchronous copy, plus the two startup sends would use at most 38 slots in this single registration pass. This bound excludes previous occupancy, repeated publications, other producers and retries. The positions above depend on the selected owners and reconstructed task schedule. The V48 full-queue control remains a separate test.

### Which wait receives 0x80

1. Startup waits for the count and other stage-one completions before it can post stage two. Both stage-two clients must finish before stage three.
2. With registration before prepare, the stage-three handler queued FileMgr message 3 with the same callback and bit as the earlier count. A helper cleared `0x4000`, leaving `0x80` of the new `0x4080` wait. The file worker checked drive readiness, entered state 3 and posted stage four through its callback.
3. With the count delivered late, startup had posted only stages zero and one. The replay entered the separate abort handler and supplied the timer and media callbacks in both orders. The first posted to the abort queue. The second found its bit already clear. The startup queue stayed empty and its earlier `0x80` stayed set.

The abort entry, timer delivery and media return are controls. No autonomous recovery was observed. An additional shutdown request callback uses a third sequencer in the inspected code.

### V49 validation and screenshots

| Test | Starts | Verified menus | Expected pending `0x80` |
| --- | ---: | ---: | ---: |
| Incoming records and transport producer | 96 | 48 | 48 |
| Serial request and presence | 48 | 48 | 0 |
| Device initialization | 112 | 112 | 0 |
| Worker queue pressure | 80 | 64 | 16 |
| Later and independent completions | 96 | 64 | 32 |
| **Total** | **432** | **336** | **96** |

Each scenario covers both heap configurations, ARM and Thumb entry, two earlier completion orders and two startup notice kinds. The five tests isolate different paths. The expected waits use deliberately late registration or a dispatch hold. Polling success and menu rendering are checked independently.

| Early defaults, no drive present | Defaults between sends, first drive replied |
| --- | --- |
| ![Shoot after early defaults](replay/v49-nested-early.png) | ![Shoot after the modeled drive reply](replay/v49-nested-drive-middle.png) |

All [eight screenshots](replay/v49-display-observations.md) have identical pixels. The callback and mask checks distinguish the paths. Both runs matched by log and PNG bytes. Review verified both V48 parent trees, 3,620 V34–V48 starts, 190 prior captures and 52 inherited test groups. Eight V33 files matched three earlier builds. All eight single-file corruptions, 15 altered test observations and missing, extra, renamed or substituted screenshots were rejected.

### Reproduce V49

Use Python 3, Unicorn 2.1.4, the verified V33 package and private 5DS 1.1.4 ROM1. Run from `platform/5DS.114` in the Magic Lantern fork. Use a fresh capture directory. Windows validation used the individual commands.

```sh
make prism-v49-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_producer.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_notice.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_poll.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_volume.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_later.py build/prism-v33 "$ROM" "$CAPTURES"
```

### V49 camera checklist

- [x] Revalidate V48, earlier startup and display checks, V33 identity and rejection tests.
- [x] Trace the stage-zero serial request and test supplied presence before and after transmission. Trace event 35 through the `0x4807` listener.
- [x] Exercise both poll boundaries and separate device initialization from the outer semaphore wake.
- [x] Measure the larger registration burst with no prefill. Check later FileMgr and shutdown callbacks against the earlier wait.
- [ ] **Next offline work.** Seek 5DS-specific peer evidence for `0x4006`, `0x4007` and kind 13. Check key 2 format, retries and order. Follow the worker after the one-second deadline, repeated publications and the remaining FileMgr owners. Look for an independent stage-one completion or a natural delay through prepare.
- [ ] Resolve natural overlap, peer timing, independent `0xC00` delivery after a duplicate, watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V49 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V48 incoming properties and dual drives

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v48-camera-checklist) · [8 simulator screenshots](replay/v48-display-observations.md)

**FileMgr waited for both enabled, present drives.** The first reply alone left `0x2000` pending. A successful second reply and an error reply both released it, with different status values. A completed startup does not establish that either drive mounted on a camera.

**Two separate input paths reached FileMgr.** The IPC word receiver delivered synthetic property records. The serial receiver delivered a presence notice before FileMgr subscribed. Both tests start on the receiving processor. The external senders, live values and relative arrival times remain unknown.

**A full queue can block a registration callback.** The count arrived with 17 of 2,000 FileMgr slots used in the ordinary replay. Filling the remaining slots forced a retry that slept until one dequeue. The earlier one-second wait finished before FileMgr construction in every tested schedule. No ordinary delay tested here left the count pending.

### Incoming property records

The V40 receive configuration and V47 registry supply the context for a small-message test. The replay runs the vector installer and the word receiver. It clears the destination before each delivery and supplies the identifier, byte count and data as individual interrupts. No callback ran on a partial record. The last word reached the registered Thumb callback with interrupts masked, and the receiver cleared its assembly state on return.

| Identifier | Observed action | Where the replay stops following it |
| --- | --- | --- |
| `0x4006` | Appended a group-zero provider and called the startup signal with `0x10`. | The test checks the signal arguments. The existing stage-zero fixture controls completion order. |
| `0x4007` | Appended a provider and posted a four-byte job as property-manager message 26. | After interrupt return the test dispatches that job, checks both downstream calls and observes the job release. The two services and release are modeled. |

With two 72-byte records the receiver handled 76 interrupts. Reversing their order reversed the winning provider for key 2. With a 28-byte empty first record and a 72-byte second record it handled 54 interrupts and selected the second provider. Each data record supplies a synthetic 36-byte value. The FileMgr check reads its word at byte offset 32. The live format and meaning of that word remain open.

A bounded check of direct Thumb immediate loads found the two registrations in startup. A separate callback registered during stage one sends `0x4807` with a length of `0x5C0`. The code examined does not connect it to either inbound identifier. An immediate-value search cannot exclude indirect sends, larger transfers or code on another processor.

### Serial presence and drive completion

The serial replay runs the registered request handler and 22 word interrupts for a synthetic 44-byte frame. Group 2, kind 13 produced a 40-byte body in a manager message of kind 10. The three presence bytes at offsets 3–5 reached the registered owners for `0x8000001D` through `0x8000001F`. The unrelated fields are isolated. This notice left the one-shot startup flag clear. Registration later delivered all three stored values, including zeroes.

With two drives present, both command-8 requests used the same packet. At the second semaphore take, the test schedules the worker to copy the first command and slot into registers and release the lock. The second send then reuses the buffer. The first handler resumes with the original slot, followed by the second handler. The test checks the handoff and both event histories. The schedule, lower device calls, queue services and lock returns are supplied.

| Presence and simulated service result | FileMgr observation | Final drive wait |
| --- | --- | --- |
| Second only, ready | First status 0, second status 1 | Cleared |
| Both ready | First event 15 left the wait pending. The second cleared it. Both statuses were 1. | Cleared |
| First ready, second failed | Second event 15 carried result 1. Second status was 2. | Cleared |
| All three presence values set | Enable flags stayed 1, 1, 0. Only two commands ran. | Cleared |
| Both present, second command held | Only the first drive reported completion. | `0x2000` |

### Registration waits and retry

Stage zero requests a binary semaphore with no token and a priority-17 task. The task calls the same initialization entry used by the type-3 handler, then signals the semaphore. Stage one posts the first property registration and takes this semaphore with timeout 1,000. The kernel converted that value to one second. A preexisting token and a signal during the wait both returned zero. Calling the timer handler at the supplied deadline woke the waiter with status −2, which the wrapper translated to 9. The caller logged the timeout and deleted the semaphore. All three paths continued to the 37-key FileMgr registration, initialization and prepare.

The worker test uses the V46 task and queue reconstruction with supplied defaults. It runs the string copy for `0x02070004` synchronously. The count `0x02040008` was the eighteenth queued default. In the dispatch-hold control, two earlier file messages brought the depth to 19 and the late count left `0x80` pending. The semaphore deadline itself did not reproduce this order.

For the capacity control the test adds 1,983 occupied slots just before the count send. The first post passes a pointer to two zero timeout words and returns 13. The subscriber logs the error and tries again. The second path turns a zero argument into a null timeout pointer and queues the property worker as a waiting sender. A single supplied read moved the retry into the freed slot, woke the sender and returned zero to the callback. The queue was still full. This run ends at the retry return, before the count is consumed or the stage completes. It gives no evidence of spontaneous saturation or independent recovery of `0x80`.

### V48 validation and screenshots

| Test | Starts | Verified menus | Pending `0x80` | Pending `0x2000` | Stopped at retry |
| --- | ---: | ---: | ---: | ---: | ---: |
| Incoming properties | 96 | 48 | 48 | 0 | 0 |
| Serial presence and drives | 80 | 64 | 0 | 16 | 0 |
| Registration | 80 | 48 | 16 | 0 | 16 |
| **Total** | **256** | **160** | **64** | **16** | **16** |

Each scenario covers both heap configurations, ARM and Thumb entry, two stage-zero completion orders and two earlier startup notice variants. The three tests isolate different paths. The property test explicitly schedules early and late registration. The drive test uses early registration. The registration test reconstructs task queues with supplied clock, task changes, allocation results and device services.

| Both ready | Second drive error |
| --- | --- |
| ![Menu after both drive replies](replay/v48-nested-both.png) | ![Menu after the second drive reported an error](replay/v48-nested-error.png) |

The [eight simulator screenshots](replay/v48-display-observations.md) have identical pixels. Event, status and wait checks distinguish these results. Two runs matched by log and screenshot bytes. Review checked both V47 parent trees, 3,364 V34–V47 starts, 182 earlier screenshots and 52 inherited test groups. All eight V33 files matched three previous builds and each single-file corruption was rejected. Twelve altered observations and missing, extra, renamed or substituted screenshot files failed validation.

### Reproduce V48

Use Python 3, Unicorn 2.1.4, the verified V33 package and the private 5DS 1.1.4 ROM1. Run from `platform/5DS.114` in the Magic Lantern fork. Choose a fresh capture directory. Windows validation used the individual commands.

```sh
make prism-v48-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_incoming.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_dual.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_registration.py build/prism-v33 "$ROM"
```

### V48 camera checklist

- [x] Revalidate V47 and the earlier startup, display and package checks.
- [x] Follow both IPC identifiers from the receive vector through provider selection and the message-26 job.
- [x] Trace serial kind 13 through the three owners. Check the second drive, both drives, a disabled third slot, failure and withheld completion.
- [x] Exercise the startup semaphore, timeout and registration send retry. Verify the count position and the effect of a single dequeue.
- [ ] **Next offline work.** Identify the external producers, request relationships and arrival order of the two records and the presence notice. Determine the live key 2 format. Trace the initialization poll and later worker traffic, including whether real pressure can delay the count through prepare and whether `0x80` can complete independently.
- [ ] Resolve natural overlap, peer timing and retries, independent `0xC00` delivery after a duplicate, watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V48 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V47 property selection and drive startup

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v47-camera-checklist) · [8 simulator screenshots](replay/v47-display-observations.md)

**The captured image selects one record.** The stock startup scan selected `0xFDF9E000`, mirrored at `0xFFF9E000`. It supplied 22 low-key FileMgr defaults. Key 2 comes through a separate provider list.

**The first drive uses type 3.** The device table reverses the two types supplied for the V46 comparison. The type-3 handler can report a timeout and still release the startup wait. Earlier kind-13 traffic can supply the presence flags before FileMgr subscribes.

**Natural late delivery remains unconfirmed.** The early dispatch hold ended before sequencer creation. The property worker ran with ordinary scheduling and with CPU interrupts masked. A deliberately extended task dispatch hold reproduced the late count.

### Record selection and key 2

The test maps the captured property area read-only at its startup address, supplies an empty provider list, allocation results and the transfer service, and runs the descriptor constructor and scan. The two 128 KiB regions starting at `0xFDF60000` contain 32 positions at an 8 KiB stride. The scan looked for header word `0x0000FFFF` and selected the final position. It requested a copy of `0x1264` bytes into emulator RAM. The next available position was the start of the first region. The result applies to this dump and the memory-mapped path. A later camera boot may select a different record.

The group `0x02000000` lookup served the stored count and 21 other defaults. A direct lookup of key 2 missed. The startup registration code installed two group-zero handlers in a supplied empty registry. The test then invoked the registered handlers with synthetic records in controlled orders.

| Group-zero inputs | FileMgr result |
| --- | --- |
| Both contain key 2, `0x4006` first | The first provider supplied the value. |
| First lacks key 2, `0x4007` contains it | Lookup continued to the second provider. |
| Both contain key 2, `0x4007` first | Reversing callback delivery reversed the selected provider. |
| Neither callback delivered | The manager logged a miss and skipped this default. The stored count still completed on the early schedule. |

FileMgr reads a word at **payload offset 32** and stores it at FileMgr offset `0x1FC`. The synthetic records have 36 payload bytes with a zero first word and distinct values at offset 32. This corrects a limitation of the earlier shared scratch value. The actual payload length, field meaning and order of incoming callbacks are unknown. On the early schedule the stage-two lookup also returned the selected pointer, or left the empty destination unchanged on a miss. Other stage-two reads and the outgoing callback services remain modeled.

### Drive presence and device types

The manager constructor calls the owner setup path. The test isolates three consecutive class-1 registrations from its table. They initialize four-byte values to zero. The earlier group-2 kind-13 handler uses a 26-entry table. It consumes a three-byte leading field, then takes the three presence bytes at offsets 3, 4 and 5. The corresponding class-1 identifiers are `0x20`, `0x21` and `0x22`, mapped to `0x8000001D` through `0x8000001F`. Those identifiers differ from the low bytes of the property keys.

The test supplies the earlier notice and its data. It runs resolution, updates and notification for these three fields and bounds the unrelated fields at service calls. The values were stored before subscribers existed. Registration then delivered all three to FileMgr and the first to the power subscriber. FileMgr had 25 queued property messages plus initialize and prepare. The origin and arrival of that notice on the camera remain open.

The slot lookup returned **3 for index 0 and 1 for index 1**. The first handler ran request 8 with supplied device services. The second handler was selected and registered. Its constructor result was supplied. The presence comparisons keep the second and third values zero.

| Schedule or supplied service result | Observed result | Pending after stage one |
| --- | --- | --- |
| No drive present | No request 8, both status requests zero | None |
| First poll ready | Event 15 with result 0 and argument `0x1000`, then event 8. Status 1. | None |
| Ready at the start of attempt three | Two groups of 500 delays, then the same success events | None |
| No poll ready | Three groups of 500 delays, then event 15 with result 1. Status 2. | None |
| Request left queued | No bridge event | `0x2000` |
| Registration after both file sends | Preparation saw no presence. The later value reached FileMgr after that decision. | `0x80` |

The type-3 polling routine requests a delay of 10 after each unsuccessful poll. The host supplies each return immediately. The ready cases use the handler’s 512-byte fallback with modeled lower-level success. The event argument `0x1000` differs from the sequencer bit `0x2000`. Both a successful drive result and a timeout retired that bit.

### Dispatch timing

The earlier startup block took a dispatch hold and released it after timer setup. The test replays this block separately with one runnable task and supplied configuration and timer services. All six later sends captured from the startup code had zero task nesting, zero interrupt-context flag and the CPU interrupt mask clear.

The task comparison replays the captured sends through the V46 queues. Each start checks eight property and 24 file worker entries. The allocator and critical sections use the actual interrupt mask and restore routines. These comparisons use the earlier queue fixture independently of the drive and lookup tests.

| Dispatch comparison | Count delivery | Pending |
| --- | --- | --- |
| Ordinary priority-20 worker and priority-25 sender | Before initialize | None |
| CPU interrupts masked across the FileMgr registration send | Worker ran before the sender returned | None |
| Two nested holds, outer release before initialize | Before initialize | None |
| Outer release between initialize and prepare | Before prepare | None |
| Outer release after both file sends | After prepare | `0x80` |

The inner release left one hold. The outer release let the higher-priority worker run. The test chooses where to call these holds and releases. No examined ordinary caller spanned both file sends. The interrupt handler separately sets the interrupt-context flag at outer entry and clears it at outer return in the inspected code. A full interrupt schedule, intervening tasks and blocking service calls remain unmeasured.

### Screenshots and validation

| Ready after two retries | Timeout |
| --- | --- |
| ![Shoot after the third attempt](replay/v47-nested-retry.png) | ![Shoot after the timeout](replay/v47-nested-error.png) |

The [eight captures](replay/v47-display-observations.md) show the four completed drive comparisons on both heaps. The identical menus cannot distinguish the drive results. Pending cases stop before display verification.

| Test | Starts | Verified menus | Pending `0x80` | Pending `0x2000` |
| --- | ---: | ---: | ---: | ---: |
| Property selection | 128 | 64 | 64 | 0 |
| Drive presence | 96 | 64 | 16 | 16 |
| Dispatch | 80 | 64 | 16 | 0 |
| **Total** | **304** | **192** | **96** | **16** |

Each comparison covers both heaps, ARM and Thumb entry, two stage-zero completion orders and two earlier notification variants. Two runs matched by log and screenshot bytes. Review also checked the V46 parent trees, 3,060 V34–V46 cases, 174 previous screenshots and 52 inherited test groups. The eight V33 files matched three comparison builds. The package checks rejected each single-file corruption. Twelve additional host checks rejected changed observations. Missing, renamed, extra and substituted screenshots failed validation.

### Reproduce V47

Use Python 3, Unicorn 2.1.4, the verified V33 package and the private 5DS 1.1.4 ROM1. Run from `platform/5DS.114` in the Magic Lantern fork. Choose a fresh capture directory. Windows validation used the individual commands.

```sh
make prism-v47-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_selection.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_presence.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_dispatch.py build/prism-v33 "$ROM"
```

### V47 camera checklist

- [x] Reproduce the V46 baseline and earlier startup, display and package checks.
- [x] Run the stock record selector. Verify the two group-zero registrations, key 2 lookup order, missing case and FileMgr field.
- [x] Trace the three presence fields into registration. Check the slot types, first drive polling, timeout and pending bits.
- [x] Locate the early dispatch release and compare CPU masking with nested task holds.
- [ ] **Next offline work.** Trace the producers and order of `0x4006`, `0x4007` and kind 13. Check key 2 length and field meaning, second-slot and dual-drive behavior, and blocking services between registration and preparation. Find independent evidence for late `0x80` recovery.
- [ ] Resolve natural overlap, peer timing and retries, independent `0xC00` delivery after a duplicate, watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V47 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V46 worker startup and property delivery

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v46-camera-checklist) · [6 simulator screenshots](replay/v46-display-observations.md)

**The earlier traffic drained before FileMgr registered.** DryOS started the priority-20 property worker during creation. The priority-25 file worker became runnable and first ran when the priority-25 sequencer blocked. Starting with a single buffered property message also reached the menu. The queue comparison reproduced a late count only when the test kept dispatch deferred across both file sends. There is still no evidence that the camera does this naturally.

**The correction reaches the subscriber through the manager.** With an accepted write, the manager copied zero to the property in RAM, looked it up again and called FileMgr. The subscriber queued another file message. If preparation was already ahead of it, `0x80` remained pending.

**A drive error can release the same startup wait as success.** Both modeled device outcomes passed through event 15 and cleared `0x2000`. The result and published status distinguished them. A menu screenshot alone cannot confirm a successful mount.

### First dispatch and queue traffic

V45 began with selected workers already waiting. V46 executes both task creation and activation paths, including the initial stack frames, task entry and queue receives. The test supplies a two-record free list, an 8 KiB default worker stack, allocation results and the initial sequencer context. It replays captured submissions in order. It does not measure elapsed time or run an uninterrupted camera boot.

The four earlier property messages in this fixture are kinds 14, 0, 10 and 10. The first two come from the existing startup fixture. The two kind-10 messages carry group-2 notices. The first carries kind 13 and the second carries kind 0 or 14. Both the notice count and queue depth returned to zero before the four registrations with 11, 37, 4 and 6 keys. FileMgr creation falls between the first and second registration. Each run checked all eight property and 24 file worker calls, their envelopes and both task entries.

| Scheduling comparison | Observed order | Starts | Outcome |
| --- | --- | ---: | --- |
| Sequencer at 25 | Property worker blocked on its first receive before its creator resumed | 16 | Menu |
| Initial sender temporarily at 19 | One message buffered, then drained after the sender returned to 25 | 16 | Menu |
| Dispatch deferred through the last three registrations | Release before the file sends | 16 | Menu |
| Same deferral through initialization | Release before preparation | 16 | Menu |
| Same deferral through both sends | Preparation ahead of the defaults | 16 | `0x80` pending |

The controls changed the initial priority or supplied a nonzero dispatch nesting byte for the sender. During deferral the first registration in that group woke the receiver and the next two buffered. The test observed no such deferral at the six captured send sites under the baseline assumptions. It has not established the camera’s initial runnable set, contents of other queues, lock duration or intervening interrupts.

### Stored values and correction delivery

The local 1.1.4 image contains 16 candidate records at an 8 KiB stride. Each comparison used all 16, pairing one record with each combination of heap, entry mode and two earlier message orders. The test copied the selected record into private emulator RAM and supplied its provider descriptor. It did not establish which record a camera selects. No property payloads or ROM extracts are included.

The stock lookup and registration paths served **22 of the 23 automatic FileMgr defaults** from each candidate. Twenty were four bytes. The synchronous key `0x02070004` had 16 bytes and `0x0205001d` had 48. The supplied provider did not serve key 2. The test verified that miss and kept the earlier four-byte model for that key. The 14 other subscriptions had no automatic delivery.

| Count comparison | Manager and worker observation | Starts | Outcome |
| --- | --- | ---: | --- |
| Stored, early | Every candidate’s count was in range. State zero consumed the callback. | 16 | Menu |
| Stored, late | The mode action for `0x02040001` requested a zero count. Both the queued count and the new delivery reached state two. | 16 | `0x80` |
| 10,000 in RAM, prompt correction | The subscriber posted the correction ahead of initialization and preparation. | 16 | Menu |
| 10,000 in RAM, pair already queued | The manager accepted the correction. The file worker received it after preparation. | 16 | `0x80` |
| 10,000 in RAM, property lock declined | The manager released the packet without updating the value or calling the subscriber. | 16 | `0x80` |

The 16-byte change packet contains a request flag, key `0x02040008`, length 4 and zero. In the tested registration state this key had no external owner. The kind-6 manager action updated the backing word, marked the supplied provider dirty and called the subscriber with the same backing address. File messages carry a pointer. An older queued message can therefore read the updated value before the new message runs. State zero and the original callback are still required to retire `0x80`. The test schedules the manager turn and models locking, copying and allocation. It makes no claim about persistent writes.

### Drive event sources

FileMgr registration installed its listener through the card service bridge and requested a priority-28 task with a 100-entry queue. Both slots were constructed using supplied device types. The test follows the first slot’s type-1 handler. Queue delivery, low-level media operations and the sender of the initial presence property remain modeled.

For a present drive, the fixture supplied `0x8000001d` through the subscriber and file action in state zero. Preparation then submitted **request 8**. The card service task resolved the slot, released its lock and called the device handler. The bridge converted zero-based slot 0 into FileMgr drive 1.

| Card service comparison | Callback or wait | Early count, 16 starts each | Late count, 16 starts each |
| --- | --- | --- | --- |
| Modeled success | Bridge phase 2 sent event 15 with result 0 and flags `0x2000`. Phase 5 sent event 8. File kind 6 requested status 1. | Menu | `0x80` |
| Modeled error | Phase 5 translated request 8 into event 15 with result 1. File kind 6 requested status 2. | Menu | `0x80` |
| Earlier presence, worker held | Request 8 stayed queued. | `0x2000` | `0x2080` |
| Presence after preparation | A separately invoked request-1 wrapper produced event 1. Presence changed without another file completion. | Menu | `0x80` |

**A second listener matters.** In 16 additional comparisons the alternate mount caller registered its own listener at priority 30. Request 1 led to request 8 and then a completion event for its waiter. The caller returned without changing FileMgr presence, its queue or the startup mask. This path explains why finding a request-1 sender alone does not prove early FileMgr delivery. Its use during ordinary startup remains unknown.

### Screenshots and validation

| Modeled mount success | Modeled mount error |
| --- | --- |
| ![Shoot after status 1](replay/v46-nested-mounted.png) | ![Shoot after status 2](replay/v46-nested-error.png) |

The [six captures](replay/v46-display-observations.md) cover three drive comparisons on both heaps. Across all 304 cases, 144 verified the final menu, 144 verified outstanding waits and 16 verified the alternate return. The two runs produced matching logs and byte-identical screenshots.

### Reproduce V46

Use Python 3, Unicorn 2.1.4, the verified V33 package and the private 5DS 1.1.4 ROM1. Run from `platform/5DS.114` in the Magic Lantern fork. Choose a fresh capture directory. Windows validation used the individual commands.

```sh
make prism-v46-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_traffic.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_lookup.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_drives.py build/prism-v33 "$ROM" "$CAPTURES"
```

The V45 parent trees, 2,756 V34–V45 cases, 168 earlier screenshots and 52 inherited test groups matched the saved results. The eight V33 files matched three comparison builds. The package checker rejected each single-file corruption. Nine additional host checks rejected altered traffic, activation, release, lookup, correction, callback and drive observations. Missing, renamed, extra and substituted screenshots failed validation.

### V46 camera checklist

- [x] Reproduce V45 and the earlier startup, display and package checks.
- [x] Follow both task launches, first receives, earlier messages and registration backlog under explicit scheduling controls.
- [x] Execute lookup for the 22 matching defaults across all 16 candidate records. Trace the mode-triggered and out-of-range count corrections and declined write.
- [x] Trace FileMgr and alternate drive listeners. Distinguish success, error, held work and late presence.
- [ ] **Next offline work.** Identify the active property provider and the source of key 2. Trace the initial presence publisher and actual slot types. Check whether a real caller holds dispatch across preparation, and whether another path can retire a late `0x80`.
- [ ] Resolve natural overlap, peer timing and retries, independent `0xc00` delivery after a duplicate, watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V46 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V45 task queues and FileMgr readiness

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v45-camera-checklist) · [12 simulator screenshots](replay/v45-display-observations.md)

**The late property did not arise in either waiting-worker replay.** In 32 starts the property manager woke on each registration and finished it before the sequencer’s send returned. The first FileMgr default that could clear `0x80` reached the file queue before preparation in all 32. Holding property work until both file sends were already queued reproduced V44’s wait. Whether stock camera timing can cause that delay remains unknown.

**Drive readiness released a different wait.** When a present drive delayed preparation, FileMgr had already installed `0x2000` in its one completion slot. A later drive event completed that bit. A valid property that arrived in state one or two did not restore the old `0x80` argument.

### Queues and priorities

The sequencer caller supplied priority 25, stack size `0x2800` and six stages. The replay captured four property registrations with 11, 37, 4 and 6 keys, followed by file initialization and preparation. It replayed those six sends in that order through the task wrappers, DryOS queues and registered workers. The 37-key registration produced 22 additional file messages.

| Task | Requested priority | Queue capacity | Observed work |
| --- | ---: | ---: | --- |
| Property manager | 20 | 512 | Each waiting receive took a direct handoff. The worker completed a registration and blocked again before the sender resumed. |
| Startup sequencer | 25 | 10 | After the four registrations it sent file kinds 0 and 2. In the two-waiter case it then blocked for the next stage. |
| FileMgr | 25 | 2,000 | When already waiting it received one default directly and buffered 23 messages. It ran when the sequencer blocked. With no waiting file receiver all 24 buffered. |

With both workers waiting, the sequencer resumed ahead of the equally ranked file task after each property registration. The first direct file handoff was for `0x02010000`. The property of interest was 18th among the 22 queued defaults. All 24 file messages reached the handler in order. The harness scheduled the separate `0x100000` callback. Its stage-two word reached the sequencer’s waiting receive, and the sequencer resumed when FileMgr blocked again.

| Property receiver at the first send | File delivery order | Starts | Outcome |
| --- | --- | ---: | --- |
| Waiting, FileMgr also waiting | Defaults, initialize, prepare | 16 | Menu |
| Waiting, FileMgr initially unscheduled | Defaults, initialize, prepare | 16 | Menu |
| Four registrations buffered, worker run before file sends | Defaults, initialize, prepare | 16 | Menu |
| Four buffered, worker run between file sends | Initialize, defaults, prepare | 16 | Menu |
| Four buffered, worker run after file sends | Initialize, prepare, defaults | 16 | `0x80` pending |

The last three rows deliberately schedule worker entry. In all rows the harness supplies task creation results, initial ready lists, storage, envelope allocation and service returns. It reconstructs the sends after the sequencer has allocated its packets. The original caller does not run continuously through worker creation, allocation and delivery. The two waiting cases exercise real preemption within the replayed posts. These tests do not establish the initial runnable set, contention, interrupt timing, a full queue or a delay on a camera.

### File defaults and the original completion

The registration delivered all 23 defaults for keys below `0x80000000` in table order. Fourteen other keys received no automatic default. The subscriber passed `0x02070004` directly to a modeled service. It submitted the other 22 as kind 1. The test supplies zero words, varying the count only at the selected handler.

For `0x02040008`, the stock handler accepts the unsigned count through 9,999. In state zero with a callback installed, it calls the saved function with `0x80`. The sequencer clears the bit and FileMgr zeros both callback fields. A repeated valid value produced no second call. At 10,000 the handler requested a write of zero and skipped the callback. The harness separately delivered a corrected value. Only the delivery before preparation cleared `0x80`. The write request alone does not establish that a corrected notification will arrive.

### Drive events and outstanding bits

Preparation enters state one and saves the function and `0x2000` before checking the drives. The readiness test examines three records. An enabled, present drive holds the wait when both completion flags are zero. In the fixture two slots were enabled and neither was initially present. The ordinary path requested zero status for both and entered state two.

For the first drive the harness invoked the callback with event 1 to supply initial presence before draining FileMgr. This is an input assumption, since preparation registers the callback later. With that drive pending, preparation requested drive work. Supplied event 15 then posted kind 6. The action set the drive flag, published status 1 through a modeled write, rechecked readiness and completed `0x2000`. The drive service, media operations and source of the events remain modeled.

| FileMgr comparison | Starts | After the scheduled final stage-one callback |
| --- | ---: | --- |
| Defaults before initialization or between the file sends | 32 | Menu |
| Defaults after preparation | 16 | `0x80` |
| Count 9,999 or repeated zero | 32 | Menu |
| Count 10,000 with correction before preparation | 16 | Menu |
| Count 10,000 with correction after preparation | 16 | `0x80` |
| Present drive, early defaults, no later event | 16 | `0x2000` |
| Present drive, early defaults, event 15 | 16 | Menu |
| Present drive, late defaults, no later event | 16 | `0x2080` |
| Present drive, late defaults, event 15 | 16 | `0x80` |

### Screenshots and validation

| Corrected before preparation, nested pool | Drive event after preparation, default pool |
| --- | --- |
| ![Shoot after a corrected count](replay/v45-nested-corrected.png) | ![Shoot after drive readiness](replay/v45-fallback-released.png) |

The [gallery](replay/v45-display-observations.md) covers the six successful FileMgr scenarios on both heaps. The 160 completed replays checked the final menu pixels. The remaining 96 stopped at verified waits. Queue order, completion arguments and pending bits come from execution checks.

### Reproduce V45

Use Python 3, Unicorn 2.1.4, the verified V33 package and the private 5DS 1.1.4 ROM1. Run from `platform/5DS.114` in the Magic Lantern fork. Choose a fresh capture directory. Windows validation used the two Python commands.

```sh
make prism-v45-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_tasks.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_defaults.py build/prism-v33 "$ROM" "$CAPTURES"
```

The 80 queue starts and 176 FileMgr starts varied heap, entry mode, stage-zero bit order and serial order. Both runs of the 256 cases produced matching logs and 12 identical captures. Additional host checks rejected altered send order, priority, direct handoff history, default coverage, callback history and drive decisions. The gallery check rejected missing, extra, renamed and substituted images.

The V44 parent trees, 2,500 V34–V44 cases, 156 earlier screenshots and 52 inherited test groups matched. Eight V33 files matched three comparison builds. Each single-file corruption failed the package checks.

### V45 camera checklist

- [x] Reproduce V44 and the earlier startup, display and V33 package checks.
- [x] Verify the three priority requests and queue capacities. Run the waiting receivers and compare three controlled registration schedules.
- [x] Follow all 23 FileMgr defaults, the count limit, repeat and correction. Check which delivery clears `0x80`.
- [x] Separate readiness from property delivery. Follow a pending drive through event 15, kind 6 and `0x2000` in replay.
- [ ] **Next offline work.** Establish when the workers first block relative to the original sends. Check real value lookup, earlier work, queue pressure and correction delivery. Identify the sources of drive presence and completion, and check whether another caller can retire a late `0x80`.
- [ ] Resolve natural overlap, peer timing and retries, independent `0xc00` delivery after a duplicate, watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V45 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V44 file and property workers

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v44-camera-checklist) · [8 simulator screenshots](replay/v44-display-observations.md)

**FileMgr had one completion slot for two successive arguments.** The property worker could supply a message that used `0x80` before the prepare message installed `0x2000`. In the reverse order, preparation completed and the late property left `0x80` pending. The harness selected the order. Whether the late order occurs on the camera remains unknown.

**The two parts of `0xc00` came from stage two.** ShootCapture supplied `0x400` through a queued worker. ShootBlack supplied `0x800` inside its constructor. Either could finish first. In the forced duplicate, the sequencer selected the stage-two mask while calling stage one again. Neither constructor ran in that sequence.

### File messages and callback delivery

V43 checked the submissions and supplied three completion arguments. V44 executes the FileMgr state machine and the property manager’s registration code. One of FileMgr’s 37 subscriptions is `0x02040008`, labeled `PROP_NUMBER_OF_CONTINUOUS_MODE` in the firmware. The test follows that default through its subscriber into a kind-1 file task message. The other kinds are 0 for initialization and 2 for preparation.

To vary submission order, the harness either pauses the sequencer before the first file message, pauses between the two messages, or processes the property registrations after the pair. A modeled FIFO passes the captured arguments to the stock file task entry in submission order. The test supplies the property value, models the other default handlers and device services, and uses the branch where the drive readiness check succeeds.

| FileMgr order | File completion calls | After the scheduled `0x480a` callback | Single starts |
| --- | --- | --- | ---: |
| Property, initialize, prepare | `0x80`, then `0x2000` | Stage two queued once | 16 |
| Initialize, property, prepare | `0x80`, then `0x2000` | Stage two queued once | 16 |
| Initialize, prepare, property | `0x2000` only | `0x80` pending, queue empty | 16 |

When the property arrived before preparation, its handler called the constructor’s completion while the file machine was in state zero. It then cleared the pointer and argument. Initialization left the state at zero. Preparation stored its own pointer and argument, moved the machine to state two and invoked the new completion. The late property reached the handler in state two and skipped the earlier call.

The final stage-one bit, `0x100000`, came from the callback associated with the startup request `0x480a`. The harness invoked that callback after file processing. Stage one had already set its shared flag, so the callback tried the completion. This establishes what the callback does when scheduled. It gives no peer response time.

### Repeated registrations and acknowledgements

The 48 forced duplicates used the same three property schedules. Both stage-one passes returned before file consumption. The second initialization and preparation messages reached file state two, where their table entries had no action. The task logged each unhandled input. Neither message reinstalled the original `0x80` callback. All file completions and the scheduled request callback left `0xc00` pending.

The property worker consumed the 11- and four-entry packets a second time. The new registrations published fresh tokens while the old nodes remained linked. The 37-entry file registration and six-entry shutdown registration each occurred once. The tests checked the forward and backward links and owner of every node.

| Property manager observation | Single dispatch | Forced duplicate |
| --- | ---: | ---: |
| Distinct property records | 52 | 52 |
| Linked subscriber entries | 58 | 73 |
| Calls for the sampled property | 1 | 2 |
| Kind-5 acknowledgements for that property | 1 | 2 |

Each run supplied one four-byte value to the notification routine for either `0x80040041` from the 11-entry registration or `0x80010005` from the four-entry registration. **Both callbacks ran in the duplicate cases, older node first.** Both read the current global token, so both acknowledgement messages named the newer subscriber. The manager counted down from two to one to zero and cleared the pending property after the second acknowledgement. The shutdown token and sequencer mask stayed unchanged. The tests cover those two properties and do not establish behavior for every subscriber.

### Who clears the stage-two mask

In 192 separate starts the first property arrived before preparation. The sequencer consumed word two and entered `startupPrepareCapture`. Both constructors received the same completion function with different arguments. ShootCapture queued the function and `0x400` for its initialization worker. ShootBlack called the function with `0x800` before submitting its own initialization message.

| Controlled stage-two case | Pending mask sequence | Result | Starts |
| --- | --- | --- | ---: |
| Run ShootCapture before constructing ShootBlack | `0xc00 → 0x800 → 0` | Stage three queued once | 32 |
| Run ShootCapture after the stage function returned | `0xc00 → 0x400 → 0` | Stage three queued once | 32 |
| Hold the ShootCapture message | `0xc00 → 0x400` | Message submitted, worker withheld | 32 |
| Decline the ShootCapture allocation | `0xc00 → 0x400` | No ShootCapture object | 32 |
| Decline the ShootBlack allocation | `0xc00 → 0x800` | Only the worker completed | 32 |
| Decline both allocations | `0xc00` | Neither object created | 32 |

**A mask alone cannot identify the cause of a wait.** A held message and an absent ShootCapture object both left `0x400`. Declining both allocations produced the same result as the V43 duplicate, `0xc00`. The received words, constructor calls and submitted messages distinguish them. The 128 incomplete controls left the sequencer at its next receive. No permanent wait or hardware recovery can be inferred.

### V44 simulator screenshots

| ShootCapture completed first | ShootBlack completed first |
| --- | --- |
| ![Shoot after worker completion before ShootBlack](replay/v44-nested-early-before.png) | ![Shoot after worker completion following ShootBlack](replay/v44-fallback-between-after.png) |

The [gallery](replay/v44-display-observations.md) covers both successful file orders, both completion orders and both heaps. All 64 successful runs verified the menu. Eight representative runs saved screenshots. The execution assertions establish the order and pending bits. No incomplete run is represented by a menu screenshot.

### Reproduce V44

Use Python 3, Unicorn 2.1.4, the verified V33 package and the private 5DS 1.1.4 ROM1. From `platform/5DS.114` in the Magic Lantern fork, choose a fresh capture directory. Windows validation used the individual commands.

```sh
make prism-v44-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_clients.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_barrier.py build/prism-v33 "$ROM" "$CAPTURES"
```

The 96 worker starts covered 384 file messages, 160 file callback calls and 144 property acknowledgements. The 192 stage-two starts varied both successful file orders across six cases. Each test varied heap, entry mode, stage-zero bit order and serial order. All 288 cases produced matching logs on repeat. All eight PNGs matched. Missing, extra, renamed and substituted images failed validation.

The V43 parent trees, 2,212 V34–V43 cases, 148 earlier screenshots and 52 inherited test groups matched the saved results. The eight V33 files matched three comparison builds. The existing package checks rejected each single-file corruption.

### V44 camera checklist

- [x] Reproduce V43, earlier startup and display results and the V33 package checks.
- [x] Follow a property default into FileMgr, compare three message orders and verify the `0x80`, `0x2000` and scheduled `0x100000` completions.
- [x] Consume the repeated registrations. Verify links, callback order, acknowledgement tokens and retirement for two sampled properties.
- [x] Trace ShootCapture and ShootBlack through both completion orders, withheld delivery and allocation controls. Compare the forced duplicate.
- [ ] **Next offline work.** Check the real task queues and priorities, the other FileMgr defaults, drive readiness and queue pressure. Determine whether preparation can naturally precede the property and whether a later event can complete `0x80`.
- [ ] Seek independent evidence of a stage-two completion source after a duplicate, natural overlap, peer trigger, timing and retries. Check independent watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V44 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V43 resource calculation and callback ownership

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v43-camera-checklist) · [20 simulator screenshots](replay/v43-display-observations.md)

**The resource callback ran once per start, even when the calculation ran twice.** A storage check could defer completion. With the callback still installed, the next supplied notification completed startup after storage became ready. After completion, a later update could change the shot counts without another startup post.

**Repeating stage one had a different result.** In 16 forced duplicates the sequencer selected the stage-one function again while its counter selected the next pending mask. The file manager kept its callbacks, two property registrations repeated, and the original stage-one completion arguments no longer advanced the sequencer. We have no evidence of a natural duplicate on the camera.

### From the resource count to the shot counters

V41 resumed at the callback after the first count decision. V43 lets the primary execute the intervening instructions on the selected path. The fixture supplies three storage records, property handles, estimates of 8 and 4 KiB per shot, an upper limit and the V41 sender samples. The first record normally has 80 KiB available. The other two are disabled. These are controlled inputs, so the results do not predict capacity on a particular card.

With three local entries, six free slots and the low nibble of `0x36`, the first count was eight. The supplied upper limit could reduce that number. A zero limit took the fallback to one in this configuration. The subsequent code caps the candidate at 99. The tested values stayed below that cap.

For the ordinary record, dividing 80 by eight and four gave 10 and 20. The calculation reserved two in each estimate, leaving 8 and 18. The first estimate limited the burst. The second supplied the available-shot count. The numbering check replaced both with three when the fixture supplied folder 1000 and file 9996.

| Controlled input | Burst before storage | Two remaining estimates | Final burst | Available shots |
| --- | ---: | ---: | ---: | ---: |
| Zero limit | 1 | 8 and 18 | 1 | 18 |
| Limit of 20 | 8 | 8 and 18 | 8 | 18 |
| Limit of four | 4 | 8 and 18 | 4 | 18 |
| Three file numbers left | 8 | 3 and 3 | 3 | 3 |
| Zero capacity | 8 | 0 and 0 | 0 | 0 |
| 120,000 KiB | 8 | 14,998 and 29,998 | 8 | 29,998 |
| All slots disabled | 8 | Both unknown | 8 | Unknown |

Disabled slots used `0xffffffff` for unavailable counts. Zero capacity returned zero. With zero-initialized caches, the empty case sent only the two disabled-slot updates. The ordinary case sent five updates in order, one per slot followed by burst and total available. The test checks the property handle, zero flag, four-byte length and value in each 16-byte packet at the modeled property task boundary.

### When the callback runs

The remaining three cases each received a second four-word notification after timer expiry. Each case ran across all 16 combinations of heap, entry mode, stage-zero bit order and serial order. The serial client finished first.

| Case | First delivery of `0x36` | Next delivery | Result |
| --- | --- | --- | --- |
| Waiting | The storage status was zero. The worker returned before property submission with bit `0x200` pending. | Set the status to one and supply `0x36` again. | Five updates and one callback on the second visit. Expiry alone made no progress. |
| Repeat | Five updates and one callback. | Same storage and same value. | No further property submissions or callback. |
| Changed | Five updates and one callback. | Supply 48 KiB and `0x45` together. | The intermediate count fell to seven. Slot one and total availability changed to ten, burst to four. Three updates and no second callback. |

At the indirect call, the resource object still held its completion pointer and argument `0x200`. The caller cleared the pointer on return and left the argument in place. All 160 starts posted stage one exactly once. The changed case varies two inputs together. It checks the resulting updates and callback lifetime, without isolating the effect of either change.

### Repeated stage one

A separate test continues the four controlled V35 notification schedules. It resumes the duplicate at the saved call instruction and follows the same worker back to its receive point. The received word selects the function. The incremented counter selects the pending mask.

| Observation | 48 single dispatches | 16 forced duplicates |
| --- | --- | --- |
| Worker words through this check | 0, 1 | 0, 1, 1 |
| Counter and mask on stage-one entry | 2 and `0x106080` | Same first pass, then 3 and `0xc00` |
| Inline completion attempts | `0x4000` cleared | Second pass tried `0x100000` and `0x4000`. Neither matched. |
| Property registration sizes in entries | 11, 37, 4, 6 | Same first pass, then 11 and 4 in fresh packets with identical contents |
| File manager | Stores the completion with argument `0x80` and three side callbacks | Reuses the same manager and task. All three setters log occupied slots. The original pointers remain. |
| File task submissions | Kind 0 and kind 2, the latter carrying the completion and `0x2000` | The same pair again |
| Supply `0x80`, `0x2000`, `0x100000` in order | Each returned zero. The last posted stage two once. | Each returned three. The mask stayed at `0xc00` and the queue stayed empty. |

The 37-entry file registration and six-entry shutdown registration occurred only on the first pass. The 80 stage-one entries produced 288 registration submissions across 64 file managers. The test checks the calls at the task boundary and separately supplies the three completion arguments. Whether a worker accepts, coalesces or delivers repeated requests is still open. This test ends before GUI startup and does not establish a permanent wait or recovery.

### V43 simulator screenshots

| Later delivery completes a deferred callback | Later delivery changes counts after completion |
| --- | --- |
| ![Shoot after storage became ready](replay/v43-nested-waiting.png) | ![Shoot after the second count update](replay/v43-fallback-changed.png) |

The [gallery](replay/v43-display-observations.md) covers all ten calculation cases on both heaps. The final menu is identical in every capture. The execution checks establish the counter values and callback sequence.

### Reproduce V43

From `platform/5DS.114` in the Magic Lantern fork, use Python 3, Unicorn 2.1.4, the verified V33 package and the private 5DS 1.1.4 ROM1. Choose a fresh capture directory. Windows validation used the individual commands.

```sh
make prism-v43-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_calculation.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_stage_owner.py build/prism-v33 "$ROM"
```

The calculation matrix covered 832 incoming words, 208 notifications, 368 resource worker visits and 2,288 timer ticks. Both V43 tests produced identical logs on repeat. All 20 screenshots matched. Missing, renamed, additional and substituted captures failed validation.

The V42 parent trees, 1,988 V34–V42 cases, 128 earlier screenshots and 52 inherited test groups matched the saved results. The eight V33 files matched three comparison builds. The package checks rejected each single-file corruption.

### V43 camera checklist

- [x] Reproduce V42, earlier startup and display results and the V33 package checks.
- [x] Trace selected burst, storage and numbering decisions through changed property packets. Check the deferred callback, identical repeat and changed input.
- [x] Follow a forced duplicate through the second stage-one return. Compare stored callbacks, registration packets, file task submissions and the original completion arguments with single dispatches.
- [ ] **Next offline work.** Follow the file and property workers that consume these submissions. Check whether registrations accumulate, when the stored callbacks run and what happens under queue pressure. Identify what can independently supply the pending `0xc00` bits.
- [ ] Obtain independent 5DS 1.1.4 evidence for the peer trigger, timing, retries and natural overlap. Check independent watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V43 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V42 notification triggers and timing

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v42-camera-checklist) · [24 simulator screenshots](replay/v42-display-observations.md)

**The best lead is a difference between the free count at two checks.** In the isolated sender, an initial count of six differed from the cached zero and produced a message without a checkout. A checkout followed by a return between checks produced none. The active primary worker handled both operations without calling that sender.

**The ring transfer could finish before the local event in replay.** The receiver could then take a separate `0x201c` before posting event 28. It also accepted the same message when the ring allocation was declined. The replay establishes what the primary can process. We still lack an independent 5DS 1.1.4 peer image or timestamped exchange that would identify what the peer actually sends and when.

### Separating the two possible triggers

We varied three things independently. The property ring transfer either finished in one of two acknowledgement orders or stopped at allocation. The local pool either stayed at six free slots or passed through every count from six to zero and back. The first notification either arrived early or was withheld. Each combination ran with 16 configurations of heap, entry mode, stage-zero bit order and serial order. Serial startup finished first so the remaining resource bit was unambiguous.

| Ring outcome | Slots untouched | All slots checked out and returned | Result before the final supplied message |
| --- | ---: | ---: | --- |
| Allocation declined, no descriptor sent | 32 | 32 | Resource bit `0x200` pending |
| Acknowledgement before the second DMA interrupt | 32 | 32 | Same |
| Second DMA interrupt before acknowledgement | 32 | 32 | Same |

In the 96 runs with slot activity, stock request builders sent type `0x12` through the first side queue and posted event 39. The worker checked out six areas, ran the address callback and released them in reverse order. It marked the pool busy on the last checkout and cleared that flag on the first return. **None of the 1,152 changes entered either count sender.** The harness invoked the request builders and supplied allocations and the semaphore service. It did not call a count sender on the active path.

Each run had two quiet intervals of 55 ticks. In the cycle tests the pool was exhausted for the first interval and replenished for the second. In the idle tests all six slots stayed free. After those 1.1 modeled seconds, the test delivered the same four words from a separate V41 sender fixture. All 192 runs then advanced once. This control checks that the receiver remained functional in every case. The replay omits secondary execution and cannot test whether that processor would react to the ring contents.

### Arrival order and repeats

- **Before readiness.** In 64 starts the descriptor, transfer controls and both DMA interrupts finished before an early notification. In another 32 the ring allocation had failed. The four receive interrupts occurred at different points while the primary was preparing event 28. The final word queued 29 first. Its first worker visit returned early. A timer expiry without another input caused no additional visit.
- **After readiness.** The other 96 starts received no early message. The first message after the quiet intervals completed the work. In the early group a second delivery of the same value also succeeded.
- **What this measures.** The sequencer resumed between interrupts with its processor state and stack checked. The tests use a 4,096-byte simulated property ring. They supply the port readiness, transfer controls, DMA interrupts and all notification words. No data moved across a real link. Instruction order provides no physical latency estimate. A reply triggered by this ring is compatible with the tested order, as is an independently timed update.

### What counts as a retry

The 16 isolated controls called the skipped count routine directly. They compared the same slot operations with different points at which the count was checked.

| Observation points | Outcome |
| --- | --- |
| Zero free on the first check | The saved count was also zero. No attempt. |
| Six free, then a checkout and return before checking again | One `0x36`. The transient change was invisible to the next check. |
| Six, five and six observed separately | `0x36`, `0x35`, `0x36`. The repeated six followed a different saved count. |
| Allocation declined at five, then a return and checkout before rechecking at five | The attempt recorded five even though it wrote no words. The next check made no attempt. |

An identical value can recur after an intervening observation. Seeing the same value twice cannot establish a retry without evidence of the sender’s intervening state. The constant branches that skip this routine on the primary remain unchanged.

**Busy and ready are separate inputs.** In 16 more starts we supplied `0x2009` and `0x200a` through the registered dispatcher. Events 10 and 11 changed the busy state and left the saved peer count and resource callback untouched. A separate `0x201c` delivered through the receive interrupt completed the callback. Those status values were test inputs.

### V42 simulator screenshots

| Ring declined, no slot activity, late input | Transfer complete, all slots cycled, early input repeated |
| --- | --- |
| ![Shoot after an independent late input](replay/v42-nested-declined-idle-late.png) | ![Shoot after a supplied repeat](replay/v42-fallback-ack-first-cycle-early.png) |

The [gallery](replay/v42-display-observations.md) indexes all 12 schedules on both heaps. Each capture shows the final display after a supplied completion. The execution assertions establish the ordering and pending state.

### Reproduce V42

From `platform/5DS.114` in the Magic Lantern fork, use Python 3, Unicorn 2.1.4, the verified V33 package and the private 5DS 1.1.4 ROM1. Choose a fresh directory for each capture run. Windows validation used the individual commands.

```sh
make prism-v42-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_sampling.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_triggers.py build/prism-v33 "$ROM" "$CAPTURES"
```

The main comparison recorded 288 supplied notifications, 1,632 worker visits and 24,288 ticks. The 192 main starts, 16 isolated senders and 16 status controls produced identical logs on repeat. All 24 main-run captures matched. The screenshot checks rejected missing, additional, renamed and substituted images.

The 1,764 V34–V41 cases, 104 earlier screenshots and 52 inherited test groups matched their saved results. We repeated V40 and V41 after updating the shared tests. The eight V33 files matched three comparison builds, and the existing package tests rejected each single-file corruption.

### V42 camera checklist

- [x] Reproduce V41, earlier startup and display results and the V33 package checks.
- [x] Compare both ring completion orders and declined allocation with and without queued slot changes. Check the separate busy and ready inputs.
- [x] Exercise distinct interrupt boundaries before event 28. Check identical input after quiet expiry and count changes between observations.
- [ ] **Independent peer evidence needed.** Identify the actual sender and its caller on 5DS 1.1.4. Correlate ring receipt, count checks and sends with registration and event 28. Establish whether a repeated value follows a new observation, a retry or another source.
- [ ] **Next offline work.** Follow the remaining resource calculation after the first count decision and the callback through repeated stages. Check queue pressure, independent watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V42 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V41 resource notifications

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v41-camera-checklist) · [16 simulator screenshots](replay/v41-display-observations.md)

**A change in the number of free resource slots is a plausible trigger for `0x201c`.** One routine in the primary image sent when that count changed. Another packed two supplied fields on every direct call. Primary startup branches around both routines. The available 5DS 1.1.4 material contains no independent secondary image or timestamped peer trace, so the real trigger and retry policy remain open.

**The receiver can accept a notification before it requests the ring.** The decisive point in these tests was when the fourth word arrived. The handler was already installed by the time startup issued `0x4802`. An independently generated update could therefore arrive first. A reply caused by this particular request would have to arrive later. V40 also showed that completing the transfer left the resource callback waiting. None of these observations measures how long the peer takes or establishes a request–reply relationship.

### What caused a send in isolation

We called the two skipped routines in a separate emulator instance, without changing the branch conditions. We then passed their four captured port writes per message into the startup receiver. The harness chose when to call the senders and when to deliver each word. The two instances share no running clock.

| Test | Observed behavior |
| --- | --- |
| Initial inventory | A constructor loop built six free slots. The saved count started at zero. Calling the first routine sent `0x36` with six free slots and a supplied upper field of three. |
| Unchanged count | A second call with six free slots sent nothing. Changing only the upper field from three to four also produced no send. |
| Checkout and return | After a checkout, the next call sent `0x45`. Returning the slot restored six. The tests also walked the full range down to zero and back. The slot operations and the calls to the sender were separate steps. |
| Declined allocation | A send attempt with five free slots returned status 5 and wrote no words. The routine still cached five. Another call at five did nothing. A change back to six prompted a fresh send. |
| Other packing site | Two direct calls with the same fields each sent `0x43`. This site can repeat a value when invoked again. The test supplied both invocations. |

Across 16 isolated fixtures the routines made 304 attempts. The simulated port emitted 288 messages and 16 allocations were declined. Neither test established an automatic retry on the peer.

### When the receiver accepted the message

Each row covers 32 combinations of heap, entry state, stage-zero bit order, serial order and client completion order. Local event 28 sets readiness. An accepted `0x201c` queues event 29. The event column shows the first two worker visits, including any later input needed for the second visit.

| Delivery schedule | Events | Observation |
| --- | --- | --- |
| Before registration | 28, 29 | The first message finished before registration and produced no event. After 110 quiet ticks a changed value completed the work. |
| Across registration | 29, 28 | Three words preceded registration. The last arrived just after it, before the ring request. A later change completed the work. |
| After registration | 29, 28 | All four words arrived before the ring request. A later change completed the work. |
| During send | 29, 28 | The first message finished after the descriptor writes and before the sender waited. A later change completed the work. |
| Across the local post | 28, 29 | Only the last word followed event 28. One message sufficed. |
| At send return | 29, 28 | Two identical values arrived, one before the local post and one after. A timer visit finished the deferred work. |
| Sender blocked | 29, 28 | The first message finished before the local post while the sender waited. A later change completed the work. |
| After the local post | 28, 29 | The sender blocked, startup posted 28 and the send completed. One subsequent message sufficed. |

**Of 448 supplied messages, 416 reached the registered callback.** The other 32 completed too soon. The dispatcher released each buffer and registration did not replay it. After 1.1 modeled seconds of quiet following the local post, these runs still needed a new message.

In 160 starts event 29 ran before readiness and returned early. In 128 of those starts the first timer expiry brought no new event. Supplying `0x45` after `0x36` allowed progress. In the other 32, a second `0x43` arrived before expiry. The local timer revisited the pending work after 110 modeled milliseconds. That timer acted on an input already received. It supplies no evidence that the peer sent a retry.

### How the worker used the value

The receiving callback saved the low four bits. With three local entries and six free slots, the worker read peer values 3, 5 and 6. The corresponding intermediate results were 3, 7 and 8. Each start reached the calculation once and delivered stage one once. Both local send sites stayed inactive throughout the tested startup paths.

The replay covers the count calculation with a supplied list, configuration and service results. It resumes the existing completion path after that calculation, skipping later resource work. The intermediate results do not establish a remaining-photo count. Task state, port inputs, interrupts and storage are modeled. These schedules demonstrate possible receiver orderings without establishing their frequency on a camera.

### V41 simulator screenshots

| Across registration, then a changed value | Two identical inputs and a timer visit |
| --- | --- |
| ![Shoot after the final word crossed registration](replay/v41-nested-crossing.png) | ![Shoot after a repeated value and a timer visit](replay/v41-fallback-repeat.png) |

The [gallery](replay/v41-display-observations.md) indexes both heaps for each schedule. All 16 final displays match. The execution checks establish event order.

### Reproduce V41

From `platform/5DS.114` in the Magic Lantern fork, use the verified V33 package, private 5DS 1.1.4 ROM1, Python 3 and Unicorn 2.1.4. Use a fresh capture directory for each run. Windows validation used the individual commands.

```sh
make prism-v41-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_inventory.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_notification.py build/prism-v33 "$ROM" "$CAPTURES"
```

The 256 starts covered 1,792 incoming words, 704 worker visits and 8,096 clock ticks. Both V41 logs and all 16 captures matched on repeat. The 1,492 V34–V40 cases and 88 earlier captures matched their saved results. We repeated V40 after sharing its word receiver. All 52 inherited test groups passed. The eight V33 files matched three comparison builds. The package checks rejected each single-file corruption. The screenshot checks rejected missing, extra, renamed and substituted files.

### V41 camera checklist

- [x] Reproduce V40, earlier startup and display results, and the V33 package checks.
- [x] Check both primary send sites, free-slot changes, unchanged values, allocation failure and repeated direct calls.
- [x] Trace registration, split messages, the local readiness event, deferred work and the first calculation that consumes the received count.
- [ ] **Next, distinguish a peer inventory update from a reply to the ring request.** Seek independent 5DS 1.1.4 peer evidence tying a count change or request to a send, its arrival relative to registration and event 28, and any retransmission without a new change.
- [ ] Follow the remaining resource work and callback ownership across repeated stages and queue pressure. Check independent watchdog or reset evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V41 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V40 startup request and peer timing

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v40-camera-checklist) · [16 simulator screenshots](replay/v40-display-observations.md)

**The primary processor can accept an early message. Whether the peer actually sends one that early is unknown.** DryOS switched to the interprocessor task inside the outgoing call. That task issued the request descriptor before startup posted local event 28. When we supplied a complete `0x201c` notification in that interval, the installed interrupt handler queued event 29 first. In the split test the last word arrived after event 28, so the queue order reversed.

**The transfer acknowledgement and the resource notification are separate.** The transfer can finish and release its job while resource bit `0x200` remains outstanding. The primary image and these runs establish no requirement for the peer to answer `0x4802` with `0x201c`. We have no measured peer latency or evidence of a peer retry policy.

### Following the outgoing request

1. Stage zero registers three handlers, including the one for `0x201c`. It reads the ring pointer and length and calls the request service with key `0x4802`. The replay uses a synthetic 4,096-byte ring. The native getter returns the pointer first and the length second. The previous stand-in had those outputs reversed behind a modeled send. V40 runs the getter for this call.
2. The request service allocates a 48-byte job. A post wakes the priority-14 IPC task while the priority-25 startup task is still inside the call. IPC events 1 and 3 produce a `0xfff2` command containing a 28-byte descriptor. All 16 writes reached the simulated port before the startup task returned from its call.
3. The sender waits on a semaphore with a 30-second timeout argument. With completion delayed, the sender blocked, DryOS resumed startup and startup posted event 28. Supplying interrupt `0x8a` released the sender. The tests model the clock and deadline service here. They do not run out that timeout.
4. A different interrupt, `0x35`, accepts incoming control words. The test supplied the key, length and two halves of a four-byte value. Only the last word reached the registered handler and queued event 29. The worker processes the queue after stage zero returns.

### Arrival and retry checks

Each row covers 32 combinations of entry mode, heap setup, stage-zero bit order, serial order and which client finishes first. The replay supplies the incoming traffic in every row.

| Schedule | First two resource events | Observation |
| --- | --- | --- |
| Inside send | 29, 28 | A complete message arrived before the IPC semaphore wait. Quiet timer expiry left startup waiting. A second input allowed progress. |
| At return | 29, 28 | The message arrived after the send returned. A quick second input set a pending flag. The 110 ms timer queued the final visit. |
| Sender waiting | 29, 28 | The sender was blocked. The notification reached startup before the local post. A second input after expiry allowed progress. |
| Split message | 28, 29 | Three words arrived inside the send. The final word arrived after the local post. The first notification succeeded. |
| Delayed completion | 28, 29 | Startup posted the local event while IPC waited. Send completion added no resource event. |
| Busy port | 28, 29 | Three busy reads before each ready read increased the poll count from 16 to 64. The port still received exactly 16 writes. |
| Quiet peer | 28, 29 | The worker handled 28. After 110 clock ticks it still needed an input. |
| Allocation declined | 28, 29 | The request returned 5 and logged the error. Event 28 still ran. We supplied an independent notification after 110 ticks. |

Across **256 starts**, the sequencer attempted the ring request once per start. There were 224 descriptors, 32 allocation declines, 5,120 ready checks and 3,584 writes. The next three stage-zero requests had different keys and their services remain modeled. The 352 supplied notifications produced 96 early returns. In those 96 cases the first notification left the callback pending and the replay supplied another. The worker ran 640 times. All starts delivered stage one once with the stated inputs.

### Transfer completion controls

In **32 additional runs**, the serial notices and event 28 had already finished. We supplied transfer control `0xfff3`, two DMA interrupts and acknowledgement `0xfff4`. In 16 runs the acknowledgement preceded the second DMA interrupt. In the other 16 the IPC task blocked until the acknowledgement arrived. Both orders advanced through IPC events 1, 3, 5, 6 and 8, released the job and returned the transport to idle.

Each run then spent 110 ticks, or 1.1 modeled seconds, with bit `0x200` still set. No new descriptor, resource event or startup retry appeared. Supplying `0x201c` completed the resource callback each time. The comparison covers a bounded interval and the selected tasks. The replay supplies device inputs, storage, task records, the first return frame and selected services. It omits part of the resource calculation. The DMA registers are simulated and no data moved between processors.

### V40 simulator screenshots

| Early input with a later repeat | Split message completed after the local post |
| --- | --- |
| ![Shoot after an early input and a supplied repeat](replay/v40-nested-inside.png) | ![Shoot after the split message](replay/v40-fallback-split.png) |

The [gallery](replay/v40-display-observations.md) covers all eight schedules and both heaps. The identical final menus verify rendering after progress. Queue order and timing come from the execution checks.

### Reproduce V40

From `platform/5DS.114` in the Magic Lantern fork, use the verified V33 package, private EOS 5DS 1.1.4 ROM1, Python 3 and Unicorn 2.1.4. Choose a fresh capture directory. We used the individual commands on Windows.

```sh
make prism-v40-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_request.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_transfer.py build/prism-v33 "$ROM"
```

Both V40 logs and all 16 images matched on repeat. The 1,204 V34–V39 cases and 72 earlier screenshots matched their saved results. We repeated V39 after extracting the stage runner. All 52 inherited test groups passed. The eight V33 files matched three comparison builds, each single-file corruption was rejected and the 268 V33 image checks passed.

### V40 camera checklist

- [x] Reproduce V39 and the earlier startup, package and display checks.
- [x] Trace the outgoing ring request, IPC scheduling, readiness polling, blocked send and the installed receive interrupt.
- [x] Test complete and split arrivals, a quiet peer, declined allocation and explicit repeats. Separate transfer completion from resource notification in both acknowledgement orders.
- [ ] **Next, establish what produces `0x201c`.** Check whether ring contents or later startup requests cause the peer to send it. Seek independent timing and retry evidence. The early ordering is possible on the receiving side.
- [ ] Follow the remaining resource calculation, queue pressure, repeated stages and callback ownership. Establish independent watchdog or reset-cause evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and define recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V40 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V39 resource events and worker wake-up

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v39-camera-checklist) · [16 simulator screenshots](replay/v39-display-observations.md)

**The first local resource event is 28.** It sets the readiness flag. In V38 the replay supplied event 29 and skipped this check. V39 follows the actual local post and the registered peer callback that can supply event 29. When the peer event ran first, the worker armed its timer, found the flag clear and returned with its completion callback still installed. The subsequent event 28 set readiness but did not call that callback.

**We found no automatic recovery in the tested interval.** A second peer input could allow progress. A request from the second side queue could also finish the callback when we supplied it directly. The file service registered that sender only after stage one had already been delivered. The replay therefore provides no evidence that this registration can rescue a start waiting for stage one.

### Event order and worker wake-up

Stage zero registers three peer callbacks. The replay supplies incoming messages to the dispatcher. The handler for key `0x201c` keeps the low four bits of the supplied word, releases the input buffer and queues event 29. A key absent from the test registry added no work. Separately, stage zero posts event 28 after its outgoing request. We supplied the timing of the incoming message and modeled the outgoing service. The peer’s actual sending behavior remains unknown.

The worker checks the six-entry side queue, then the three-entry side queue, then dispatches the main message. Both tested side producers posted their request to a side queue and sent a separate event 39 to the main inbox. The side post alone left the main receiver blocked. In the waiting cases DryOS wrote the envelope pointer directly into the waiting worker’s stack, switched tasks, ran the action and switched back when the worker blocked again. The main ring cursors did not advance during the handoff.

| Schedule | Main inbox events in processing order | What the trace showed |
| --- | --- | --- |
| Buffered | 28, 29 | The peer event waited behind the local event. Readiness was set when the selector ran. |
| Waiting | 28, 29 | The worker blocked after event 28. The peer event woke it. |
| First side | 28, 39, 29 | The type 14 request ran through action 0. The peer event then completed the resource notification. |
| Second side | 28, 39 | The supplied type 9 request ran through action 5 and reached the selector without event 29. |
| Both sides | 28, 39, 39, 29, 29 | Both side actions ran on the first wake message. A timer supplied the last event. |
| Reverse side arrival | 28, 39, 39, 29, 29 | The worker polled the first side before the second even when the second arrived earlier. |
| Early peer, quiet expiry | 29, 28, 29 | Expiry at 110 modeled ms queued nothing. A later peer message allowed completion. |
| Early peer, quick repeat | 29, 28, 29, 29 | The repeat set the pending flag before expiry. The timer queued the final visit. |

Each row covers 32 combinations of entry mode, heap setup, stage-zero bit order, serial message order and which client completes first. **All 256 starts delivered stage one once** with the stated inputs. The tests counted 832 visits, 128 direct handoffs, 64 early returns and 384 expiries. The sequencer received stages 0 through 4 in order. Resource and serial completion consumed `0x200` and `0x8` respectively.

### Independent recovery checks

In 32 additional runs the serial notices had already finished. The peer event preceded readiness. We let the resource worker block with only `0x200` outstanding. The timer expired and the worker stayed asleep. One observation lasted 2,500 ticks and 31 lasted 110 ticks each, totaling 5,910 interrupts before further input. The longest interval represents 25 modeled seconds.

| Further input | Observed result |
| --- | --- |
| Registered peer keys `0x2009` and `0x200a` in both orders | Events 10 and 11 woke the worker. With the supplied zero words, they updated the simulated output and left the completion pending. |
| First side request | The worker handled the request and returned to sleep. The bit and callback remained unchanged. |
| Explicit second side request | The worker reached the selector, consumed the callback and posted stage one. Only then did we observe the file service install this sender. |

Across the first two rows, **96 wake-ups left startup waiting**. The last row is a positive control for the software path. No independent trigger was demonstrated. These tests concern an outstanding resource notification. The nested assertion in V38 suspended the sequencer itself with both bits outstanding. The two conditions are distinct.

Task records, the first lower-priority return frame, storage, peer messages, device inputs and service results are supplied. The worker runs the readiness branch and selected completion tail. The replay still skips the middle of the resource calculation, models the outgoing peer service and has no physical watchdog. The simulated output writes provide no reset cause. Neither these runs nor the earlier V7b lamp record establish a hardware restart.

### V39 simulator screenshots

| Worker resumed from a blocked receive | Early peer followed by a deferred visit |
| --- | --- |
| ![Shoot after the direct handoff](replay/v39-nested-waiting.png) | ![Shoot after the timer delivered a repeat](replay/v39-nested-repeat.png) |

The [gallery](replay/v39-display-observations.md) pairs the eight schedules with both heap setups. The images verify the final menu. The event order, pending masks and context switches come from the execution checks.

### Reproduce V39

Use the private EOS 5DS 1.1.4 ROM1 and the verified V33 package in the Magic Lantern fork. From `platform/5DS.114`, use Python 3 and Unicorn 2.1.4. We used the individual commands on Windows. The optional capture directory must be new.

```sh
make prism-v39-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_resource.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_reentry.py build/prism-v33 "$ROM"
```

The 288 V39 cases reproduced both logs and all 16 images. The 916 V34 through V38 cases matched their saved logs and 56 screenshots. We repeated V38 after extending the shared queue check. All 52 inherited test groups passed. The eight V33 files matched across three comparison builds. Each single-file corruption was rejected and the 268 V33 images passed their pinned checks.

### V39 camera checklist

- [x] Review and reproduce V38 and the preceding startup, package and display tests.
- [x] Trace local and peer event producers, the readiness check, two nonempty side queues and blocked receive through a task switch.
- [x] Test both early peer schedules and independent traffic. Verify when the file service installs the second-side sender.
- [ ] **Next, trace the outgoing startup request and peer response timing.** Determine whether a peer reply can precede event 28, whether the peer retries and which other resource actions can run before stage one.
- [ ] Follow the omitted resource calculation, ordinary queue pressure, repeated stages and callback ownership. Establish independent watchdog or reset-cause evidence, abort delivery and peer cancellation.
- [ ] Resolve lost events, GUI record reuse, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and establish recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V39 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V38 resource worker and timer scheduling

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v38-camera-checklist) · [10 simulator screenshots](replay/v38-display-observations.md)

**The second startup client is the resource manager, `RscMgr`.** Its timer can queue a follow-up message. Only the worker ran the resource action in these tests. Across 160 starts the client reported completion once per start, even when its timer expired immediately before the completion call.

**Ordinary clock interrupts did not recover the suspended sequencer.** The clock advanced in 20 failure cases and the idle task kept returning to its wait. We found no independent evidence of a 5DS system watchdog firing or a hardware reset. These replays cannot establish whether one exists.

### How the worker schedules a repeat

The constructor requests priority 17 and a 200-entry inbox. The worker receives a message, frees its envelope, checks two side queues with capacities six and three, then dispatches event 29 through the resource state machine. Both side queues returned empty in every visit. The replay supplies the first message and any additional external traffic. It lets the timer generate its own messages.

The first visit arms a timer and enters the selected resource work. The timer service adds 10 ms to the 100 ms request. At the tenth tick the node remained active. At the eleventh tick it was removed and the callback ran with interrupt nesting still active. The callback reopened the gate. If earlier visits had set the pending flag, it cleared that flag and sent one event 29. The worker visit count stayed unchanged until the next receive.

| Schedule | Worker visits per start | Expiries in modeled ms | Timer messages | Observation |
| --- | ---: | --- | ---: | --- |
| Quiet | 1 | 110 | 0 | With no repeat pending, expiry only reopened the gate. |
| Burst | 4 | 110, 220 | 1 | Two quick repeats shared one pending flag. The next visit armed a fresh timer. |
| Message waiting | 6 | 110, 220, 330 | 2 | An external message waited ahead of the timer message. The worker took both in FIFO order. The second set the pending flag again. |
| Late repeat | 2 | 110, 220 | 0 | A new visit after expiry started a separate interval. |
| Expiry inside the first visit | 1 | 110 | 0 | Eleven interrupts returned to the paused worker with its registers, active stack and completion pointer intact. |

Each row covers 32 combinations of entry mode, heap setup, stage-zero bit order, serial message order and which client finishes first. The worker cleared `0x200` and consumed its callback. The serial client cleared `0x8`. Across 448 worker visits and 288 expiries, the sequencer received stages 0 through 4 once each per start. The timer generated 96 messages. None generated a second startup completion.

The fixture supplies allocations, task creation, scheduling turns, interrupt arrivals, serial inputs and selected services. It runs the worker on a separate stack, skips unrelated resource inventory and retains V37’s selected client body and completion tail. No worker was blocked waiting on an empty inbox. The initial event source, nonempty side queues, other state actions and live timing remain open. The observed 110 ms is a simulated deadline from a tick boundary.

### What the clock and panic tests establish

The replay runs the clock initialization against private memory. It models completion of each counter reset and checks both sets of writes, four sub-tick readings and the registered interrupt handler. Channel 1 receives a reload of 9,999. Channel 0 receives `0xffffffff`. Neither operation establishes a whole-camera reset. The replay supplies interrupt 27 and checks both the millisecond count and the seconds and nanoseconds after every return.

Each failure case starts at V37’s nested assertion with startup suspended. A supplied 50 ms deadline reached the separate DryOS deadline callback on tick five with an empty kernel timer list. The original task stayed suspended while another task ran. After the same task exception used in V37, every interrupt returned past the idle wait and DryOS branched back to it. The saved task frames were unchanged, the assertion guard remained set and `0x208` stayed pending.

Nineteen cases received 110 ticks in each state. One missing-manager case received 2,500 in each state, or 25 modeled seconds per state. That totals 9,180 interrupts. This bounds the software observation only. No hardware reset source, peer processor supervision or physical passage of time was simulated.

The alternate panic slot stayed empty throughout the tested path. After each observation, a separate control registered the simulator stop address and confirmed that the panic dispatcher selected it. We found no direct Thumb caller or aligned Thumb pointer to the setter in the reviewed image. Other forms of registration remain possible. The watchdog diagnostic text reviewed belongs to a radio test sequence. The historic V7b recording shows about 24.8 seconds of continuous visible lamp light, with no recorded reset cause. Neither establishes automatic recovery.

### V38 simulator screenshots

| External message ahead of the timer message | Expiry just before startup completion |
| --- | --- |
| ![Shoot after FIFO delivery](replay/v38-nested-queued.png) | ![Shoot after the worker resumed](replay/v38-nested-inflight.png) |

The [gallery](replay/v38-display-observations.md) covers all five schedules with both heap setups. The traces distinguish the schedules. The screenshots verify the same final menu. The suspended cases never reached a GUI.

### Reproduce V38

Use the private EOS 5DS 1.1.4 ROM1 and the verified V33 package in the Magic Lantern fork. From `platform/5DS.114`, use Python 3 and Unicorn 2.1.4. We ran the individual commands on Windows. The optional capture directory must be new.

```sh
make prism-v38-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_worker.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_supervision.py build/prism-v33 "$ROM"
```

The 180 V38 cases reproduced both logs and ten captures. All 736 V34 through V37 cases matched their saved logs and 46 screenshots. We repeated V36 and V37 after changing the shared fixtures. The 52 inherited test groups passed. All eight V33 files matched across three comparison builds, each single-file corruption was rejected and the 268 V33 images passed their pinned checks.

### V38 camera checklist

- [x] Review V37 and repeat the earlier startup, package and display checks.
- [x] Trace the resource worker, inbox, empty side queues and timer delivery. Verify five schedules and one stage-one delivery per start.
- [x] Check ordinary clock progress during suspension and idle, exercise the deadline and panic controls and review the existing hardware evidence.
- [ ] **Next, trace the first resource event and nonempty side queues.** Check other state actions, worker wake-up, ordinary queue pressure and callback ownership after a repeated stage.
- [ ] Identify independent watchdog configuration or a reset-cause record specific to this body. Follow abort delivery, peer cancellation and any live panic registration.
- [ ] Resolve lost events, reused GUI records, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and establish recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V38 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V37 alternate notifications and recovery

**December 28, 2026 · Offline only · Camera tests remain on hold.** [Updated checklist](#v37-camera-checklist) · [10 simulator screenshots](replay/v37-display-observations.md)

**The two startup callbacks can overlap in replay and still deliver stage one exactly once.** One client clears `0x200` and the serial receiver clears `0x8`. At V35’s critical timing, the serial interrupt left `0x200` pending. The interrupted client resumed, cleared that bit and made the only post. V35’s duplicate needed two callers clearing the same bit.

**No independent restart was observed.** A GUI reboot request used the failed property manager. In separate tests the task exception led to an idle wait and the interrupt exception led to a panic loop. Physical watchdog behavior remains unknown.

### Which source completes startup

We reviewed nine Thumb loads of the shared startup callback from three aligned pointer locations. Only the manager setup paired the callback with `0x8`. The second stage-zero client registered `0x200`. The remaining seven sites supplied other masks. Computed addresses, other processors and live substitutions remain outside this review.

The replay runs the second client’s argument forwarding, registration stores, selector and callback tail. It supplies the object and skips unrelated initialization and client work. The registered serial receiver handles a pair of group-2 messages with a request pending while busy. Three schedules interrupt the other client on its own stack. On exception return the test compares registers, status and the active stack before letting the client continue.

| Timing of the serial completion | Runs | Pending mask after first store | Stage-one poster |
| --- | ---: | --- | --- |
| After the client returned | 32 | `0x8` | Serial IRQ |
| Before the client read the mask | 32 | `0x200` | Client |
| After matching the bit, before masking IRQs | 32 | `0x200` | Client |
| Immediately after restoring IRQs | 32 | `0x8` | Serial IRQ |
| Both messages before client entry | 32 | `0x200` | Client |

All 160 runs made two protected mask stores and one stage-one post. The worker received stages 0 through 4 in order and retained the six-key subscriber. The client cleared its callback pointer on return. An immediate repeat, a simulated timer expiry and a further client visit did not post another completion. The expiry sent a client message. It supplied no evidence of a system watchdog.

Each row covers both entry modes, heap setups, stage-zero completion orders, message orders and logger settings. In 80 active controls the serial callback wrote two ring records with IRQs masked. The formatter, clock inputs, storage, message services and timer scheduling are modeled. We supplied the interrupt timing. Neither the frequency of these overlaps on hardware nor simultaneous access by two callers of the same client is established.

### Recovery while the sequencer is suspended

Each row starts from a fresh replay of the 20 V36 constructor failures. The original task remained suspended with its saved stack unchanged, the assertion guard set and mask `0x208` pending. We explicitly supplied the following events on a separate task. None was observed to arise automatically.

| Event | Cases | Result |
| --- | ---: | --- |
| GUI reboot request | 20 | Four reached a missing manager. Sixteen encountered the continuing send refusal. The second task asserted and suspended, leaving the modeled idle task runnable. |
| Exception in task context | 20 | The installed exception callback saw the existing guard, skipped a second diagnostic and suspended the second task. DryOS selected idle. |
| Exception in interrupt context | 20 | The callback returned without suspending the second task. With the panic hook empty, DryOS printed through the modeled output service and entered a self-loop. |

The idle controls reached the stock wait-for-interrupt instruction. Resuming just after it with no new work led back to the same wait. This is a bounded control flow check. It provides no elapsed-time or hardware watchdog evidence. The explicit watchdog text located in the image was beside radio test settings. We found no link from it to startup supervision.

**When registration succeeds**, the startup error callback can translate diagnostic value 29 into an abort request. Eight controls used the installed owner, checked the two-byte action and verified that a second value left the first error intact. In the failed starts the diagnostic occurs before that owner is registered. The successful controls stop at a modeled send and establish no shutdown or reset.

### V37 simulator screenshots

| IRQ after the client matches its bit | IRQ after the client restores interrupts |
| --- | --- |
| ![Shoot after the client posted stage one](replay/v37-nested-match.png) | ![Shoot after the interrupt posted stage one](replay/v37-nested-release.png) |

The [gallery](replay/v37-display-observations.md) pairs all five timings with the two heap setups. The 68 recovery and registration controls stopped before the GUI. Their evidence comes from task state, callback arguments and execution traces.

### Reproduce V37

Use the private EOS 5DS 1.1.4 ROM1 and verified V33 package in the Magic Lantern fork. From `platform/5DS.114`, use Python 3 and Unicorn 2.1.4. We used the individual commands on Windows. The optional capture directory must be new.

```sh
make prism-v37-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_sources.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_reset.py build/prism-v33 "$ROM"
```

All 228 V37 cases reproduced both logs and all ten screenshots on repeat. The 508 V34 through V36 cases matched their saved logs and 36 captures. We repeated V36 after extending the shared interrupt fixture. The 52 inherited groups passed. All eight V33 files matched across three comparison builds, each single-file corruption was rejected and the 268 V33 images matched their pinned checks.

### V37 camera checklist

- [x] Review V36, reproduce the earlier startup cases and rerun the inherited checks.
- [x] Compare the two startup sources at five timings, including active interrupt logging and a deferred client visit.
- [x] Trace reboot, exception, idle and panic behavior while startup is suspended. Check error translation with a registered owner.
- [ ] **Next, establish who can enter the second client concurrently.** Trace its worker, message delivery and timer ordering. Check whether callback ownership survives a repeated stage and whether ordinary traffic can fill the queue.
- [ ] Seek independent evidence for watchdog configuration, reset cause and any alternate panic handler. Follow the abort request through actual delivery and peer cancellation.
- [ ] Resolve lost events, reused GUI records, callback capacity, media writes, transfer ambiguity, live memory, cache and LCD lifetime. Review V7b and establish independent recovery and abort criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with V37 host tests, analysis, validation, screenshots and documentation for the personal forks. The V33 package is unchanged. No camera or SD operations or upstream submissions were made.

## V36 serial notifications and recovery

**December 28, 2026 · Offline only · Camera testing remains on hold.** [Updated checklist](#v36-camera-checklist) · [12 simulator screenshots](replay/v36-display-observations.md)

**The registered serial path delivered stage one exactly once in all 144 starts.** Both notifications reached the manager. The first callback finished and set the sent flag before the second could inspect it. V35's duplicate required a second callback to run on a separate stack during the first. We found no way for these two messages to do that through the tested receiver.

**Resuming the sequencer did not restore startup.** All 20 failure cases retained the assertion guard and mask `0x208`. Four reached a missing manager again. The other 16 suspended again, twice, when the original send failure persisted. No traced caller automatically resumed the sequencer.

### How the second request arrived

The test runs the manager's listener registration and the stage-zero serial setup. The ROM initializes 80 receive and 55 transmit slots using supplied storage and installs the request and word handlers. A simulated peer supplies two six-byte group-2 messages, kinds 0 and 14 in either order. Each requires three clocks. The test supplies an interrupt ID and exception entry state, then executes the vector, dispatch, handler and exception return. Both messages arrive before the manager worker drains either record.

| Second request | Starts | What the instructions did |
| --- | ---: | --- |
| Separate request after the first return | 48 | The second callback saw the sent flag already set. |
| Request while the last word was busy | 48 | The request handler recorded a pending request. The word handler revisited it after the callback returned and started the next clock. |
| Request raised after matching bit 8, at the V35 overlap point | 48 | IRQs were already masked on entry to the callback. The replay held the new request until exception return. |

The checks cover both loader entry modes, both heap setups, both stage-zero completion orders and both message orders. In each row, 16 starts completed bit 8 first, 16 completed it last with a buffered queue and 16 delivered directly to a waiting sequencer. Each run received stages 0 through 4 in order and retained the six-key subscriber. In the waiting case the interrupted task has priority `0x14` and the sequencer has priority `0x19`.

The instruction trace checks the IRQ mask throughout dispatch, depth one at the callback, the bit update, the sent flag store and the return to the receiver. The pending request in the third row is a model input. The test does not emulate the interrupt controller's latching policy. The busy case independently exercises the ROM's own pending flag. Pin levels, peer contents, task schedules, serial allocation, the inactive logger, manager sends and payload handlers remain controlled inputs. Other callers, active logging, different processors or independently delivered events could change the result.

### What happened after suspension

The replay preserves the saved sequencer stack and the other runnable task from V35. Requesting activation of that other task left the sequencer suspended and its saved stack byte-for-byte unchanged. A separate control explicitly requested the sequencer by task handle through the stock wrapper.

| Constructor failure | Cases | First targeted activation | Second targeted activation |
| --- | ---: | --- | --- |
| Missing manager | 4 | The nested handler returned, filled the diagnostic record and reloaded a null manager. Execution stopped before reading its task field. | Not attempted. |
| Task or message buffer failure | 16 | The nested handler returned to the outer diagnostic path. After modeled time, log and output services, the outer handler suspended the sequencer again. | Stage zero attempted its next manager send. The same modeled refusal raised a third assertion and suspended the task again. |

The 16 cases include both retained and cleared task words. No startup post, file service or subscriber appeared. The missing-manager stop avoids interpreting low vector memory as a valid object. The replay establishes neither a physical fault nor a reset. A review of direct Thumb calls and aligned pointers found task creation, a separate stored handle and a caller-supplied index among the activation paths. The review cannot exclude indirect callers, watchdogs or an independent reset.

### V36 simulator screenshots

| Busy request, buffered queue | Request during callback, waiting sequencer |
| --- | --- |
| ![Shoot after a deferred request](replay/v36-nested-busy-last.png) | ![Shoot after a request during the callback](replay/v36-nested-during-waiting.png) |

The [gallery](replay/v36-display-observations.md) indexes all 12 captures. The matching Shoot images verify the retained display. The timing evidence comes from the instruction trace. The failure cases never reached the GUI.

### Reproduce V36

Use the private EOS 5DS 1.1.4 ROM1 and the verified V33 package. Run from `platform/5DS.114` in the Magic Lantern fork with Python 3 and Unicorn 2.1.4. We used the individual commands on Windows. The optional capture directory must be new.

```sh
make prism-v36-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_serial.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_recovery.py build/prism-v33 "$ROM"
```

The 164 cases reproduced both logs and all 12 PNGs on repeat. The 116 V34 and 228 V35 cases matched the saved logs and all 24 earlier captures. All 52 inherited regression groups passed. The eight V33 files matched three comparison builds. Checks rejected individual corruption of each file and verified the 268 V33 screenshots. No camera package changed.

### V36 camera checklist

- [x] Reproduce V35, recheck V34, verify the pinned V33 inputs and repeat the inherited regressions.
- [x] Follow both qualifying notices through the registered receiver, including a busy request and the V35 overlap point. Check delivery, registration and rendered pixels.
- [x] Follow the saved task through unrelated and targeted activations. Check the outer suspension and the next failed send.
- [ ] **Next, check alternate notification sources and independent recovery.** Trace any other producer of bit 8, active logging or interrupt re-entry, and the watchdog or reset path while the sequencer is suspended.
- [ ] Check ordinary queue pressure, duplicate stage effects on registration, dropped events, reused GUI records, callback limits and peer cancellation timing.
- [ ] Resolve outstanding media writes, ambiguous transfers, live memory, cache and LCD lifetime. Review the V7b incident and establish independent abort and recovery criteria before any separately authorized trial. V8b remains the latest camera milestone.

Codex assisted with the V36 offline tests, review, screenshots and documentation for the personal forks. No upstream submission, camera operation or SD change was made.

## V35 startup queue and task suspension

**December 28, 2026 · Offline only · Camera testing remains on hold.** [Updated checklist](#v35-camera-checklist) · [14 simulator screenshots](replay/v35-display-observations.md)

The stock startup queue held **ten words**. With the completion order used in V34, occupancy peaked at **one**. A full queue returned **13**. V34's injected 5 tested the caller's failure handling. It did not identify the queue's return code.

A separate timing test found that two overlapping notifications could queue stage one twice. The worker then selected the stage-one handler with the stage-three mask already installed. **The overlap was forced.** We still need to establish whether the source of these notifications permits concurrent calls on the 5DS.

### V34 review

Both local V34 trees matched the installation manifest. Replaying all 116 cases reproduced the two saved logs and the ten Shoot captures byte for byte. All 52 inherited groups passed, including V19 on the full tree. The V33 package matched all eight files in each of three comparison builds. All eight single-file corruption checks passed and the 268 V33 screenshots matched their pinned digests. After changing the shared fixtures we repeated V34 and the 16 startup, controller and ownership regression groups.

### Queue creation, delivery and pressure

The tests execute the 1.1.4 queue constructor, post, receive and ready-list instructions with the same emulated memory as the startup worker. The fixture supplies a free object, 40 bytes of storage, task records and scheduling inputs. DryOS creates the handle and updates the counters. Each successful start checks stages 0 through 4, then the six-key subscriber and the Shoot surface. Later startup stages remain outside this measurement.

| Schedule | Runs | Observation |
| --- | ---: | --- |
| Buffered, five V34 orders | 80 | Each stage posted once to an empty queue. Each receive took the corresponding word. |
| Receiver waiting, sender priority `0x14` | 16 | DryOS wrote directly to the receiver's stack. The sender returned from the post before the worker ran. |
| Receiver waiting, sender priority `0x1A` | 16 | DryOS selected the priority-`0x19` sequencer inside the post. We scheduled registration before the sender returned. |
| Nine extra words | 16 | Stage one took the last slot. Draining all ten words preserved their order across wraparound. |
| Ten extra words | 16 | The callback returned 13. All ten older words survived. After draining them, two more qualifying notifications produced no retry. |

All 112 successful runs retained tracking. The sender priorities are comparisons. The actual notifying task and the time available before it resumes remain unknown. The test models the stack swaps for direct delivery. The pressure controls insert extra words with the stock post and remove them through a separate receive. The worker never executes those words. No ordinary start produced the test backlog.

### Two notices before the sent flag

Both orders of group-2 kinds 0 and 14 ran on separate stacks with bit 8 outstanding. We paused the first call, ran the other to completion and resumed the first. The test executes the interrupt mask and restore instructions and checks that each mask store occurs with IRQs disabled. The first test of the pending bit occurs **before** that protected update.

| First call paused | Trials | Words read by the worker after stage zero |
| --- | ---: | --- |
| Before reading the pending mask | 16 | `1` |
| After matching bit 8, before disabling interrupts | 16 | `1, 1` |
| After restoring interrupts, before posting | 16 | `1` |
| After the callback, before setting the sent flag | 16 | `1` |

In the double-post case the second caller cleared 8 and posted. The resumed caller read zero inside the protected region, stored zero and posted again. The first receive installed mask `0x102080`. Without another completion the next receive advanced the counter to 3 and installed `0xC00`, while the queued word selected the original stage-one function again. The test stops before that second call. It does not establish repeated initialization, a lost subscription or a camera failure.

### Where the second assertion leads

In the 20 V34 constructor failure cases DryOS removed the sequencer from its ready list, set its state to `0x02`, saved its stack and switched to the second modeled runnable task. The startup mask remained `0x208`. As a separate control we invoked the corresponding resume routine in each case. The saved stack returned to the nested assertion handler with its guard still set. This establishes suspension under those inputs. No automatic resume, watchdog action or safe shutdown was observed.

### Simulator screenshots

| Sender continued | Sequencer selected during the post |
| --- | --- |
| ![Shoot after sender-first delivery](replay/v35-nested-sender-first.png) | ![Shoot after receiver-first delivery](replay/v35-nested-receiver-first.png) |

The [complete gallery](replay/v35-display-observations.md) shows the same retained Shoot frame in each successful schedule. The traces distinguish the order. No pre-GUI failure or overlap case produced a screen.

### Reproduce V35

Use the private EOS 5DS 1.1.4 ROM1 and verified `build/prism-v33` directory from the Magic Lantern fork. Run from `platform/5DS.114` with Python 3 and Unicorn 2.1.4. The direct commands below were used on Windows. The queue test accepts an optional fresh capture directory.

```sh
make prism-v35-test ROM="$ROM"
# Equivalent individual runs with screenshot collection
python3 -B phase4/test_startup_queue.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_overlap.py build/prism-v33 "$ROM"
python3 -B phase4/test_startup_suspend.py build/prism-v33 "$ROM"
```

The 228 cases comprise 144 queue cases, 64 overlaps and 20 suspensions. Each forced resume continues its existing suspension case. Repeating the tests reproduced all three logs and 14 PNGs. The V33 executable, camera and SD card were untouched. Startup failures, task availability, service replies, message sources and relative timing remain model inputs.

### V35 camera checklist

- [x] Reproduce V34 and verify both trees, package checks, inherited regressions and screenshots.
- [x] Check the startup queue's size, delivery to a waiting task, pressure, wraparound and retry after capacity returns.
- [x] Compare four notification timings and check the worker's next selection after duplicate delivery.
- [x] Follow nested assertions through task suspension and distinguish a forced resume from automatic recovery.
- [ ] **Next, identify who delivers group-2 kinds 0 and 14.** Check task priorities and serialization before treating overlap as reachable. Determine how a repeated stage would affect registration and whether ordinary producers can fill the queue.
- [ ] Identify any independent resume or recovery path. Recheck lost events, reused GUI records, callback limits and peer cancellation and execute timing.
- [ ] Resolve outstanding media writes, ambiguous transfers, live memory, cache and LCD lifetime. Review the V7b incident and agree on independent abort and recovery criteria before a separately authorized camera trial. V8b remains the latest hardware milestone.

Codex assisted with the V35 host tests, analysis, screenshots and documentation for the personal forks. No upstream submission or camera test was performed.

## V34 startup ownership and recovery

**December 28, 2026 · Offline only · Camera testing stays on hold.** All 40 successful starts with both Canon heaps retained callback tracking. Another 40 controls skipped the secondary pool and also tracked the subscriber. None of these runs required changing the startup callback or its mask. The V33 untracked comparison still depends on a forced condition.

The most important failure occurred earlier. When the simulated queue refused the stage-one post, two more valid notifications did not retry it. The six-key subscriber never registered in those 16 runs. A missing subscriber and a working subscriber outside ML tracking have different consequences.

### What changed in the replay

V34 uses the existing V33 executable. The host tests now run the 1.1.4 heap setup and allocation instructions for the property manager, state machine, buffer, stage-one registration packets, owner records, subscriber tokens and list records. They compare the addresses the ROM returns with the expected allocation sequence. Earlier fixtures provided those addresses directly.

The constructor published the callback and bit 8 with one doubleword store. The replay observed both words at `FE465E78` and no subsequent writes to the pair. The manager handled messages 14 and 0 from stage zero and processed a group-2 kind-13 notice without clearing bit 8. A later kind 0 or 14 cleared it. The tests varied ARM and Thumb loader entry and whether bit `0x10` arrived before or after construction.

| Order of bit 8 relative to `0x200` | Six-key registration | Nested pool | Default-only control |
| --- | --- | ---: | ---: |
| First | Before or after GUI startup | 16 | 16 |
| Last | Before or after GUI startup | 16 | 16 |
| Last, notifier paused after its callback | Before notifier set its sent flag | 8 | 8 |

In the last row, the simulator saved the notifier's CPU context and stack at `FE465D7A`, ran stage one and all four registrations, then resumed that same instruction. The stock worker handled the pending notice after registration. This is a scheduled interruption. Whether DryOS permits this whole interval on the camera is unknown.

The three earlier clients registered 11, 37 and four keys on the same lists. Two file-service keys, `8000001D` and `8003000B`, also appear in the shutdown registration. The tests checked the forward and backward links and token identities of all 58 nodes across 52 distinct keys. Canon's table was restored on entry to its registration handler. ML already owned the callback before Canon published the token, before the first link and during both stock defaults. The defaults were `FF` for the normal request and `FFFFFFFF` for abort. This covers registration and initial dispatch. The V33 sender comparison separately covers a later cancellation and replacement.

### Failure boundaries

| Model input | Runs | Last verified observation |
| --- | ---: | --- |
| Post service returns 5 after the last bit clears | 16 | Mask zero, stage index 1, sent flag 1 and empty modeled queue. Repeating the qualifying kind and then sending the other qualifying kind drained two records without another post. |
| Manager allocation fails | 4 | Assertion `2DA` entered the registered handler. Its diagnostic property submission triggered `1F2` with the manager still absent. |
| Task or buffer fails and both sends report failure | 16 | Assertion `38` recurred while sending the diagnostic packet containing property `80030002` and value 29. Cleared and residual task words were tested. |

The assertion tests execute Canon's installation of the handler and follow the second entry past its recursion guard. With a modeled sequencer task and zero context counters, execution reached the kernel task operation at `80000D58`. Replay stops before that operation. No task termination, restart, watchdog recovery or safe power-off was observed. The rejected post models a failure return. Actual queue capacity and the possibility of this return during startup remain open.

### Display evidence

| Nested pool, early completion | Nested pool, interrupted notifier |
| --- | --- |
| ![Shoot after early manager completion](replay/v34-nested-first-before.png) | ![Shoot while testing notifier interruption](replay/v34-nested-preempt-before.png) |

[All ten captures](replay/v34-display-observations.md) matched the expected 960 × 540 CPU surface. None was dark or partial. The failure tests stopped before a GUI existed. The captures cannot establish callback ownership or LCD output.

### Reproduction and limits

From `platform/5DS.114` in the Magic Lantern fork, point `ROM` at the private 1.1.4 image and use the verified `build/prism-v33` directory. The tests use Python and Unicorn 2.1.4. No compiler or new camera package is needed for these tests.

```sh
make prism-v34-test ROM="$ROM"
# Equivalent direct commands. The optional capture directory must be new.
python3 -B phase4/test_startup_heap.py build/prism-v33 "$ROM" "$CAPTURES"
python3 -B phase4/test_startup_assert.py build/prism-v33 "$ROM"
```

On this host the two Python entry points ran directly. The ROM digest, stock signature, package and core hashes and replay record are checked through the existing V33 replay tools. All eight existing package files matched the three preserved comparison directories. Each single-file corruption was rejected. No new Arm build, Ghidra run or QEMU session was performed.

The sparse heap model reserves only pages touched by these allocations. Task creation, queue results, lock returns, unrelated services, record frees, payload processing and notification timing are modeled. The default-only control omits the nested-pool call. It does not demonstrate recovery from a failed allocation. Neither the actual first boot allocation history nor every possible ordering has been established.

### V34 camera checklist

- [x] Check allocator provenance, earlier registrations, shared lists and the interval before the sent flag on the selected cold-start path.
- [x] Distinguish a late notification, a rejected stage post and recursive assertion handling.
- [ ] **Next, follow the sequencer post into the DryOS queue with its actual startup depth.** Determine when a failed post is reachable and what happens after the kernel task operation. Keep the failure cases separate from ordinary startup.
- [ ] Bound preemption and callback ownership under queue pressure, lost events, reused GUI records and exhausted callback slots. The other processor's cancellation and execute policy remains unknown.
- [ ] Review media completion, ambiguous transfers, live memory, cache and LCD lifetime, and independent recovery criteria. V8b remains the latest hardware evidence.

Codex assisted with the V34 tests, analysis, screenshots and documentation for the personal fork. No upstream submission or camera test was performed.

## V33 shutdown requests without callback tracking

**Camera testing remains on hold.** [Checklist](#v33-camera-checklist) · [268 captures and anomaly review](replay/v33-display-observations.md)

**Canon’s local controller can advance a replacement with an older callback if the peer supplies a cancellation and a new request early.** The local sender can even acknowledge cancellation before that callback returns. V33 does not establish that the real peer sends this sequence.

The local 1.1.4 ROM covers the camera-side serial handlers, property manager and controller. The available files contain no matching other-processor program or captured power conversation. The camera-side sender transmits replies. A simulated peer still chooses which requests to send and when.

### Startup controls

V33 keeps V32 application behavior. The build has its own version label and verification hashes. Both startup orders below completed the simulated registration and replacement checks. The images show the same CPU-rendered menu. They cannot establish sender timing, controller ownership or physical display output.

| 0x10 completed first | 0x10 completed last |
| --- | --- |
| ![First completion](replay/v33-stage0-current-first.png) | ![Late completion](replay/v33-stage0-current-last.png) |

### What the local controller accepts

A second normal input by itself left the original stop pending. A **cancel followed by a new normal input** changed the result. The original notification reached the new request while its own GUI event was still waiting. One controller record produced one stage-zero post on the replacement. No final power command was submitted.

The test uses a working manager and deliberately removes the startup mask at the V32 ownership check. It restores the mask after that decision. Canon retains the original subscriber. This isolates an untracked path and does not establish that an actual constructor failure gets this far.

The earlier replay supplied a controller call directly. Here the GUI runs the 1.1.4 producer at `FE513238`. It stores the three words of the message in the record provided by the pool. The separate DryOS simulator executes the queue post and poll on that **same pointer**. Canon’s consumer at `FE512EDC` reads the record, checks the filter, copies the words, then calls `FE61B1A2` at `FE5130EA`. The idle handler calls the stock completion with the GUI bit. The test checks which request owns that bit at entry, which stage is posted and whether the record returns to its pool.

| Supplied inputs | Delayed notification | Result |
| --- | --- | --- |
| Normal | Controller queue | Original request advanced |
| Normal, normal | Controller queue | Same request, no second GUI stop |
| Normal, cancel | Controller queue | No owner at callback entry. Replay stops there |
| Normal, cancel, normal | Original still in GUI | Replacement advanced early |
| Normal, cancel, normal | Original already in controller queue | Replacement advanced early |

The 144 schedules vary ARM and Thumb entry, queue position 0 or 511, the initial and registered filters, and the incoming completion flags. The controller uses its stock 512-entry queue size. No other task is waiting in the kernel fixture. Message allocation, handles, wake flags, pool counts, GUI receive, device services, the stage post service and task scheduling remain modeled. The controller runs in the idle state with a free pool. The replay supplies serial edges and input words.

> [!WARNING]
> **All five controller captures are anomalous dark surfaces.** With tracking declined, ML did not open a window. The simulator preserves the dark CPU background and does not render Canon’s own screen. These images cannot distinguish a late callback from a live one. Use the queue and stage checks for that distinction. Compare the separate [successful startup](replay/v33-stage0-current-first.png).

| Original waiting in the GUI | Original waiting in the controller |
| --- | --- |
| ![Dark GUI delay](replay/v33-controller-gui.png) | ![Dark controller delay](replay/v33-controller-controller.png) |

The other dark captures show [one request](replay/v33-controller-single.png), [a duplicate](replay/v33-controller-repeat.png) and [cancel without replacement](replay/v33-controller-unowned.png).

### What the camera-side sender actually emits

**Waiting for a cancellation acknowledgment can still leave the previous callback in the controller queue.** A peer that waits for the original response before canceling faces a different sequence. In the two single-request controls the camera-side sender offered no reply while the controller record waited. A peer enforcing that rule would still be waiting. No experiment here establishes which rule the other processor uses.

The comparison uses the same simulated startup and three paths. The first runs Canon’s original GUI task at `FE12B1F0` for the stop, including the handler table lookup. The comparison isolates stock GUI dispatch within the V33 setup. The second goes through V33 with tracking unavailable. The third retains tracking from a successful startup. All three dispatch incoming messages, completions and state changes through the stock manager table, then run the local serial handlers. The peer provides words and clock completions. Tracked replacements use the same controller queue twice.

| Peer behavior | Camera-side observation |
| --- | --- |
| Wait for original, flag 0 or 1 | State 2 or acknowledgment only after the original controller callback |
| Cancel with both flags 0, or both 1, then wait | No reply at the sampled wait. No replacement supplied |
| Cancel and replace immediately, flags 0, 0, 0 or 0, 0, 1 | State 2 or an acknowledgment was transmitted |
| Original flag 0, cancel flag 1, wait for the complete reply, then replace with flag 0 | Cancellation acknowledgment transmitted. Sender remained disabled for the subsequent state change |
| Original flag 1, cancel and replace with flag 0 | State 2 transmitted with one completion still outstanding |

With the original GUI task or the passive wrapper, the older callback advanced the replacement in all four replacement schedules. With tracking, the older callback left the replacement waiting for its own GUI event and only that event’s callback advanced it. The same output bytes appeared on all three paths. A matching reply alone cannot establish ownership. In the immediate all-zero schedule the untracked request even sent state 2 with its own GUI event still pending. No test injects the external execute command here.

A harness correction separates the simulated 32-byte manager object from the 16-byte state-change packet. Both previously used the same test address. Earlier isolated tests could return without dispatching through the table again. Continuing through the table exposed the collision. The new test checks for separate addresses and verifies the manager bytes across the exchange. This changes no firmware allocation.

> [!WARNING]
> **The first two captures below are anomalous dark frames.** The stock and passive paths have no ML window. The third image is the retained CPU surface from the tracked comparison. Physical display behavior and request timing cannot be read from these pixels.

| Original GUI task | Passive V33 | Tracked V33 |
| --- | --- | --- |
| ![Stock GUI, dark](replay/v33-wire-stock-wait-cancel.png) | ![Passive GUI, dark](replay/v33-wire-passive-wait-cancel.png) | ![Tracked surface](replay/v33-wire-tracked-wait-cancel.png) |

### Verification and reproduction

The 144 controller tests comprise 16 single inputs and 32 each for repeated, canceled, delayed GUI and delayed controller cases. Both replacement groups advanced early in all 64 untracked runs. In the separate sender comparison, eight peer schedules × three GUI paths × two entry modes × two display states gave 96 runs. Of the 48 with a replacement, 16 original GUI and 16 passive runs advanced early. All 16 tracked runs waited for the current callback. The counts do not estimate the likelihood of the sequence on a camera.

The earlier replay families ran on V33 in groups. The affected startup and manager groups ran again with the corrected allocation. The two new groups, captures, package and historical report checks ran separately. The 1,452 previous captures were verified against the repository and reused. No prior hardware evidence changed. No camera or SD operations were performed.

All eight files matched across four offline builds, including a fresh archive from the V33 implementation commit. The application core changed only in its version labels relative to V32. The local ignored package is `platform/5DS.114/build/prism-v33/5DS-114-v33-static-menu.BIN` (248,928 bytes). SHA-256 is `d73c9e4c693f618badd8b225f933c443582bdd8636553a8a9678dde0eae67668`. The builds used the local network-disabled toolchain. Only the source, tests, documentation and simulator images are committed.

From `platform/5DS.114`, use Arm GNU 13.3, Ghidra 12.2, Python and Unicorn. Point `PRISM_TREE` at the Prism checkout and `ROM` at the private 1.1.4 ROM1. Keep earlier packages in `build`. Choose fresh `REBUILD` and `CAPTURES` directories.

```sh
make prism-v33 prism-v33-validate ROM="$ROM"
make prism-v33-test ROM="$ROM"
python3 -B phase4/build_v33.py "$REBUILD" "$ROM"
python3 -B phase4/test_v33_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD" --jobs 4
```

The suite reruns history by default. Append `--history "$V32_CAPTURES"` to validate a prior V32 suite root and reuse its images. For only the two new groups run `test_controller_queue.py` and `test_controller_sender.py` under `phase4` with the V33 package directory and ROM path. An optional fresh capture directory selects representative runs.

### Screenshot review for V33

> [!WARNING]
> **67 blank and five partial frames require review.** Of the blank images, 21 waited for display replies, 11 suppressed the menu, one restored the background, 13 declined to draw during manager controls and 21 came from untracked controller and sender comparisons. Five partial frames show work in progress. The [complete screenshot index](replay/v33-display-observations.md) pairs each anomaly with a rendered control and lists the completed surfaces.

Two cancellations originally shared a screenshot name. The older [rendered cancellation](replay/v33-controller-canceled.png) and the new [dark ownerless stop](replay/v33-controller-unowned.png) now have separate entries. All 268 current images matched the repeat captures. Verification rejected a wrong image at every position, a rename, a missing image and an extra image.

### V33 camera checklist

**Camera testing stays on hold.** V8b’s worker marker remains the last physical evidence. The next decision is whether a working manager can reach the untracked state without the injected mask change.

- [x] Render static Shoot and exercise startup, active painting and window retirement offline.
- [x] Distinguish a repeated request from cancellation followed by replacement. Compare original, passive and tracked dispatch through the controller and local sender.
- [x] Verify the package, the inherited tests and [all V33 screenshots](replay/v33-display-observations.md).
- [ ] **Next, check real startup paths that could leave a working subscriber untracked.** Resolve assertion and missing-notification recovery. Either rule out early replacement or keep a delayed callback from advancing it.
- [ ] Establish the other processor’s cancellation, acknowledgment, re-enable and execute policy. Check missing current events, queue pressure, slot reuse, callback capacity and preemption.
- [ ] Account for media writes and a lost transfer interrupt after submission. Never infer success or resend an ambiguous command.
- [ ] Review timing, stack, cache and LCD lifetime. Define stop conditions and recovery before any limited trial.

Codex assisted with V33 under owner direction, including simulator work, testing, captures and documentation.

## V32 incomplete manager startup and shutdown

**Keep camera testing on hold.** Failed starts reached a Canon assertion or waited for a missing completion. Single shutdowns completed only with a working manager and modeled service replies. With tracking unavailable, an older callback still advanced a replacement in the forced overlap controls. See the [camera checklist](#camera-test-checklist) and [screenshot index](replay/v32-display-observations.md).

### The first manager message after stage zero is posted

**A posted startup stage cannot establish a safe shutdown path.** The service created here is Canon’s property manager. The shutdown subscriber registers through it later. V31 stopped its failed starts at the stage-zero post. This comparison continues the same CPU state through the stage-zero handler, including the first property-manager send. No shutdown request or successful callback is supplied on a failed start.

| Injected failure | Runs on V31 | Observed next boundary |
| --- | ---: | --- |
| Manager allocation | 4 | The stock caller found no manager and reached assertion 0x2da |
| Task creation | 8 | No task was created. A modeled send error reached assertion 0x38 |
| Buffer allocation | 8 | Task and manager cleanup had been requested. A modeled send error reached assertion 0x38 |

The latter two groups check both an unchanged and a cleared task word after the release service. The task service return is a fixture input. The null check, message kind 14, error checks and assertion calls execute Canon instructions. No run reached the six-key registration, GUI queue or a tracked shutdown. The replay stops at the assertion. Physical assertion behavior remains unknown.

Eight successful controls ran the remainder of stage zero, including its second manager message, then the existing registration, cancellation and replacement callback checks. ARM and Thumb entry, both orders of the 0x10 completion and both registration timings were covered. Other startup services and task scheduling remain modeled.

> [!NOTE]
> Both images are actual simulator captures from **successful V31 comparison starts**. The failures stop before a GUI surface exists. Neither image represents a failed startup or evidence of LCD output.

| 0x10 arrived first | 0x10 arrived last |
| --- | --- |
| ![Successful earlier signal](replay/v32-stage0-prior-first.png) | ![Successful later signal](replay/v32-stage0-prior-last.png) |

### V32 checks the constructor result

The successful 1.1.4 constructor stores the startup callback and its completion mask together at 0x512c and 0x5130. The three failed cold starts left both words zero. The common setup flag at 0x5128 was one even on failure. The manager pointer at 0x511c alone was also insufficient after cleanup.

V32 checks the callback and mask before adopting the property action table or entering the menu path. At stage one it also checks that the manager address falls in the expected memory range. It does not follow a released pointer to decide whether the constructor succeeded. The first decision holds for the boot. If the check fails, the original stage handler still runs, and the ML GUI wrapper passes the original event to its stock handler. This does not create a missing task, suppress a Canon assertion or complete a power request.

| Successful V32 startup, 0x10 first | Successful V32 startup, 0x10 last |
| --- | --- |
| ![First completion control](replay/v32-stage0-current-first.png) | ![Last completion control](replay/v32-stage0-current-last.png) |

All 20 V32 failure comparisons reached the same assertion boundaries as V31. All eight successful V32 controls reached the intended replacement callback. The failed paths stop **before** the new check could affect registration. The forced controls below exercise the new check separately.

The constructor tests start with the completion words unset. Older isolated GUI and registration replays that omit the constructor now supply its successful pair explicitly for the V32 package. Those replays cannot establish that the factory actually ran.

### The missing completion

**Successful sends do not release the next stage.** In 16 additional task or buffer failure schedules, both stock sends were deliberately given successful returns. After the independent 0x200 completion, the startup sequencer still waited for 0x8. Four healthy starts with the manager notification withheld also waited. None of the 20 runs posted stage one, registered the subscriber, opened a GUI queue or started a normal request. The simulation stops at this wait. There is no timeout or recovery claim.

On the successful path, the constructor supplies the receive callback at 0xfe465d3f. We scheduled notification group 2, with kind 0 or 14. The registered routine called the startup completion handler with 0x8, then queued its own kind-10 record. The stock manager consumed that record with the payload service modeled. If 0x200 had already arrived, stage one was posted before the notifier stored its separate sent flag at 0x5118. Waiting for that flag inside stage one would introduce another ordering dependency.

All 32 successful schedules reached the expected replacement callback. The two registration schedules cover before GUI dispatch and during first paint. The four images vary the notification and which startup bit arrived last.

| Notification | 0x8 first | 0x8 last |
| --- | --- | --- |
| Group 2, kind 0 | [Shoot](replay/v32-completion-0-first.png) | [Shoot](replay/v32-completion-0-last.png) |
| Group 2, kind 14 | [Shoot](replay/v32-completion-14-first.png) | [Shoot](replay/v32-completion-14-last.png) |

### Shutdown after successful initialization

A further 96 runs combined that startup with the normal replacement and abort paths. Each row covers 16 schedules across the two entry modes, two manager notifications, both startup bit orders and both display states. The normal path delivered the older controller reply after the replacement.

| Condition | Observed boundary |
| --- | --- |
| [No execute request](replay/v32-power-silent.png) | No transfer submitted |
| [File service still busy](replay/v32-power-busy.png) | Waited for media, no transfer submitted |
| [Execute and completion](replay/v32-power-execute.png) | One normal handoff |
| [Normal interrupt lost](replay/v32-power-lost.png) | One handoff, Canon assertion |
| [Abort and completion](replay/v32-power-abort.png) | One abort handoff, normal callback tracking stayed idle |
| [Abort interrupt lost](replay/v32-power-abort-lost.png) | One handoff, Canon assertion |

| Normal completion | Missing completion |
| --- | --- |
| ![Menu retained after successful modeled transfer](replay/v32-power-execute.png) | ![Same retained menu at the assertion](replay/v32-power-lost.png) |

These are retained CPU frames. The active controller, media, queue and transfer assertions distinguish the outcomes. The tests supply scheduling and service responses. They cannot establish physical power-off.

### What if the GUI starts anyway?

These are deliberately forced controls. For the task and buffer failures the harness lets the sends report success and supplies **both** stage completions, including the missing 0x8. The four other controls use a successful constructor and then remove or change one completion word before stage one. The harness allows the registration packets to queue and does not deliver a subscriber. A missing manager allocation stops earlier at the stock null check and is excluded from these controls.

V31 attempted to display Shoot in all 48 comparisons. In the failed buffer case it also selected the property action table despite the earlier cleanup request. V32 left the table untouched, restored the stock startup slot and passed ordinary input and both kinds of stop record to Canon in all 96 schedules. Restoring the two completion words after rejection did not turn ML back on. Neither the caller nor the fixture supplies a shutdown callback here. The final check is the controller send boundary.

> [!WARNING]
> **All six dark V32 frames below are anomalous if interpreted as a working menu.** The modeled GUI reached readiness with the dark test background. V32 left that surface unchanged after it rejected the startup state. Each row links a separate V31 comparison that opened Shoot under the same forced condition. A visible menu in those controls says nothing about safe power-off.

| Forced condition | V32 background | V31 comparison |
| --- | --- | --- |
| Task creation failure | [Dark](replay/v32-passive-task.png) | [Shoot](replay/v32-unguarded-task.png) |
| Buffer allocation failure | [Dark](replay/v32-passive-buffer.png) | [Shoot](replay/v32-unguarded-buffer.png) |
| Missing callback | [Dark](replay/v32-passive-no-callback.png) | [Shoot](replay/v32-unguarded-no-callback.png) |
| Missing mask | [Dark](replay/v32-passive-no-mask.png) | [Shoot](replay/v32-unguarded-no-mask.png) |
| Changed callback | [Dark](replay/v32-passive-wrong-callback.png) | [Shoot](replay/v32-unguarded-wrong-callback.png) |
| Changed mask | [Dark](replay/v32-passive-wrong-mask.png) | [Shoot](replay/v32-unguarded-wrong-mask.png) |

| V32, no drawing after rejection | V31, same forced buffer failure |
| --- | --- |
| ![Dark background after rejected initialization](replay/v32-passive-buffer.png) | ![V31 control drew a menu despite cleanup](replay/v32-unguarded-buffer.png) |

### Can Canon finish shutdown with ML disabled?

**A functioning manager can complete a single modeled shutdown. A failed manager has no demonstrated safe path.** These 112 controls used a functioning constructor and manager notification. To keep ML out of the path, the simulator deliberately changed one of the two completion words at stage one. It restored the pair after rejection and delivered the real six-key registration either before or after GUI startup. Ordinary input did not replace the stock subscriber. Both entry modes and all four word changes were exercised.

Each of the following 16-run groups checks the actual stock callback, GUI queue and power handoff independently of the surface. The simulated controller and transfer services remain external inputs.

| Condition | Outcome | Dark frame | Separate menu control |
| --- | --- | --- | --- |
| No execute | No submission | [Stock only](replay/v32-stock-only-silent.png) | [Shoot](replay/v32-power-silent.png) |
| Media busy | No submission | [Stock only](replay/v32-stock-only-busy.png) | [Shoot](replay/v32-power-busy.png) |
| Execute | One handoff, completion delivered | [Stock only](replay/v32-stock-only-execute.png) | [Shoot](replay/v32-power-execute.png) |
| Normal interrupt lost | One handoff, assertion | [Stock only](replay/v32-stock-only-lost.png) | [Shoot](replay/v32-power-lost.png) |
| Abort | One handoff, completion delivered | [Stock only](replay/v32-stock-only-abort.png) | [Shoot](replay/v32-power-abort.png) |
| Abort interrupt lost | One handoff, assertion | [Stock only](replay/v32-stock-only-abort-lost.png) | [Shoot](replay/v32-power-abort-lost.png) |
| Old stop after cancellation and replacement | Older callback advanced replacement | [Stock only](replay/v32-stock-only-replacement.png) | [Tracked control](replay/v32-stage0-current-first.png) |

> [!WARNING]
> **All seven dark frames are flagged.** The successful notification is followed by a deliberately missing mask in the captured runs. ML declined to paint, leaving the dark fixture background. The same frame appears after success, a media wait and an assertion. It cannot establish the shutdown result.

In the 16 replacement controls, the older GUI event reached the original controller callback while the replacement’s event was still queued. The replacement’s wait cleared and one stage was posted. The test stopped before any transfer. The harness schedules this overlap. Its frequency and reachability on the physical camera are unknown. The managed V32 controls retained the replacement until its own callback.

The cold-start checks independently verify eight zero words beginning at 0x5118 in the stock initialized RAM image. This does not establish the contents after a warm restart or reuse of the manager. The continuation groups execute the stage-zero handler in both the accepted-send and failed-send controls.

### Package and test coverage

The ignored Magic Lantern directory `platform/5DS.114/build/prism-v32/` contains all eight files, including `5DS-114-v32-static-menu.BIN`. The package is 248,928 bytes and its core is 245,120 bytes. Package SHA-256 is `f5d7a782e22760494baf300a9be83bdfcdd46a63aa70c519d7821ad3b2c6a023`. The eight files matched across four builds of this revision, including an archive of [the committed code](https://github.com/teezyyoxo/magiclantern_simplified-5ds/commit/0811f6e589f01e94513dc7133ff4eb50532c7c90). The verifier rejected single-file damage to each of the eight package files.

| New schedules | V32 | V31 comparison |
| --- | ---: | ---: |
| First stage and constructor failures | 28 | 28 |
| Missing and delivered notifications | 52 | — |
| Managed shutdown through transfer | 96 | — |
| Forced GUI startup | 96 | 48 |
| Working stock subscriber with ML disabled | 112 | — |
| **Total** | **384** | **76** |

The application and comparison groups ran offline, including the inherited replay cases on V32. The 1,205 older screenshots were rechecked against the prior V31 suite output. The combined command and report logic was checked using saved group results. An observed assertion, stall or early advance counts as a reproduced result, never as a successful power-off.

From `platform/5DS.114` use the local Arm GNU 13.3, Ghidra 12.2, Python and Unicorn environment. Set `ROM` to the private 1.1.4 ROM1 and `PRISM_TREE` to the Prism checkout. Keep prior packages in `build` and choose fresh destinations for `REBUILD` and `CAPTURES`.

```sh
make prism-v32 prism-v32-validate ROM="$ROM"
make prism-v32-test ROM="$ROM"
python3 -B phase4/build_v32.py "$REBUILD" "$ROM"
python3 -B phase4/test_v32_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD" --jobs 4
```

By default, the last command runs the historical versions too. Append `--history "$V31_CAPTURES"` to verify and reuse the previous V31 suite root while running the new V31 comparisons and V32 cases.

### Screenshot review

> [!WARNING]
> **All 46 blank and five partial frames are flagged for review.** Twenty-one stopped before the first display reply. Eleven reached readiness with the menu suppressed, one shows the restored background and 13 show V32 declining to draw. The five partial frames show painting, redrawing or restoration in progress. See the [index of dark and partial frames with rendered comparisons](replay/v32-display-observations.md). No failure before GUI creation has a screenshot.

| First display reply withheld | Same GUI after the reply |
| --- | --- |
| ![Dark frame waiting for display](replay/v32-cancel-held.png) | ![Display recovered](replay/v32-cancel-shoot.png) |
| **First paint paused** | **First paint returned** |
| ![Partially drawn surface](replay/v32-paint-normal-partial.png) | ![Completed Shoot surface](replay/v32-paint-normal-returned.png) |

The 247 V32-labeled images matched on repeat. Eight are V31 controls. The 196 completed surfaces include retained menus from stalled or failed runs. The checks rejected all 247 wrong-frame substitutions, a missing file and an extra file. The combined V14–V32 report covers 1,452 images. None of these observations establishes physical LCD scanout.

### Camera test checklist

**Hold camera testing.** V8b’s worker marker remains the last physical evidence. No camera or SD operations were performed.

- [x] Render static Shoot in simulation, including startup, active paint and window retirement cases.
- [x] Follow three constructor failures past the first stage post. Distinguish a send error, a missing completion and a successful notification.
- [x] Check V32’s decision to leave the GUI and callbacks with Canon, and repeat normal, abort, busy-media and lost-interrupt cases.
- [x] Verify the local package. Include the screenshot index in both repositories.
- [ ] **Next, check whether an untracked cancellation and replacement can actually overlap on the sender and controller paths.** Compare against stock handling and investigate the missing notification and assertion recovery paths.
- [ ] Resolve missing current events, queue saturation, slot reuse, callback capacity and physical scheduling assumptions.
- [ ] Account for outstanding media writes and a lost completion after submission. Never infer success or resend an ambiguous command.
- [ ] Review startup waits, timing, stack, cache and display lifetime. Define stop conditions and a recovery plan before a limited hardware trial.

Codex assisted with V32 under owner direction, including implementation, testing, screenshots and documentation.

## V31 startup and GUI delivery order

**Camera testing stays on hold.** On the successful startup path the manager was ready in time. Once bound, V31 retained callback ownership through the tested missing, repeated and out-of-order deliveries. A missing current event can still block shutdown. A startup milestone can also arrive after a failed service. See the [checklist](#camera-test-checklist) and [screenshot index](replay/v31-display-observations.md).

### V30 comparison

**Counting stop events does not establish which request produced one.** The V30 comparison produces two records through the registered power subscriber, with cancellation in between. The records occupy different GUI slots but contain identical words. Only the delivery order or omission changes at the receive boundary.

| Modeled delivery | Runs | V30 result |
| --- | ---: | --- |
| [Original then replacement](replay/v31-original-fifo.png) | 16 | The replacement completed on its own event |
| [Original lost](replay/v31-original-lost-old.png) | 16 | The replacement’s only event was discarded |
| [Replacement lost](replay/v31-original-lost-new.png) | 16 | The original was discarded and the replacement still waited |
| [Replacement then original](replay/v31-original-reverse.png) | 16 | The original was credited to the replacement |
| [Original received twice](replay/v31-original-duplicate.png) | 16 | The second copy of the original was credited to the replacement |

| Normal order | Reversed order |
| --- | --- |
| ![V30 control in normal order](replay/v31-original-fifo.png) | ![V30 control after reordering](replay/v31-original-reverse.png) |

The five comparison captures use the V30 package. Each shows retained CPU pixels. The callback number, event address and actual sequencer post establish the difference. Tests varied ARM and Thumb entry, the completion flag, display state and whether the request allocation was reused.

> [!WARNING]
> These results show the effect of an imposed delivery fault. They do not establish that a stock 5DS queue drops or reverses successful posts. No camera or SD operations were performed.

### Track the producer’s GUI record

V31 observes the GUI ring cursor around the normal power subscriber. It labels the matching slot with the issuing request number, leaving Canon’s event bytes alone. Both the main GUI receive and the cooperative display wait look up that label. A later request can complete even if the older record never arrived. The last received number rejects repeats. It cannot assign ownership to a record.

| GUI delivery on V31 | Runs | Result |
| --- | ---: | --- |
| [In order](replay/v31-delivery-fifo.png) or [reversed](replay/v31-delivery-reverse.png) | 32 | One replacement completion on its own record |
| [Old event lost](replay/v31-delivery-lost-old.png) or [current received twice](replay/v31-delivery-duplicate-current.png) | 32 | One replacement completion |
| [Current event lost](replay/v31-delivery-lost-new.png) or [only stale copies](replay/v31-delivery-duplicate.png) | 32 | Zero completions, replacement pending |

| Reversed, current completes | Only stale copies, still pending |
| --- | --- |
| ![Retained menu after current completion](replay/v31-delivery-reverse.png) | ![Retained menu while blocked](replay/v31-delivery-duplicate.png) |

The same menu is visible in both simulator captures because the CPU surface is retained after drawing stops. The assertions check the slot labels, callback number, one window release, pending bit and sequencer queue separately.

> [!WARNING]
> A lost current event still blocks shutdown. A slot previously labeled for a stop cannot safely be reassigned within the boot. A missing, ambiguous or oversized producer span also cannot justify a completion. No retry or fabricated success is introduced.

### What the queue actually preserves

The normal GUI producer reserves one of 1,025 records, writes four words, then posts the pointer. The reservation lock ends before the write and post. The queue test moves the two V31 pointers through separate stock DryOS post and receive calls in a synthetic 1,024-entry queue with no waiting task. It then supplies the actual returned pointers to the GUI. Across 32 runs, both receive paths, both CPU entry modes, ordinary and wrapping indices, the queue preserved successful post order. Reversing the **input posts** deliberately reversed the output. No queue-induced reordering was observed.

| Stock queue at wrap | Deliberately reversed posts |
| --- | --- |
| ![Retained menu after FIFO delivery](replay/v31-kernel-fifo.png) | ![Retained menu after reverse post control](replay/v31-kernel-reverse.png) |

At capacity, the next post returned 13. The GUI producer reserved the last ring slot and reached its assertion at line 0x2b9 before incrementing the GUI count. The harness stopped at that assertion and independently drained the original 1,024 pointers in order. How a camera responds to that assertion remains open.

Inside the cooperative display wait, 48 cases repeated the [FIFO](replay/v31-poll-fifo.png), [reversed](replay/v31-poll-reverse.png), [lost old](replay/v31-poll-lost-old.png), [lost current](replay/v31-poll-lost-new.png), [duplicate old](replay/v31-poll-duplicate.png) and [duplicate current](replay/v31-poll-duplicate-current.png) schedules. Results matched the main GUI path, with zero window releases or further painting in the suspended task. The test stops inside that wait.

### Does startup establish the owner in time?

**Yes on the successful initialization path tested here.** The earlier fixture independently supplied the manager and startup bits. The new replay clears its two seeded handles and enters the stock caller at 0xfe0efc5c with the sequencer already created. The caller selects the constructor with argument **1**. This exercises three additional service calls compared with the older isolated constructor using 0. Actual instructions publish the manager, its task handle and the property state machine before the caller clears bit 0x100 at 0xfe0efcc6.

Stage zero needs both 0x100 and 0x10. Supplying 0x10 [first](replay/v31-factory-first-before.png) or [last](replay/v31-factory-last-before.png) posted stage zero exactly once. Stage one follows its own 0x208 completion. It selected the V31 registration handler, which established ownership before token publication, first list link and first default delivery. The property action table returned to stock. All six orders of 0x80, 0x2000 and 0x100000 held the following stage until the last outstanding bit cleared.

| Registration delivered before first dispatch | Registration delivered during first paint |
| --- | --- |
| ![Stock constructor, first dispatch](replay/v31-factory-first-before.png) | ![Stock constructor, during paint](replay/v31-factory-last-during.png) |

The 48 constructor runs varied both bit orders, the six service permutations, ARM and Thumb entry and both registration schedules. The [other first-paint case](replay/v31-factory-first-during.png) also preserved ownership. Each run checked cancellation, a replacement at the same allocation and delayed delivery of the older stop.

#### Independently scheduled controls

| Construction point | Registration before dispatch | Registration during paint |
| --- | --- | --- |
| Before stage zero | [12 protected](replay/v31-ordering-stage0-before.png) | [12 protected](replay/v31-ordering-stage0-during.png) |
| Immediately before stage one | [12 protected](replay/v31-ordering-stage1-before.png) | [12 protected](replay/v31-ordering-stage1-during.png) |
| After stage one posted the registration | [12 picked up the quiet GUI fallback](replay/v31-ordering-late-before.png) | [12 stale advances](replay/v31-ordering-late-during.png) |

> [!WARNING]
> The final row forces the service handle to be usable before the machine exists. The successful stock constructor did not produce this order. In the last column the first request arrived before fallback binding. The old event advanced its replacement despite the retained menu. This remains a useful negative control. Allocation failure, other startup entries, scheduling, the external 0x10 signal and device services remain outside the successful-path finding.

### Receiving during the post and crossing the ring boundary

The simulator paused the replacement’s producer at the first instruction after a successful queue post and again in a separate run after the GUI count update. While the subscriber still held its pending number, the original GUI task received the replacement, then the simulator resumed the producer. Both schedules preserved the number and completed exactly once.

| One condition per four runs | Checked outcome |
| --- | --- |
| [After post](replay/v31-slot-posted.png) or [after count](replay/v31-slot-counted.png) | The GUI identified the event before the producer returned |
| [Last ring slot](replay/v31-slot-wrap.png) or [64 observed slots](replay/v31-slot-span64.png) | Unique stop identified, replacement completed |
| [Reuse of a tagged slot](replay/v31-slot-reuse.png), [65 observed slots](replay/v31-slot-span65.png) or [two matching stops](replay/v31-slot-ambiguous.png) | No controller callback, replacement remained pending |

| Delivered inside the producer | Same slot as a previous stop |
| --- | --- |
| ![Menu preserved during GUI preemption](replay/v31-slot-posted.png) | ![Menu preserved with ambiguous slot ownership](replay/v31-slot-reuse.png) |

The 28 runs vary ARM and Thumb entry and the display state. The harness moves the cursor to model reuse and injects intervening records to check the scan bound. This assumes a serialized power subscriber, a single GUI consumer and less than a complete 1,025-slot lap during observation. Cursor values alone cannot detect a complete extra lap. The simulated pause checks the resulting execution order. It does not establish where DryOS permits a task switch on hardware.

### Stage zero can still post after a failed service

**The stage-zero post alone cannot establish readiness.** In a separate set of 12 runs, the simulator returned an error at one service at a time. Both CPU entry modes and both 0x10 schedules reached the error log and still posted stage zero when the remaining services were allowed to return. The replay stopped there.

| Failed service | State at the post |
| --- | --- |
| Manager allocation | No manager or property machine |
| Manager task creation | Cleanup requested for the manager, machine absent |
| Manager buffer allocation | Cleanup requested for the task and manager, machine pointer still present |

The last two controls retain the manager pointer at this boundary. Cleanup and subsequent task behavior are modeled. Later registration, recovery and power-off have not been established for these starts.

> [!NOTE]
> No GUI surface exists at this failure boundary. The two screenshots below are **separate successful controls** using the five startup registrations. They show the menu after registration before GUI dispatch or during paint. There is no screenshot of a failed startup.

| Earlier registration | Registration during paint |
| --- | --- |
| ![Successful registration control](replay/v31-stream-before.png) | ![Successful first-paint control](replay/v31-stream-during.png) |

### Package and repeatability

The local package is `platform/5DS.114/build/prism-v31/5DS-114-v31-static-menu.BIN` in the Magic Lantern repository. The ignored directory contains eight files. The package is 248,672 bytes and the core is 244,864 bytes. Package SHA-256 is `115f5dcce0eca6e9d5b0e929aeff614579c05085d92b32e285772aee91f363f8`.

All eight files matched across four offline builds, including a rebuild from a Git archive. The verifier rejected a damaged copy of each file. Neither private ROM data nor build products are included in the commits.

The new test groups covered **336 V31 schedules and 80 V30 comparisons**. The V31 total includes 144 GUI delivery schedules, 32 queue schedules, 28 slot schedules, 72 independently ordered starts, 48 successful constructor schedules and 12 service failures. The full-queue assertion was checked separately. Some cases deliberately reproduce a stalled or untracked request. A passing test means that the recorded outcome matched the expectation.

Run from `platform/5DS.114` in the Magic Lantern tree. Set `ROM` to the private 1.1.4 ROM1 file and `PRISM_TREE` to the Prism checkout. Use the local Arm GNU 13.3, Ghidra 12.2 and Python environment with Unicorn. Choose new output paths for `REBUILD` and `CAPTURES`.

```sh
make prism-v31 prism-v31-validate ROM="$ROM"
make prism-v31-test ROM="$ROM"
python3 -B phase4/build_v31.py "$REBUILD" "$ROM"
python3 -B phase4/test_v31_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD" --jobs 4
```

The default suite reruns the historical packages in `build/prism-v14` through `build/prism-v30`. For a shorter run, append `--history "$V30_CAPTURES"` with the previous V30 suite root. This checks all 986 historical filenames and image bytes against the replay directory and still runs the V30 fault comparisons and the V31 package. For this review the current groups ran separately, including the inherited V31 replays. The 986 historical captures were revalidated from the V30 run. The combined runner was checked using those saved results.

### Screenshot review

> [!WARNING]
> **Every black or partial frame is an anomaly to review.** Of the 219 V31-labeled captures, 21 stopped before the first display reply, 11 reached readiness with the menu suppressed and one shows the restored dark background after dismissal. Five more stopped during painting, redraw or restoration. The [display index](replay/v31-display-observations.md) pairs each with a rendered comparison and explains the stopping point. An unexplained blank fails verification.

| Display reply withheld | Same GUI after the reply |
| --- | --- |
| ![Dark frame while the display reply is pending](replay/v31-cancel-held.png) | ![Menu after the display reply](replay/v31-cancel-shoot.png) |
| **First paint interrupted** | **After returning from paint** |
| ![Halfway through paint](replay/v31-paint-normal-partial.png) | ![Finished CPU frame](replay/v31-paint-normal-returned.png) |

All 219 captures matched on repeat. Five are V30 controls. The 181 completed surfaces include retained menus from blocked runs. Changing any image to the wrong frame class, removing one or adding an extra file failed the checks. The combined V14–V31 index covers 1,205 captures, including 341 dark and 40 partial observations. These are simulator CPU surfaces. Physical LCD presentation and power-off are unverified.

### Camera test checklist

**Hold camera testing.** V8b’s worker marker remains the last evidence from the camera. No camera or SD operations were performed.

- [x] Render static Shoot offline in both entry modes and replay shutdown during paint and window retirement.
- [x] Trace successful manager construction, startup ordering and the first registered callback. Check the original GUI queue, duplicate, lost and reordered deliveries and two interruptions during publication.
- [x] Rebuild the versioned package and verify the captures, including every incomplete frame.
- [ ] **Next, follow the three failed starts beyond stage zero.** Determine whether registration or shutdown can proceed with missing or partially released state. Check alternate startup paths and failed binding.
- [ ] Address missing current events, queue saturation, slot reuse and the 32-outstanding-callback limit. Verify task switching and the bounds on producer activity.
- [ ] Resolve missing transfer completion, sender timing and media writes in progress. Never infer success or resend a command with an ambiguous outcome.
- [ ] Review startup waits, stack margins, display lifetime and cache visibility. Define stop conditions and a recovery plan before any limited hardware trial.

Codex assisted with the V31 implementation, tests, captures and documentation under owner direction.

## V30 ownership at registration

### When the subscriber first runs

**The first property can reach the subscriber before the remaining five links exist.** Waiting for a completed list and an ordinary GUI event leaves an interval with no request tracking.

The V30 comparison uses the V29 binary. It constructs the property state machine with the stock 1.1.4 constructor, then dispatches the six-key registration produced by startup through its actual type 3 entry. Canon installs the token header and calls the token publisher before linking the first node. With the two stock power owner defaults present, the callbacks ran after the first and third links. The serial request, cancellation and replacement followed registration without another ordinary GUI event.

| Old event in the GUI queue | Old callback at the controller |
| --- | --- |
| ![V29 comparison after delayed GUI delivery](replay/v30-original-gui.png) | ![V29 comparison after delayed controller delivery](replay/v30-original-controller.png) |

In 16 V29 control schedules the old notification advanced the replacement. The tests varied entry mode, display state, first flag and cancellation point. The identical images are simulator captures of retained CPU pixels. Sequence state and the pending GUI event establish which callback advanced the request.

The replay supplies the heap, task order and service responses. No camera or SD operations were performed.

### Establishing ownership before the first link

V30 retains the ML pre-init and requires an empty dispatch slot, a new local hook and the original six startup entries. A one-time stage callback restores the original entry on arrival. If the property state machine matches the expected layout, the callback selects a private copy of the 28 action pairs with just the registration handler changed. It then calls the original startup stage. File setup and message order remain under Canon control.

Only the expected manager, 40-byte registration, original callbacks, zero argument and exact six keys qualify. The handler restores the original action table before passing that packet to Canon. The token callback installs tracking on the freshly initialized header and calls Canon’s token publisher before the manager starts linking. No additional subscription or power command is created. An unrecognized startup layout leaves the V29 GUI fallback in place.

The new replay retains the initialized startup table through ML pre-init and uses a simulated heap allocation for the registration packet. The prior low scratch allocation remains the default in older tests. The harness checks the actual stage and manager dispatch, unchanged action pairs, both table restorations and the subscriber in place at token publication. In this schedule registration happens during the first paint, after the quiet GUI opportunity that V29 needed.

| Prior notification | Same request storage | Different request storage |
| --- | --- | --- |
| Still queued at the GUI | ![Queued with reuse](replay/v30-early-owner-queued-reuse.png) | ![Queued without reuse](replay/v30-early-owner-queued-fresh.png) |
| Awaiting the controller | ![Controller with reuse](replay/v30-early-owner-controller-reuse.png) | ![Controller without reuse](replay/v30-early-owner-controller-fresh.png) |

Both orders kept the replacement at its own wait in the capture runs. A visible CPU frame cannot distinguish the two outcomes. The tests check the queue and the active request number directly.

### Replacement and first-value results

**All 256 replacements in the modeled registration path waited for their own callback.** Each of the four delivery orders ran 64 times. The tests varied ARM or Thumb startup, idle or busy display, reuse of the old allocation, and the three completion flags independently. Each run checked one window release and one post from the replacement.

| Both callbacks pending | Same storage | Separate storage |
| --- | --- | --- |
| Old callback first | ![Old first, reused](replay/v30-early-owner-both-reuse.png) | ![Old first, separate](replay/v30-early-owner-both-fresh.png) |
| Replacement callback first | ![New first, reused](replay/v30-early-owner-reverse-reuse.png) | ![New first, separate](replay/v30-early-owner-reverse-fresh.png) |

A separate test made the first property value itself a shutdown. It supplied a synthetic four-byte zero value instead of the two ordinary owner defaults. A request present [before registration](replay/v30-publication-before.png) ran from the registration handler. Arrivals at [token publication](replay/v30-publication-token.png), [before linking](replay/v30-publication-link.png), [after linking](replay/v30-publication-linked.png) or [after registration](replay/v30-publication-after.png) were consumed in order by the single simulated manager.

- In 20 first-paint runs, the first request received number one, released the window once and posted once.
- In 60 earlier runs, normal and abort shutdown used Canon’s direct path at each of three display waits. The wrapper was present, but there was no queued GUI callback to own. No stray number remained for a future GUI request. These tests model media completion and a separate execute input.

> [!WARNING]
> **Two dark frames are flagged here.** Both runs held the first display reply and shut down before Shoot could paint. The rendered comparison is a separate first-paint run. A dark surface at a completed paint would fail verification.

| Normal before display | Abort before display | First-paint control |
| --- | --- | --- |
| ![Dark before normal shutdown](replay/v30-publication-direct-normal.png) | ![Dark before abort](replay/v30-publication-direct-abort.png) | ![Shoot with registration during painting](replay/v30-publication-before.png) |

### If the manager runs before the registration call returns

The manager can be scheduled in the simulation as soon as startup has posted the packet. The test saves the startup stack and CPU state at either of two boundaries, runs the manager using separate task state, then resumes startup through its original wait. The startup success flag was still clear when the subscriber took ownership. It became set only after the original producer resumed.

Across 20 normal request runs the active token was present before the GUI queue existed. Canon’s direct callback posted once. No GUI request number remained. Four quiet controls also consumed the registration before the producer returned. All four continued to Shoot, with no second registration.

| Immediately after the post | Just before setting the success flag |
| --- | --- |
| ![Quiet startup after manager ran immediately](replay/v30-inline-post.png) | ![Quiet startup after manager ran near return](replay/v30-inline-return.png) |

> [!NOTE]
> These images are from the quiet controls. The 20 request runs stop at the next startup wait before any display surface is allocated. There is no screenshot from that interval. The schedule is supplied by the test and does not establish physical task priorities or media safety.

### Registration checks

The 36 checks covered both entry modes. The manager had to match its original type word, parent, dispatch routine, action limit, state count and state. Changing any of those left the original action table in place. Changing the size, subscriber argument or one of the six keys passed the packet through to Canon without claiming its token. An unmatched packet leaves the temporary table waiting for the intended registration. The manager can also reclaim its own table first. A pending shutdown prevented the new callback from taking ownership.

| Matching registration | Token allocation failed | Manager restored its table first | Different action limit |
| --- | --- | --- | --- |
| ![Matched](replay/v30-admission-valid.png) | ![No token](replay/v30-admission-allocation.png) | ![Table ownership changed](replay/v30-admission-raced.png) | ![Different machine shape](replay/v30-admission-limit.png) |

These captures preserve the existing menu. No further shutdown was inferred from those pixels. Missing publication, another owner or a different dispatcher can leave the original registration in use. The existing late GUI check may still bind on a subsequent quiet event.

### Kernel post, media and transfer

With publication active, 128 normal runs covered the original request and three replacement orders, both display states, both entry modes and either a waiting receiver or a buffered post. They used the actual DryOS post and dispatch hold with modeled task switching.

| Outcome after the accepted callback | Runs | Commands |
| --- | ---: | ---: |
| [No execute input](replay/v30-early-post-silent.png) | 32 | 0 |
| [Media still busy](replay/v30-early-post-busy.png) | 32 | 0 |
| [Media released and transfer completed](replay/v30-early-post-execute.png) | 32 | 1 each |
| [Transfer interrupt lost](replay/v30-early-post-lost.png) | 32 | 1 each, no retry |

Eight more runs retained the stock abort object and released the window once. They issued no normal request number.

| Abort completed | Abort at lost-interrupt assertion |
| --- | --- |
| ![Abort with transfer completion](replay/v30-early-abort-done.png) | ![Abort at the assertion](replay/v30-early-abort-lost.png) |

> [!WARNING]
> All 36 lost-interrupt cases reproduced the existing assertion after submission, including four abort cases. Never infer success from unchanged pixels or repeat an ambiguous command. Media completion, interrupts and execute timing are simulated. Physical shutdown remains unverified.

### Returning to the original property dispatcher

In 64 additional cases the test passed each serial receive and any cancellation acknowledgement through the original property state machine after the registration table had been restored. The original dispatcher consumed request, cancel and replacement in order. With acknowledgements enabled it also received the token and property between cancellation and replacement. Both entry modes, both allocation choices and all four delivery orders were included.

| Registration completed | Original queued at GUI | Replacement callback first |
| --- | --- | --- |
| Before GUI startup | ![Registered before GUI](replay/v30-routed-before-queued.png) | ![Before GUI, new reply first](replay/v30-routed-before-reverse.png) |
| During the first paint | ![Registered during paint](replay/v30-routed-during-queued.png) | ![During paint, new reply first](replay/v30-routed-during-reverse.png) |

Every replacement waited for its own callback. The original table remained selected. The replay schedules manager consumption of the posted messages. That distinction matters when interpreting how soon the physical sender can issue the next request.

### Reproducing the offline checks

From `platform/5DS.114`, point `ROM` to the private 1.1.4 ROM1 file and `PRISM_TREE` to Prism. Use Arm GNU 13.3, Ghidra 12.2, Python and Unicorn. Keep the previous V14–V29 packages in `build` for the historical comparisons. Use fresh paths for the independent rebuild and captures.

```sh
make prism-v30 prism-v30-validate ROM="$ROM"
make prism-v30-test ROM="$ROM"
python3 -B phase4/build_v30.py "$REBUILD" "$ROM"
python3 -B phase4/test_v30_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD" --jobs 4
```

The combined runner checks the package and the earlier versions, then the V30 baseline and eight follow-up scripts. The registration-order control uses the V29 binary. Older fixtures omit the early manager or call individual handlers directly. Their expected pre-binding outcomes remain useful controls. Review the `LIMIT` lines, including the known lost-interrupt assertion.

### Package and startup controls

The complete eight-file package in `platform/5DS.114/build/prism-v30/` matched across four builds. One build used the ML source archived from `67e99c005`. The 248,224-byte `5DS-114-v30-static-menu.BIN` has SHA-256 `a30fd238544decac75d95ba693ab642cdd2e1df3fdba9e4d05be38cfa2be844d`. The verifier rejected an individual change to each package file in a disposable copy.

| ARM startup | Thumb startup |
| --- | --- |
| ![ARM entry to Shoot](replay/v30-startup-arm.png) | ![Thumb entry to Shoot](replay/v30-startup-thumb.png) |

> [!WARNING]
> **A boot to Shoot does not prove ownership was installed.** In the inherited serial controls the startup manager is omitted and a handler is called directly. The earlier notification still advanced the replacement in 32 of those schedules. The other 16 waited when the first reply was already processed. These distinguish a missing registration path from the V30 runs that actually use the manager. Whether the physical camera meets the same startup conditions remains open.

### Adjacent registrations

The startup producer queued five registration packets with 11, 37, 4, 6 and 1 keys respectively. The six-key power registration was fourth. In 64 more runs the same state machine processed the packets in that order, either before GUI startup or during the first paint.

The first three registrations retained their own handlers, arguments, nodes and tokens. The fourth selected the tracked power subscriber and restored the original table. The fifth passed through that original table. The test checks both directions of the circular lists, including shared non-power keys. It uses modeled lookups, values and callback returns for those unrelated clients. Their wider behavior remains untested.

| Five packets before GUI startup | Five packets during first paint |
| --- | --- |
| ![Complete stream before startup](replay/v30-stream-before.png) | ![Complete stream during paint](replay/v30-stream-during.png) |

The serial replacement checks then reused the original request storage. Both completion flags, both display states, ARM and Thumb entry and all four callback orders retained the correct owner.

### Screenshot review

[Display observations](replay/v30-display-observations.md) indexes all 185 V30 captures. Two `v30-original-*` images use the V29 comparison build. The other 183 use V30. The 35 new images accompany the eight follow-up scripts. The remaining 150 repeat earlier controls under the new application. Four builds matched and all 185 repeated captures matched byte for byte. The checks rejected individual wrong substitutions for all 185 files, one missing file and one extra file.

> [!WARNING]
> **Every blank frame is flagged for review.** In V30, 21 captures stopped before the first display reply. Eleven reached readiness with the menu blocked. One shows the restored dark background after dismissal. Five partial frames stopped during a draw or restoration. The 147 finished Shoot surfaces are CPU observations. A blank where the menu should have finished fails verification.

| Display reply withheld | Same GUI after the reply |
| --- | --- |
| ![Canceled before the reply, dark frame](replay/v30-cancel-held.png) | ![Shoot after the late reply](replay/v30-cancel-shoot.png) |
| **Halfway through the first draw** | **After the callback returned** |
| ![The unfinished lower half is dark](replay/v30-paint-normal-partial.png) | ![Complete surface at return](replay/v30-paint-normal-returned.png) |

### Camera test checklist

**Hold camera testing.** V8b’s worker marker remains the last evidence from the body. No camera or SD operations were performed.

- [x] Reach the static Shoot menu from ARM and Thumb startup in simulation. Repeat shutdown during painting and window retirement.
- [x] Establish ownership before the first property link on the modeled startup path. Check first-value delivery, direct replies before GUI creation and the order of the five registrations.
- [x] Keep the replacement waiting for its own callback in all 256 early replacement runs. Check the restored dispatcher, transfer, media and abort paths.
- [x] Run 660 new V30 cases and 16 V29 comparisons. Verify the package, screens and documented exceptions.
- [ ] **First priority** — confirm the real startup sequence uses this manager and that tracking starts before the first possible request. Check missing and reordered GUI records, task preemption and the 32-slot limit. A missing registration can still leave the original behavior in place.
- [ ] Resolve ambiguous completion after submission, account for pending media writes and verify the sender’s execute timing. Never infer completion or retry an ambiguous transfer.
- [ ] Review startup hangs, stack and timing margins, cache visibility and display lifetime. Define the scope, stop conditions and recovery steps for a limited trial. Physical LCD scanout and safe power-off still require direct evidence.

Codex assisted with the V30 implementation, tests, captures and documentation under owner direction.

## V29 ownership of normal shutdown callbacks

### V28 comparison before the change

**The original GUI event and the replacement can contain the same four words.** The normal notification also carries a shared callback object. A delayed callback consults the current request when it runs. It can therefore clear the replacement’s wait even if that replacement still has its own GUI event queued.

The V29 comparison registers the real 1.1.4 subscriber before the GUI processes its initialization event. It runs the V28 package with a request, cancellation and replacement through the serial handlers. In all 16 schedules, the older notification advanced the replacement. The replacement’s GUI event was still queued. The tests varied ARM and Thumb entry, display state, completion flag and which side of GUI delivery received the cancellation.

| Cancellation before GUI delivery | Cancellation after delivery, before callback |
| --- | --- |
| ![V28 control with the original GUI event queued](replay/v29-control-gui.png) | ![V28 control with the original callback pending](replay/v29-control-controller.png) |

These two V29 control captures come from the **V28 binary**. They show preserved CPU pixels. The sequence and queue checks establish callback ownership. Neither screenshot demonstrates physical shutdown or LCD output.

### Ownership in the V29 build

The normal power subscriber now has a V29 wrapper when the GUI finds a complete registration at a quiet point. It checks the firmware-specific token, original callback, list nodes and idle state before changing that RAM callback. It forwards the original property to Canon, including cancellations. There are no changes to the ROM image or the on-disk Canon firmware.

- A new normal request gets a nonzero number before Canon produces the GUI stop. Cancellation retires the number before Canon releases its request. Duplicate requests while a sequence is active cannot issue another number.
- The GUI consumes stop numbers in queue order. The old event still allows the window to be released once. Only a current event can forward a separate callback record to the controller.
- The controller verifies the number again after taking a task dispatch hold. It consumes the number before the original notification. The original completion bit remains `0x8000`. No application code fabricates a power command or a transport acknowledgement.
- The controller holds an independent copy of each outstanding callback. Pool exhaustion or counter wrap stops further forwarding. This favors preventing a wrong completion and can stall shutdown. The 32-record limit and FIFO assumption need explicit review.

| Cancellation point | Same request allocation reused | Different request allocation |
| --- | --- | --- |
| Before GUI delivery | ![Old queued event dropped on reuse](replay/v29-owner-queued-reuse.png) | ![Old queued event dropped on new allocation](replay/v29-owner-queued-fresh.png) |
| After GUI delivery | ![Old controller callback rejected on reuse](replay/v29-owner-controller-reuse.png) | ![Old controller callback rejected on new allocation](replay/v29-owner-controller-fresh.png) |

The tests require the replacement to remain at its GUI wait until its own controller callback. The menu pixels are the preserved CPU image after window release. The unchanged image does not show which callback won.

**Deployment limit.** This is experimental offline integration. The subscription must be valid before the first managed request. A missing or late registration can leave the original path in place. The V28 controls intentionally exercise that path as well. No camera or SD operations were performed.

### Replacement matrix

**All 256 managed replacements remained blocked until their own controller callback.** The first and replacement flags and the cancellation flag varied independently. Each order covered both entry modes and both display states. Half the runs reused the original request allocation, task ID and queue handle. A queued controller record retained its own number while the new record waited.

| Order tested | Runs | Observed effect |
| --- | ---: | --- |
| Old event still in GUI queue | 64 | Old event retired without a controller completion |
| Old callback before the next GUI event | 64 | No stage was posted for the old callback |
| Both delivered, old callback first | 64 | Only the replacement callback posted stage zero |
| Both delivered, new callback first | 64 | The delayed old callback left that single post intact |

| Controller completion order | Reused allocation | Different allocation |
| --- | --- | --- |
| Original first | ![Old callback runs first after reuse](replay/v29-owner-both-reuse.png) | ![Old callback runs first with separate allocations](replay/v29-owner-both-fresh.png) |
| Replacement first | ![Old callback arrives last after reuse](replay/v29-owner-reverse-reuse.png) | ![Old callback arrives last with separate allocations](replay/v29-owner-reverse-fresh.png) |

Every run released the window once. These tests stop at stage zero. The task post is modeled at the service boundary in this matrix. A final power transfer would be premature here.

Four builds matched across all eight files, including a rebuild from the committed ML source at `2e2a393fa`. The 247,072-byte `5DS-114-v29-static-menu.BIN` has SHA-256 `8056da6f4e795a9881925fd0552fb052814ef18e621a759ec620881629466b98`. The complete local package is in `build/prism-v29`.

### From callback to task post

An additional 64 runs followed the accepted callback into the stock DryOS post. The simulator supplied the queue and task records. The actual task dispatch hold, post, and release ran in Unicorn. A waiting higher-priority task became eligible to switch only at release. The stack swap was modeled. With no waiting receiver, the queue held exactly one word. In both cases the task replay continued with that word.

Each row covers 16 runs across ordinary shutdown, three replacement schedules, both entry modes and both queue conditions. The replacement controls reuse the original request allocation. These tests use incoming completion bytes of zero.

| Stop condition | Ordinary request | Delayed old callback last | Observed power submissions |
| --- | --- | --- | --- |
| No execute input | [Waiting](replay/v29-post-normal-silent.png) | [Waiting](replay/v29-post-reverse-silent.png) | 0 |
| Execute, media busy | [Media hold](replay/v29-post-normal-busy.png) | [Media hold](replay/v29-post-reverse-busy.png) | 0 |
| Execute, media released | [Completed](replay/v29-post-normal-execute.png) | [Completed](replay/v29-post-reverse-execute.png) | 1 per run |
| Execute, transfer interrupt lost | [Assertion](replay/v29-post-normal-lost.png) | [Assertion](replay/v29-post-reverse-lost.png) | 1 per run, no retry |

| Ordinary execute after media release | Execute after a delayed old callback |
| --- | --- |
| ![Completed normal replay](replay/v29-post-normal-execute.png) | ![Completed replacement replay](replay/v29-post-reverse-execute.png) |

> [!WARNING]
> A lost interrupt after submission still reaches Canon’s assertion. The CPU surface can look identical in the successful and failed replays. Neither outcome verifies physical power-off.

### Registration, cancellation and capacity

In 28 boundary runs, the tests delayed registration, withheld the last subscriber list link, canceled without replacing, repeated a callback number, kept multiple controller records pending, filled all 32 slots and forced the request counter to its maximum. The active subscriber remained untouched when its list was incomplete. In both late-registration cases, a later ordinary event gave the GUI a quiet point to bind before the first request. The replacement then passed the reverse callback test.

| Late registration followed by a quiet event | Incomplete list, completed before the next event |
| --- | --- |
| ![Late registration before the first managed request](replay/v29-limit-late.png) | ![Incomplete subscriber left alone until the next dispatch](replay/v29-limit-incomplete.png) |

The [canceled callback](replay/v29-limit-cancel.png) and [repeated number](replay/v29-limit-duplicate.png) made no additional posts. With [31 earlier replies outstanding](replay/v29-limit-missing.png), the 32nd callback advanced its own request. Releasing all earlier replies afterward left the result unchanged.

> [!WARNING]
> **Two tests deliberately stall.** The [33rd simultaneous reply](replay/v29-limit-full.png) could not acquire a controller slot. At [counter exhaustion](replay/v29-limit-overflow.png) the next stop received no number. Both retained the wait and made no post. These limits protect identity but do not guarantee progress. A request before binding still lacks a tracked identity.

Eight additional abort replays ran with the V29 wrapper active. They retained the original abort object, created no normal stop number and released the window once. Each submitted one command. Four completed with a transfer interrupt and four reproduced the existing assertion without it.

| Abort with completion | Abort with lost interrupt |
| --- | --- |
| ![Abort retained its own controller record](replay/v29-bound-abort-done.png) | ![Same pixels at the missing-interrupt assertion](replay/v29-bound-abort-lost.png) |

### Display wait with an outstanding backlog

Eight more runs entered the GUI’s ordinary key dispatch after binding. The fixture paused at the key handler, modeled a busy ring, and called the compiled wait with the stock return address. It checked the 50 ms kernel interval and supplied a timeout and a queue result. In four runs cancellation overtook the queued GUI record. In four it overtook a controller reply. Both ARM and Thumb starts and both first-request flags were covered.

| Old GUI record still queued | Old controller callback outstanding |
| --- | --- |
| ![Queued stop during a display timeout](replay/v29-wait-owner-queued.png) | ![Controller reply during a display timeout](replay/v29-wait-owner-controller.png) |

Both orders left the replacement waiting for its own reply. Only that reply posted once. The display timeout, active window and queue bytes remained intact. These observations stop inside the wait. They leave display recovery, later retirement and physical shutdown unverified.

### Offline checks and reproduction

The V29 tests add 364 runs on the new build and 16 on the original V28 comparison. The 364 include 256 replacement orders, 64 post and transfer runs, 28 registration and capacity checks, eight abort controls and eight timeout cases. Some deliberately reproduce a stall or an assertion. A passing check means the recorded behavior matched its expectation.

**The early registration gap is observable.** The inherited serial tests install the subscriber after the GUI’s quiet point. Under V29 the previous notification advanced the replacement in all 16 early and all 16 already-delivered cases. In another 16 cases the replacement still waited when the earlier notification had already been processed. Those registrations never entered the protected path before the request. All 256 replacements with tracking active waited for their own callback. Sender behavior on a physical 5DS remains unknown.

| ARM startup | Thumb startup |
| --- | --- |
| ![V29 ARM startup](replay/v29-startup-arm.png) | ![V29 Thumb startup](replay/v29-startup-thumb.png) |

From `platform/5DS.114`, set `ROM` to the local 1.1.4 ROM1 file and `PRISM_TREE` to the Prism checkout. Keep the V14–V28 packages in `build`. Use fresh directories for `REBUILD` and `CAPTURES`. Builds used Arm GNU 13.3 and Ghidra 12.2. Replays used Python and Unicorn.

```sh
make prism-v29 prism-v29-validate ROM="$ROM"
make prism-v29-test ROM="$ROM"
python3 -B phase4/build_v29.py "$REBUILD" "$ROM"
python3 -B phase4/test_v29_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD" --jobs 4
```

The last command includes the V28 comparison and runs the historical suite before V29. Use `--jobs 1` to reduce memory use in the historical group. This review ran those groups separately and verified the combined results. Each of the eight package files was changed individually in a temporary copy and the verifier rejected each change. The screenshot checks rejected all 152 incorrect image substitutions, one missing filename and one extra filename. Review the `LIMIT` lines for behavior still outside the tests.

### Display observations

The [screenshot index](replay/v29-display-observations.md) covers the 152 V29 captures and the earlier blank and partial observations. All 801 images across V14–V29 matched a separate capture set byte for byte. Two V29 comparison screenshots use the V28 binary. The other 150 use V29.

> [!WARNING]
> **Every blank frame needs an explanation.** Of the 152 V29 images, 19 stop before the first display reply, 11 reach readiness with the menu blocked, and one shows the restored dark background. Five more pause during painting. The remaining 116 show a complete Shoot surface. A blank where Shoot should be visible fails the test. None of these CPU captures establish physical LCD output.

| Canceled before the first display reply | Same GUI after the reply |
| --- | --- |
| ![Anomalous dark frame before the reply](replay/v29-cancel-held.png) | ![Complete menu after the reply](replay/v29-cancel-shoot.png) |
| **Halfway through painting** | **After the paint callback returns** |
| ![The lower half has yet to be drawn](replay/v29-paint-normal-partial.png) | ![Completed surface before window release](replay/v29-paint-normal-returned.png) |

### Camera test checklist

**Hold camera testing.** V8b’s worker marker remains the last camera evidence. No V29 camera or SD operations were performed.

- [x] Reach Shoot offline from ARM and Thumb startup. Repeat the draw, shutdown and window retirement controls.
- [x] Keep a replacement waiting for its own callback in all 256 tracked cases, including reused request storage and either callback order. Check the stalled display and abort paths separately.
- [x] Compare four builds, preserve all eight files locally and verify the screenshots and their explanations.
- [ ] **First priority** — establish tracking before the earliest possible normal shutdown. Test registration during a live dispatch, verify the FIFO assumption and account for missing records and the 32-slot limit without discarding a legitimate shutdown.
- [ ] Resolve ambiguous transfer completion and outstanding media writes. Recheck actual peer flags and execute timing. Never assume success or resend an ambiguous command.
- [ ] Review early hangs, preemption, stack margin, cache visibility and display lifetime. Define a limited trial with stop conditions and recovery steps before assessing LCD scanout and physical power-off on the camera.

## V28 shutdown timing on the peer link

### What the available evidence shows

**There is no observed 5DS 1.1.4 shutdown exchange in the local camera captures or logs.** The owner’s ROM1 gives us the receiving code used by the simulator. The available rescue log and camera configuration files do not give us the other processor’s decision or its timeline. A property value accepted by the receiver cannot establish when the sender will issue it.

The local [QEMU-EOS power-down handler](https://github.com/reticulatedpines/qemu-eos/blob/4b667a1d3c08ab7a55835d15ddbd884fa754946d/hw/eos/mpu.c#L1016-L1031) supplies a normal request ending in zero. Its [shutdown rule](https://github.com/reticulatedpines/qemu-eos/blob/4b667a1d3c08ab7a55835d15ddbd884fa754946d/hw/eos/mpu_spells/Shutdown.h) comes from the 5D3. It treats the state 2 reply as emulator shutdown. That rule supplies no early cancel and replacement, and cannot establish a 5DS interlock. The separate abort input uses a different property.

| Early replacement supplied by the test | Replacement supplied after state 2 was queued |
| --- | --- |
| ![Shoot after the preceding GUI event advanced the replacement](replay/v28-sender-cancel-000.png) | ![Shoot after the replacement waited for its own event](replay/v28-after-change-cancel-0.png) |

Both captures preserve the same CPU pixels. The traces distinguish the order. Both use a final byte of zero, so they isolate timing from the effect of the property completion flag. Neither image establishes LCD scanout.

The V28 application matches V27 apart from its version labels. Four offline builds matched across all eight files, including a rebuild of ML commit `e65d5e3ca`. The 245,600-byte `5DS-114-v28-static-menu.BIN` has SHA-256 `d719d4ec3a6d0fcc76c1692e1acbf63fc171eacca61b787525d5a5e2f089071c`. The complete package stays in the ignored `build/prism-v28` directory.

### Can the local link accept another request that soon?

**Yes, under the supplied signal conditions.** V27 began at the two-byte receiver. V28 starts at the request interrupt (`MREQ_ISR`) and passes each received word through the serial interrupt (`SIO3_ISR`). Both handler pointers and names are checked against the 1.1.4 initialization data. The input pins, register values, completion interrupts and task schedule are simulated. The test leaves both local output queues empty at the start.

- At the inactive request level, the handler started no transfer. With the request level active, the handler started a transfer with a zero output word. Each of the next two words also required a simulated transfer completion.
- Once the six-byte message was complete, the receiver stopped requesting words if no further request had arrived. The active level by itself produced no fourth word.
- If the next request interrupt arrived while the previous final word was busy, the handler recorded it. On completion the serial handler consumed the pending request and started the next transfer before returning. It did not wait for a GUI reply. This can start a transfer, but the other side must still supply the next words.

Across 32 runs, the test supplied request, cancel and replacement in order. Sixteen used separate requests and 16 used the pending request path. Both entry modes, two display states, two GUI delivery points and both completion flags were covered. All 32 advanced the replacement on the old notification with the new GUI event still queued. No property response was queued or final power command issued by this stop.

| Completion byte | Separate requests | Request during the previous final word |
| --- | --- | --- |
| 0 | ![Separate requests with no completion due](replay/v28-link-separate-0.png) | ![Pending requests with no completion due](replay/v28-link-pending-0.png) |
| 1 | ![Separate requests with a completion due](replay/v28-link-separate-1.png) | ![Pending requests with a completion due](replay/v28-link-pending-1.png) |

The zero output words clock the incoming data. They are distinct from a property acknowledgement or state change. The identical CPU frames cannot distinguish these cases. This covers the receiving half of the link only. The test does not identify the other chip or establish its policy.

### Which reply could the other processor see?

V28 ran 80 more schedules with a simulated sender that waits for a complete outgoing transfer. The test checks the words written to the serial output register and waits for the transmit slot to retire. It supplies the intervening completion interrupts and zero return data. A queued message alone never releases the waiting sender.

**Waiting for a reply to cancellation does not always prevent overlap.** A request ending in 0 followed by a cancellation ending in 1 produced an acknowledgement while the old GUI notification was still pending. The test waited for all four acknowledgement words before supplying a replacement. In 16 of 16 such runs, the old notification advanced the replacement. A sender that waited for a reply to the *original* request before cancelling avoided that ordering in 16 of 16 runs.

| What the modeled sender waited for | Input endings | Runs | Serial output and next event |
| --- | --- | ---: | --- |
| Original reply | [0](replay/v28-peer-normal-0.png) | 8 | Three words carrying state 2. The replacement waited for its own GUI event. |
| Original reply | [1](replay/v28-peer-normal-1.png) | 8 | Four acknowledgement words. The replacement waited for its own event. |
| Cancellation reply | [0, 0](replay/v28-peer-cancel-00.png) | 16 | No reply at this stop. No replacement supplied. |
| Cancellation reply | [0, 1](replay/v28-peer-cancel-01.png) | 16 | Four acknowledgement words. The old event advanced the replacement. |
| Cancellation reply | [1, 0](replay/v28-peer-cancel-10.png) or [1, 1](replay/v28-peer-cancel-11.png) | 32 | No reply at this stop. No replacement supplied. |

| Original reply before cancellation | Cancellation reply before replacement |
| --- | --- |
| ![Preserved Shoot while the replacement waits](replay/v28-peer-normal-0.png) | ![Preserved Shoot after the earlier callback advances the replacement](replay/v28-peer-cancel-01.png) |

The two acknowledgements have the same contents in these runs. The sender would need the surrounding sequence to distinguish them. A silent result covers only the observation interval. None of the 80 schedules submitted a final power command. The simulator cannot tell us which waiting rule or completion flags the real sender uses.

### What a recording would have to distinguish

The first nine serial word pairs were identical under three different GUI schedules in each of 16 comparisons. The test checked both reads of every input word and each outgoing data register write. It supplied a normal request, a cancellation ending in 0 and a replacement. The local output data words were all zero over that interval. Timing and separate signal lines were outside this comparison.

| Original request when cancellation begins | Runs | Result |
| --- | ---: | --- |
| [GUI event still queued](replay/v28-words-early-0.png) or [queued with completion requested](replay/v28-words-early-1.png) | 16 | The old event advanced the replacement. |
| [GUI event delivered](replay/v28-words-delivered-0.png) or [delivered with completion requested](replay/v28-words-delivered-1.png), callback still due | 16 | The old event advanced the replacement. |
| [State 2 queued](replay/v28-words-queued-0.png) or [acknowledgement queued](replay/v28-words-queued-1.png), awaiting output clocks | 16 | The replacement waited for its own event. |

| Original GUI event pending | Original state change queued locally |
| --- | --- |
| ![Old event advances replacement](replay/v28-words-early-0.png) | ![Replacement waits with the same words on the serial link](replay/v28-words-queued-0.png) |

A recording of those three incoming messages before the first outgoing reply would establish that the peer sent them without waiting for that reply. **The message order alone would not establish which request the GUI callback advanced.** That requires a time correlation with the controller callback or equivalent evidence of the local request state. These 48 runs test the distinction without assuming the peer’s policy.

### Camera test checklist

- [x] Reach Shoot from both startup modes in simulation. Recheck shutdown during a draw and single release of the menu window.
- [x] Exercise 160 additional schedules through the local serial handlers. Distinguish the original reply from the cancellation reply, and the callback time from the observed data words.
- [x] Compare the V28 application against V27 and verify the bundle. Each of the seven V22–V28 package checks rejected changes to all eight files individually.
- [ ] Identify the 5DS sender’s actual flags and waiting rule. If cancellation can precede the original reply, correlate it with the local callback or handle that ordering safely without losing a valid shutdown.
- [ ] Resolve the lost transfer interrupt after submission and account for outstanding media writes. Never infer completion or retry an ambiguous transfer.
- [ ] Review startup stalls, preemption and display memory lifetime. Agree on the scope, stop conditions and recovery steps for a limited trial.

| ARM startup | Thumb startup |
| --- | --- |
| ![Shoot after ARM entry](replay/v28-startup-arm.png) | ![Shoot after Thumb entry](replay/v28-startup-thumb.png) |

**Camera testing remains on hold.** V8b is the last hardware evidence. Physical switch timing, shutdown, cache visibility and LCD scanout remain unverified. No camera or SD card operations were performed.

### Reproduction

From `platform/5DS.114`, set `ROM` to the private 1.1.4 ROM1 file and `PRISM_TREE` to the Prism checkout. Retain V14–V27 in `build` and set `REBUILD` and `CAPTURES` to fresh directories. The builds used Arm GNU 13.3 and Ghidra 12.2. The replay uses Python and Unicorn.

```sh
make prism-v28 prism-v28-validate ROM="$ROM"
make prism-v28-test ROM="$ROM"
python3 -B phase4/build_v28.py "$REBUILD" "$ROM"
python3 -B phase4/test_v28_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD" --jobs 4
```

The initial recursive run ran out of host memory. The V28 runner keeps the V14–V21 archive as one group and limits concurrent V22–V28 versions to four by default. Use `--jobs 1` to run those seven versions sequentially. Read the `LIMIT` lines even when the tests pass. The known missing-interrupt assertion is still an expected observation.

### Blank and partial frames

The 107 V28 baseline captures matched on a second run. The image checks rejected each of 123 wrong substitutions tested individually across the baseline and peer tests. Each complete or partial image was replaced in memory with the dark background, and each dark frame with a completed menu. The checks also rejected one missing and one extra filename.

> [!WARNING]
> **A dark frame always needs an explanation.** In this pair the menu was dismissed. The simulator restored the original dark test background and released the menu window. The left capture is the same surface before dismissal. A blank at a completed menu checkpoint fails the replay.

| Before dismissal | Restored background after window release |
| --- | --- |
| ![Completed Shoot menu before dismissal](replay/v28-dismiss-start.png) | ![Dark test background after the window was dismissed](replay/v28-dismiss-restore-retired.png) |

> [!WARNING]
> **The first paint is incomplete on the left.** The simulator paused at the shutdown request after 240 menu rows. The unpainted lower half still shows the test background. The right image follows that draw through the callback return.

| Shutdown during the draw | Same draw after return |
| --- | --- |
| ![Partially drawn Shoot](replay/v28-paint-normal-partial.png) | ![Completed menu at callback return](replay/v28-paint-normal-returned.png) |

### Combined regression

The V14–V28 regression completed in groups after the initial memory failure. The archive produced 526 images. V28 added 107 baseline and 16 peer captures. All **649 screenshots** matched the separate comparison set byte for byte. The committed V28 peer tests repeated all 160 schedules. The package checks, grouped replays and image reports ran in stages during development.

> [!WARNING]
> **244 blank frames and 25 partial frames require review.** Of the blank frames, 173 precede the initial reply, 66 show a ready GUI with Shoot blocked, and five show the restored dark background. The [display index](replay/v28-display-observations.md) explains every blank or partial capture and links each to a rendered comparison. V28 accounts for 31 blank, five partial and 87 complete menu frames.

| Before the withheld display reply | Same GUI after the reply |
| --- | --- |
| ![Dark test background while waiting](replay/v28-cancel-held.png) | ![Shoot after the delayed reply](replay/v28-cancel-shoot.png) |

The next offline priority is to keep a replacement waiting for its own GUI notification even when the prior callback is delayed. That would let us test both possible sender schedules without assuming that the camera enforces one of them.

## V27 sender state during normal shutdown

### Startup data and the V26 controls

**The stock initialized data sets the send flag to one.** V26 compared explicit send states in a zero-filled fixture. Its closed control represents a disabled sender. The normal startup value comes from the same initialized data range used for the shutdown tables. How long that value survives during startup is a separate question.

| V27 replay of the disabled control | V27 replay with both sends enabled |
| --- | --- |
| ![Preserved CPU frame with an empty output queue](replay/v27-reply-closed.png) | ![Same pixels with two messages queued](replay/v27-reply-both.png) |

The earlier control queues neither message with the flag clear. It queues both if the test enables the sender again after the acknowledgement. The pictures are captures of emulated CPU memory after window release. The trace distinguishes the queues. Physical display output and camera shutdown remain unverified.

Four local builds matched across all eight files, including a rebuild from ML commit `9676a50ee`. The 245,600-byte `5DS-114-v27-static-menu.BIN` has SHA-256 `f36e831ff241cd6fe781f26939f950ad608996ef3715391e8411ba4fcb111cfc`. The V27 core retains V26 behavior with updated labels. The binary stays in the ignored local build directory.

### First request using the stock initial value

V27 copies the sender fields from the initialized RAM range identified by the startup table before the simulated startup sequence. It retains the registered listener and watches writes to the send flag. The new test never calls the enable routine. The flag stayed set through the first GUI reply and the construction of a state 2 change request.

The two inputs differ only in the final byte of the incoming shutdown message. The previous receiver test fixed that byte at one. Both alternatives deliver the same shutdown value to the subscriber. The input byte is a simulator choice. We have no recording that identifies its value on the camera.

| Final byte | Property manager | Local output | Send flag at the end |
| --- | --- | --- | --- |
| 0 | No completion requested | State 2 change only | On |
| 1 | One completion requested | Acknowledgement only | Off |

| Input ending in 0 | Input ending in 1 |
| --- | --- |
| ![Preserved Shoot after queuing a state change](replay/v27-sender-default-0.png) | ![Preserved Shoot after queuing an acknowledgement](replay/v27-sender-default-1.png) |

Both captures show the same CPU surface. The test checks each message in the local output ring, the notification count and the flag separately. No final power command was issued. In the second case the acknowledgement cleared the flag before the state change reached the send routine.

The explicit re-enable comparison from V26 remains useful as a control. The direct enable calls identified in the offline review belong to a separate accessory service. Its input numbered 3 does not establish a link to the power manager’s execute value 3. No accessory service or hardware operation was run.

### Cancellation before the first reply

The initial reply comparison covered 72 schedules. Each input ending produced the corresponding single local message in 36 runs. V27 then varied that byte independently on the original request, cancellation and optional replacement. The simulator supplied cancellation either before GUI dispatch or after GUI delivery but before the controller replied.

**All 64 replacement cases advanced the newer request while its own GUI event was still queued.** This included cases with zero property completions outstanding. In the 32 cancellation-only controls, the earlier notification reached the callback with no current request. The replay stopped there. No final power command was sent in these 96 runs.

| Final bytes in input order | Completions outstanding | GUI events remaining | Sender |
| --- | ---: | ---: | --- |
| [0, 0 without a replacement](replay/v27-sender-cancel-00.png) | 0 | 0 | On |
| [0, 0, 0](replay/v27-sender-cancel-000.png) | 0 | 1 | On |
| [0, 1, 0](replay/v27-sender-cancel-010.png) | 0 | 1 | Off |
| [1, 1, 1](replay/v27-sender-cancel-111.png) | 2 | 1 | On |

| No property completion outstanding | Two property completions outstanding |
| --- | --- |
| ![Preserved frame after the 0, 0, 0 sequence](replay/v27-sender-cancel-000.png) | ![Preserved frame after the 1, 1, 1 sequence](replay/v27-sender-cancel-111.png) |

The pixels match because the menu window was released without repainting. The new request occupies separate memory, so the replay can distinguish the two owners. Neither a clear completion count nor a visible menu tells us that all earlier GUI work is finished.

### Cancellation after the first local state change

V27 replayed 80 more schedules, starting with a normal request ending in zero. The first GUI reply had been consumed and the state 2 message was already in the local output ring. The simulator then supplied the next input, if any. It does not run the other processor or assume it received that message.

**All 16 late replacements waited for their own GUI event.** The first notification was already gone. With a cancellation ending in zero, eight runs queued another state 2 message. With an ending of one, eight runs queued the cancellation acknowledgement instead. That acknowledgement disabled the sender before the second change could go out. Both groups released the window once.

| Cancellation ending in 0 | Cancellation ending in 1 |
| --- | --- |
| ![Two state changes in the local output queue](replay/v27-after-change-cancel-0.png) | ![State change followed by acknowledgement](replay/v27-after-change-cancel-1.png) |

| Next input | Runs | Observation |
| --- | ---: | --- |
| [Silence](replay/v27-after-change-silent-0.png) | 8 | No final power submission at the observation point |
| State 2 echo [0](replay/v27-after-change-echo-0.png) or [1](replay/v27-after-change-echo-1.png) | 16 | No final power submission |
| Cancel then replace | 16 | The replacement waited for its own event |
| Execute [0](replay/v27-after-change-execute-0.png) or [1](replay/v27-after-change-execute-1.png) | 16 | One final submission after the media hold cleared |
| Execute with lost interrupt [0](replay/v27-after-change-lost-0.png) or [1](replay/v27-after-change-lost-1.png) | 16 | One submission followed by the existing assertion |
| Execute with media busy [0](replay/v27-after-change-media-0.png) or [1](replay/v27-after-change-media-1.png) | 8 | No submission while the hold persisted |

The 248 new runs establish that Canon’s local manager accepted overlapping requests in the tested early order. They do not establish whether the other processor can send cancellation and replacement that early on the camera. The preserved pixels are identical across these outcomes. Never retry an ambiguous transfer or treat a missing interrupt as success.

### Camera test checklist

- [x] Reach the static Shoot menu from both simulated entry modes. Exercise shutdown during painting and confirm the window is released once.
- [x] Trace the initial send flag, replies and cancellation timing through Canon’s local queues. The 72 first requests, 96 early cancellations and 80 later inputs give 248 new schedules.
- [x] Match all eight files across four builds. Reject copies with each of the eight files damaged in turn.
- [ ] Establish the other processor’s completion flag and message order. If it can cancel and replace before the first reply, prevent an old GUI callback from advancing the replacement while preserving valid shutdown.
- [ ] Resolve missing transfer completion after submission and account for unfinished media writes. A busy flag alone cannot establish that data reached storage.
- [ ] Review early startup waits, scheduling and preemption during the queue post, and display memory ownership. Define a limited trial, stop conditions and recovery steps before camera use.

| ARM startup | Thumb startup |
| --- | --- |
| ![Shoot after ARM entry](replay/v27-startup-arm.png) | ![Shoot after Thumb entry](replay/v27-startup-thumb.png) |

**Camera testing remains on hold.** The V8b marker is the last camera evidence. The real switch, physical shutdown, cache visibility and LCD scanout remain unverified. No camera or SD card operations were performed.

### Reproduction

From `platform/5DS.114`, set `ROM` to the local 1.1.4 ROM1 file and `PRISM_TREE` to the Prism checkout. Retain the V14–V26 packages in `build`. Set `REBUILD` and `CAPTURES` to fresh output directories. The offline toolchain used Arm GNU 13.3, Ghidra 12.2, Python and Unicorn.

```sh
make prism-v27 prism-v27-validate ROM="$ROM"
make prism-v27-test ROM="$ROM"
python3 -B phase4/build_v27.py "$REBUILD" "$ROM"
python3 -B phase4/test_v27_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

Read the `LIMIT` lines. A successful regression includes the known assertion when a transfer interrupt is withheld.

### Screenshot review

The regression ran in stages. The V14–V26 replay produced 419 images. The V27 baseline added 90, and the new sender tests added 17. All **526 simulator captures** matched the comparison set byte for byte. V27 contributed 71 complete Shoot frames, 31 blank frames and five partial frames. The verifier rejected eight substitutions among these images.

> [!WARNING]
> **213 blank frames need an explanation.** Across the full replay, 154 stopped before the initial reply, 55 reached a ready GUI with the menu blocked and four showed the restored dark background. The [display index](replay/v27-display-observations.md) pairs each observation with a rendered comparison. A blank capture at a completed menu checkpoint fails verification. These are CPU memory captures. They cannot confirm what the physical LCD shows.

| Before the withheld display reply | Same GUI after the reply |
| --- | --- |
| ![Blank background at the pending reply](replay/v27-cancel-held.png) | ![Shoot after the GUI resumes](replay/v27-cancel-shoot.png) |

> [!WARNING]
> **20 more captures show a partial draw or restoration.** In the left image the first paint paused after 240 menu rows. The lower portion still shows the dark test background. The right image follows the same callback to completion.

| Shutdown requested during the draw | After the draw returned |
| --- | --- |
| ![Top half of Shoot during the first paint](replay/v27-paint-normal-partial.png) | ![Completed Shoot menu after the paint callback](replay/v27-paint-normal-returned.png) |

## V26 shutdown delivery before manager dispatch

### Baseline

The V25 test started with a receive record already built. It showed that the registered property handler accepted a cancellation while a previous request was active. V26 starts one step earlier to check the queue that feeds that handler. The external sender and physical switch are outside the simulator.

| V26 ordered control | V26 replacement control |
| --- | --- |
| ![Shoot after the serialized sequence](replay/v26-manager-serial.png) | ![Shoot while the second stop remains queued](replay/v26-manager-replace.png) |

These are captures of emulated CPU memory. Both retained the last completed frame after one window release. Only the ordered control reached a simulated shutdown submission. The replacement case stopped with a GUI event still queued.

The V26 core differs from V25 only in its labels. Four local builds matched across all eight files. The 245,600-byte `5DS-114-v26-static-menu.BIN` has SHA-256 `c86daf16095b0b7f2b3bfb49b96049e629654d67532d1f93c79dfee9844cc79a`. The binary stays in the ignored local build directory. Camera testing remains on hold.

### Does the local receiver wait for the previous property?

**The tested receive path posted the next message while the first property was active.** The simulator supplied complete inputs in two-byte units. Canon’s 1.1.4 code assembled the input, called the registered listener, populated the manager record and posted it to the modeled task queue. The test checked the input and descriptor bytes and verified that no partial message was posted.

The receive buffer and property records use separate 80-slot rings. The six captures below start near the end of both rings. The manager begins in slot 78 and the incoming data in slot 79. The two indices wrap on different messages. The simulator provides memory, the initial indices, the arrival order and successful task posts.

| Input schedule | Queue posts | Observation |
| --- | ---: | --- |
| [First controller reply withheld](replay/v26-receiver-pending.png) | 1 | No power command |
| [Cancellation during an active request](replay/v26-receiver-cancel.png) | 2 | Cancellation reached the subscriber. The test stopped at a callback with no owner. |
| [Replacement before GUI dispatch](replay/v26-receiver-replace.png) | 3 | The earlier callback advanced the replacement while its own GUI event was still queued. |
| [Replacement after GUI delivery](replay/v26-receiver-in-flight.png) | 3 | The same outcome with the notification already at the controller |
| [Wait for completion between messages](replay/v26-receiver-serial.png) | 4 | A separate execute input produced one power command. |
| [Same order, transfer interrupt absent](replay/v26-receiver-lost.png) | 4 | One command reached the timeout assertion. No retry. |

| Cancellation delivered | Ordered control |
| --- | --- |
| ![Preserved Shoot pixels at an ownerless callback](replay/v26-receiver-cancel.png) | ![Preserved Shoot pixels after ordered completion](replay/v26-receiver-serial.png) |

The CPU images look alike because releasing the window leaves the last paint in memory. The queue counts and command trace distinguish the outcomes. The physical sender may withhold a second input. These tests cannot establish when the sender actually transmits.

### What if the inputs are already queued?

The 144 receiver schedules covered ARM and Thumb entry, three paint positions, four pairs of starting slots and six delivery orders. Each of the 48 replacement cases advanced the replacement during the first callback. With a separate execute and a transfer reply, 24 ordered controls exited. Without the transfer interrupt, 24 reached the expected assertion.

The next replay uses a first-in, first-out task queue. It tracks the order in which the stock callback posts incoming records and the cancellation handler posts its one completion. The counts below follow the four task dispatches. The completion belongs to the property manager. It says nothing about power transfer.

| Arrival of the replacement | Peak waiting receives | Outstanding subscriber completions after each dispatch |
| --- | ---: | --- |
| [All three inputs waiting before the task runs](replay/v26-batch-together.png) | 3 | 1 → 2 → 3 → 2 |
| [Cancel and replacement waiting together](replay/v26-batch-active.png) | 2 | 1 → 2 → 3 → 2 |
| [Replacement behind the posted completion](replay/v26-batch-behind-ack.png) | 1 | 1 → 2 → 1 → 2 |
| [Replacement after the completion ran](replay/v26-batch-after-ack.png) | 1 | 1 → 2 → 1 → 2 |

| All three waiting | Replacement after the completion |
| --- | --- |
| ![Preserved Shoot with the three inputs queued together](replay/v26-batch-together.png) | ![Preserved Shoot after waiting for the cancellation completion](replay/v26-batch-after-ack.png) |

In all four orders the first notification could still advance the newer request. The menu window was released once, the newer GUI event remained queued and no shutdown command was submitted. The inputs, FIFO scheduling and task post success are modeled. The test does not force a missing completion or claim the camera produces these inputs.

### What goes into the outgoing queue?

> [!IMPORTANT]
> Earlier tests observed the call requesting a state 2 change. They modeled the send routine. Reaching that call does not establish that a message was queued or delivered to the peer.

The V26 reply test runs the acknowledgement and change routines through the local output ring. The simulator supplies the initial send state. The acknowledgement clears the enable flag. Where indicated, the test calls Canon’s enable routine again before the change. Each local queue entry must have the expected bytes and a corresponding notification store. The destination of the store is simulated RAM.

| Send enabled for acknowledgement | Re-enabled before change | Local messages observed |
| --- | --- | --- |
| No | No | [Neither](replay/v26-reply-closed.png) |
| Yes | No | [Acknowledgement only](replay/v26-reply-ack.png) |
| No | Yes | [State 2 only](replay/v26-reply-change.png) |
| Yes | Yes | [Acknowledgement followed by state 2](replay/v26-reply-both.png) |

| Acknowledgement only | Both messages queued |
| --- | --- |
| ![Preserved Shoot after local acknowledgement](replay/v26-reply-ack.png) | ![Unchanged CPU surface after both messages](replay/v26-reply-both.png) |

All four conditions leave the same CPU pixels. The local messages are separate from the final power command. The test stops before an external execute input. Physical delivery, the real enable schedule and the peer’s decision remain unknown.

### Camera test checklist

- [x] Reproduce the menu and single window release during shutdown in the simulator.
- [x] Replay the two local receive queues, the registered property manager and the reply queue. Verify 144 receiver cases, 128 FIFO schedules and 48 output cases.
- [x] Match all eight files across four builds, including one from ML commit `3b25b17aa`.
- [ ] Establish the actual sender enable and delivery order. Prevent an earlier notification from advancing the wrong request if the peer can overlap them.
- [ ] Resolve the missing transfer interrupt after submission and assess shutdown during media writes. Never assume success or resend an ambiguous command.
- [ ] Review startup stalls, scheduling, preemption and display memory ownership. Define stop conditions and recovery steps before a limited owner test.

| ARM startup | Thumb startup |
| --- | --- |
| ![Shoot after ARM entry](replay/v26-startup-arm.png) | ![Shoot after Thumb entry](replay/v26-startup-thumb.png) |

The V8b boot marker remains the last camera observation. The physical switch, LCD scanout, cache visibility and power-off have not been verified. No camera or SD card operations were performed.

### Reproduction

From `platform/5DS.114`, set `ROM` to the private 1.1.4 ROM1 file and `PRISM_TREE` to the local Prism checkout. Preserve earlier packages in `build`. Use fresh comparison and capture directories. Builds used Arm GNU 13.3 and Ghidra 12.2. The replay uses Python and Unicorn.

```sh
make prism-v26 prism-v26-validate ROM="$ROM"
make prism-v26-test ROM="$ROM"
python3 -B phase4/build_v26.py "$REBUILD" "$ROM"
python3 -B phase4/test_v26_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

Read the `LIMIT` lines. The tests include the expected timeout assertion, which remains a blocker. The earlier sender fixtures are retained for comparison.

### Screenshot review

The regression ran in stages. The archived V14–V25 controls, the V26 baseline and the three delivery tests produced **419 simulator screenshots**. All matched a separate comparison set byte for byte. V26 contributed 90 images, including 54 complete surfaces. The verifier rejected eight wrong frame substitutions and eight package copies with a different file damaged in each.

> [!WARNING]
> **182 blank and 15 partial captures require explanation.** The [display index](replay/v26-display-observations.md) lists every such observation with a completed comparison. V26 accounts for 31 blank and five partial captures. An unexplained black frame at a completed menu checkpoint fails verification.

| Blank before the display reply | Same GUI after resume |
| --- | --- |
| ![Blank test background while waiting](replay/v26-cancel-held.png) | ![Shoot after the display reply](replay/v26-cancel-shoot.png) |

> [!WARNING]
> **The left image below is incomplete.** The simulator paused after the upper 240 menu rows during the first paint. The dark lower portion still shows the test background. The right image follows the same draw after its callback returned.

| Interrupted paint | After the callback |
| --- | --- |
| ![Half-painted menu at shutdown request](replay/v26-paint-normal-partial.png) | ![Completed draw](replay/v26-paint-normal-returned.png) |

## V25 shutdown after cancellation

### What the GUI delivers

A stop arrives while Shoot is being painted. The replay calls the cancellation handler before GUI dispatch. In all 64 schedules the GUI still delivered the stop and released the menu window once. The normal request slot was empty. This is the point at which V24 stopped observing the event.

> [!WARNING]
> **Partial frame at left.** The simulator paused before row 241 of the menu. The dark lower half is the test background. The next two captures show the completed CPU surface. Releasing the window leaves the same pixels behind. These screenshots say nothing about physical LCD output or whether it is safe to power off.

| During the first draw | After return | After GUI delivery |
| --- | --- | --- |
| ![Half-painted Shoot](replay/v25-cancel-paint-partial.png) | ![Completed Shoot](replay/v25-cancel-paint-returned.png) | ![Preserved surface after release](replay/v25-cancel-paint-delivered.png) |

The V25 application differs from V24 only in its version labels. Four local builds matched across all eight files. The 245,600-byte package has SHA-256 `5ea35309f921415c2a68d3633d402554be7c23b1b235cfde181b028588340804`. Keep it offline.

### Can the earlier notification advance a second request?

> [!CAUTION]
> These simulations invoke the cancellation handler directly. They deliberately allow a second request to overlap the first. The exercise tests how the controller responds **if** this happens. It cannot establish whether the registered power manager permits that order.

The replay stops when the first callback finds no active request, or just after it posts the first stage. In 72 replacement runs the first notification advanced the newer request while the newer GUI event was still queued. Both records occupied different queue slots with identical contents. Reusing the same simulated allocation or giving the newer request separate storage made no difference.

| Order of events | Cases | Result at first completion |
| --- | ---: | --- |
| [Live request](replay/v25-controller-live.png) | 12 | One stage posted to the original request |
| [Cancel during paint](replay/v25-controller-canceled.png) | 12 | No owner at callback entry |
| [Cancel after GUI delivery](replay/v25-controller-in-flight.png) | 12 | No owner at callback entry |
| [Cancel and replace before GUI dispatch](replay/v25-controller-before-gui.png) | 24 | One stage posted to the replacement |
| [Cancel during paint, replace after GUI delivery](replay/v25-controller-before-controller.png) | 24 | Same result |
| [Cancel and replace after GUI delivery](replay/v25-controller-after-gui.png) | 24 | Same result |

| Live control | Replacement before GUI dispatch |
| --- | --- |
| ![Original request at its first stage](replay/v25-controller-live.png) | ![New request advanced by the old notification](replay/v25-controller-before-gui.png) |

The six captures look alike because the CPU frame survived window release. Queue depth, the callback owner, the pending mask and the stage post distinguish them. All 108 cases ran across ARM and Thumb entry, busy and idle display fixtures and the first, middle and last paint stores. No power command was submitted. We never synthesize a reply or send another command to resolve ambiguous completion.

### Does the registered manager allow the overlap?

**Yes at the receive handler, with a diagnostic.** If a second receive is supplied while the normal shutdown property is still active, the stock 1.1.4 handler logs the conflict and delivers the new value to its registered subscriber when logging returns. The earlier controller notification can then advance a replacement. This result is conditional on receipt. The peer, the receive queue and the timing of a physical power switch are still simulated.

The earlier bridge fixture required an idle manager before each input. That was a test assumption. V25 keeps that control and separately supplies a second receive descriptor to the same installed handler. The replay leaves the active property, its subscriber count and the pending GUI event intact. Both power owners and all six subscriptions come from the startup replay.

| Registered path | Runs | Observed result |
| --- | ---: | --- |
| [Controller reply withheld](replay/v25-manager-pending.png) | 12 | One property completion outstanding, no command |
| [Cancel while the first stop is queued](replay/v25-manager-cancel.png) | 12 | The count went from one to two. Processing the one posted completion left one outstanding. The replay stopped at the ownerless callback. |
| [Replace before GUI dispatch](replay/v25-manager-replace.png) | 12 | The first callback advanced the replacement. Two property completions remained outstanding and one GUI stop stayed queued. |
| [Replace after GUI delivery](replay/v25-manager-in-flight.png) | 12 | Same outcome with the first notification already at the controller |
| [Wait for each property completion](replay/v25-manager-serial.png) | 24 | Both GUI events completed in order. A separate execute input led to one simulated command and sequencer exit. |
| [Same order with the transfer interrupt absent](replay/v25-manager-lost.png) | 24 | One submission reached Canon’s timeout assertion. The property acknowledgement alone cannot confirm the transfer. |

| Serialized control | Replacement after GUI delivery |
| --- | --- |
| ![Shoot after both serialized requests](replay/v25-manager-serial.png) | ![Shoot with one GUI stop still queued](replay/v25-manager-in-flight.png) |

All six captures show the same preserved CPU frame. Each run released the window once. The 48 pending or overlapping cases stopped before any command. The 48 serialized controls cover both inline and worker file completion. Each group spans both entry modes, idle and busy displays and three positions in the first paint.

**Camera testing remains on hold.** The next offline question is whether the sender or receive queue serializes deliveries before the manager sees them. The two stop records contain the same data. Dropping a record based on its contents alone could discard a legitimate shutdown. V25 preserves queue order and leaves the camera code unchanged apart from version labels.

### Where the evidence stops

The earlier bridge test supplies incoming messages and waits for the manager to become idle. The new test feeds the same receive handler while it is busy. Neither runs the external sender. There is no recorded physical switch timing for this build. A realistic input stream could serialize the updates upstream. Treat the overlap as possible until the sender’s acknowledgement rule is known.

> [!WARNING]
> **Both left-hand frames are blank.** In the first run the simulator holds the first display reply. In the second the GUI is ready but postpones Shoot during an active shutdown request. Each right-hand frame follows the same GUI after the indicated condition clears. An unexplained blank at a completed menu checkpoint fails the replay.

| Observation | Blocked | After cancellation and resume |
| --- | --- | --- |
| Waiting for the display reply | ![Blank before the first reply](replay/v25-cancel-held.png) | ![Shoot after the reply](replay/v25-cancel-shoot.png) |
| Waiting for cancellation and input | ![Blank while shutdown is pending](replay/v25-cancel-pending.png) | ![Shoot after later input](replay/v25-cancel-resumed.png) |

### Camera test checklist

- [x] Reproduce the static Shoot frame, shutdown during paint and a single window release in the simulator.
- [x] Compare the controller with the registered property manager. Preserve the overlap and the ordered control as regression tests.
- [x] Rebuild the eight-file package from committed source and compare all four builds.
- [ ] Establish whether the real sender waits for acknowledgement. If overlapping deliveries remain possible, protect the new request from the old completion without losing a legitimate stop.
- [ ] Review the missing transfer interrupt and shutdown during actual media activity. A timeout after submission leaves the result unknown. Never retry an ambiguous command.
- [ ] Review early startup stalls, preemption and display memory ownership. Agree on a limited owner test with stop conditions and recovery steps.

The last camera evidence is the V8b boot marker. Visible Shoot on the LCD, cache visibility, physical switch timing and power-off still require hardware evidence. No camera or SD card operations were performed.

| V25 startup from ARM | V25 startup from Thumb |
| --- | --- |
| ![Menu after ARM entry](replay/v25-startup-arm.png) | ![Menu after Thumb entry](replay/v25-startup-thumb.png) |

Both runs produced the same CPU surface. Matching images cannot establish whether the LCD scanned out that surface.

### Reproduce the tests

From `platform/5DS.114`, set `PRISM_TREE` to the local Prism checkout and `ROM` to the private stock 1.1.4 ROM1 file. Retain the older offline packages in `build`. Choose fresh output directories for `REBUILD` and `CAPTURES`. The local builds used Arm GNU 13.3 and Ghidra 12.2. The replay uses Python with Unicorn.

```sh
make prism-v25 prism-v25-validate ROM="$ROM"
make prism-v25-test ROM="$ROM"
python3 -B phase4/build_v25.py "$REBUILD" "$ROM"
python3 -B phase4/test_v25_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

The 204 new schedules comprise 108 controller cases and 96 registered manager cases. The suite checks observations including known failure paths. Read the `LIMIT` lines and the capture directory’s `README.md`. The build from ML commit `3b1a50075` matched all eight saved files. The validator rejected eight damaged copies, each with a different file changed.

### Screenshot review

The V14–V25 regression and both new ordering tests ran in separate stages. All **329 captures matched** the independent comparison set. V25 contributed 76 images, including 40 complete Shoot surfaces. Eight additional checks substituted incorrect screenshots in memory. The verifier rejected all eight.

> [!WARNING]
> **151 blank and 10 partial frames need context.** The [display index](replay/v25-display-observations.md) explains each stop and links a completed comparison. V25 accounts for 31 blank and five partial frames. Below, a dismissal is interrupted halfway through restoring the original dark background. The last image is blank because restoration finished. The test separately checks that the window was released once.

| Before dismissal | Halfway through restoring the background | After restoration |
| --- | --- | --- |
| ![Shoot before dismissal](replay/v25-dismiss-start.png) | ![Partially restored background](replay/v25-dismiss-restore-partial.png) | ![Blank restored test background](replay/v25-dismiss-restore-retired.png) |

## V24 shutdown during painting and window retirement

### Pausing the first paint

The [V23 control](test_paint_pause.py) stops after 240 of 480 menu rows, saves the GUI registers and stack and resumes the same dispatch. Both ARM and Thumb entry finished with one window and one paint. The screenshots show the simulator's CPU surface. Physical scanout is unknown.

> [!WARNING]
> **Partial frame on the left.** The lower half of the menu still contains the dark test background at the selected store. The right capture comes from the same run after painting resumed.

| V23 at row 240 | V23 after the callback |
| --- | --- |
| ![Upper half of Shoot](replay/v23-paint-partial.png) | ![Completed Shoot](replay/v23-paint-complete.png) |

### First paint and retirement

Once painting has begun, the GUI lets the callback finish. When control returns from the first draw, V24 quietly releases a linked window if the execute or abort slot is set. A normal request alone is still cancelable and keeps its ordinary event path. A dismissal skips background restoration if a power transition is already visible. The implementation leaves the stock event in its queue.

> [!WARNING]
> **Three blank creation controls.** A power change at [allocation](replay/v24-arrival-allocation.png), [insertion](replay/v24-arrival-stage.png) or [paint entry](replay/v24-arrival-paint.png) left the dark background unchanged. At the [first store](replay/v24-arrival-store.png), painting had started. All eight first-store cases finished the image. The four execute or abort cases released the window before the next receive.

| ARM startup without shutdown | Thumb startup without shutdown |
| --- | --- |
| ![Shoot after ARM startup](replay/v24-startup-arm.png) | ![Shoot after Thumb startup](replay/v24-startup-thumb.png) |

### Event delivery during the first paint

> [!WARNING]
> **The first image in each row is incomplete.** The simulator paused halfway through the paint. After the callback the two routes have identical pixels but different ownership. The full menu persists on the CPU surface even after the window was released. These captures do not establish what reached the LCD.

| Route with busy display | At the selected store | After the GUI callback | After event delivery and transfer |
| --- | --- | --- | --- |
| Normal | ![Half painted at request](replay/v24-paint-normal-partial.png) | ![Window still linked](replay/v24-paint-normal-returned.png) | ![Released on dispatch](replay/v24-paint-normal-retired.png) |
| Abort | ![Half painted at abort](replay/v24-paint-abort-partial.png) | ![Window already released](replay/v24-paint-abort-returned.png) | ![No second release](replay/v24-paint-abort-retired.png) |

The [active paint test](test_active_paint.py) pauses the GUI on eight selected stores and runs the shutdown producer on another stack. It restores the GUI context with the same memory and the new event pending. Both entry modes, two shutdown routes, idle and busy display rings and two transfer outcomes give 128 cases. All released once and submitted once. The 64 lost-interrupt cases still reached the assertion and sender termination request. Never repeat a transfer whose outcome is unknown.

### Interrupting ordinary dismissal

> [!WARNING]
> **The last screenshot is blank.** It shows the simulator's original dark background after restoration completed. The middle capture still shows the lower part of Shoot. Both are stops in the same replay. Neither tells us what appeared on the LCD.

| Before dismissal | Shutdown during restoration | After retirement |
| --- | --- | --- |
| ![Menu before dismissal](replay/v24-dismiss-start.png) | ![Half of the background restored](replay/v24-dismiss-restore-partial.png) | ![Dark test background restored](replay/v24-dismiss-restore-retired.png) |

When the request was visible **before** dismissal, the GUI skipped restoration. This [separate capture](replay/v24-dismiss-before-retired.png) still shows Shoot after the node was freed. The absence of a live window was checked in memory.

The [retirement replay](test_retirement.py) schedules shutdown before dismissal, halfway through restoration, at unlink and at allocator release. It covers three dismissal keys, ARM and Thumb entry, normal and abort, two ring states and a newer stock pixel in half the runs. All 192 cases released the node once, preserved the expected background or menu and delivered one notification. The changed pixel survived in all 96 applicable cases.

### Cancellation with a queued stop

> [!WARNING]
> **The cancellation did not remove the pending GUI event.** All 64 [follow-up cases](test_cancel_paint.py) reached a controller notification after the normal request had cleared. The window was released once and the CPU pixels stayed visible. The test stops at the notification with zero transfer submissions. The controller's next action is unknown.

| At the pause, halfway painted | Canceled, window still linked | After the queued notification |
| --- | --- | --- |
| ![Partial menu at the request](replay/v24-cancel-paint-partial.png) | ![Shoot before the queued event](replay/v24-cancel-paint-returned.png) | ![Same pixels after release](replay/v24-cancel-paint-delivered.png) |

The replay schedules cancellation either during the paint or after the callback but before event delivery. No reply is invented for the canceled request. The amount of time available for cancellation on a real camera remains unknown.

> [!WARNING]
> **Two dark startup comparisons.** The [early wait](replay/v24-cancel-held.png) still needed the first display reply before [Shoot opened](replay/v24-cancel-shoot.png). The [ready GUI](replay/v24-cancel-pending.png) had deferred its first attempt until cancellation and [ordinary input](replay/v24-cancel-resumed.png). In these two comparisons cancellation happened before the menu opened.

### Shutdown during a later redraw

> [!WARNING]
> **The horizontal gap in the first image is a partial redraw.** The simulator cleared 96 rows as a stand-in for a stock background fill. The stop arrived after 48 of them had been painted again. The next image is the same CPU surface when the callback returned.

| Midway through a clipped redraw | Redraw returned, still linked | Stock event handled, released |
| --- | --- | --- |
| ![Half the cleared rows restored](replay/v24-redraw-partial.png) | ![Complete Shoot after the redraw](replay/v24-redraw-returned.png) | ![Complete pixels after window retirement](replay/v24-redraw-retired.png) |

All 48 [redraw cases](test_active_redraw.py) finished the requested area before release. The replay exercised full and clipped draws with a stop at the first, middle or last pixel. With both routes and both ring states, the existing window stayed linked until the pending event was dispatched. The test invokes the draw dispatcher directly and models scheduling.

### Reviewing simulator screenshots

> [!WARNING]
> **120 blank and five partial frames across 253 captures.** The [display observations](replay/v24-display-observations.md) explain every incomplete frame and link to a rendered comparison. The suite checks each filename against the expected surface. The dark background after retirement is a separate result from the dark frames before display readiness. Unexplained blanks fail the run.

| V24 stop | Captures |
| --- | --- |
| First display reply withheld | [Before services](replay/v24-before-services.png) · [Ordered wait](replay/v24-ordered-wait.png) · [Before paint](replay/v24-before-shoot.png) · [Ready control](replay/v24-display-ready.png) |
| First reply pending during shutdown | [Normal](replay/v24-pre-gui-normal.png) · [Abort](replay/v24-pre-gui-abort.png) · [Inline](replay/v24-power-inline.png) · [Worker](replay/v24-power-worker.png) |
| First reply pending during file and property checks | [Busy](replay/v24-busy-inline.png) · [Worker](replay/v24-busy-worker.png) · [Current](replay/v24-cached-current.png) · [Inactive](replay/v24-cached-inactive.png) |
| Registration before first display | [Before registration](replay/v24-inbox-before.png) · [Before linking](replay/v24-inbox-link.png) |
| Owner response before first display | [Silent](replay/v24-owner-silent.png) · [Execute](replay/v24-owner-execute.png) · [Echo](replay/v24-bridge-echo.png) · [Registered execute](replay/v24-bridge-execute.png) |
| Same GUI recovering | [First reply withheld](replay/v24-wake-held.png) · [Shoot after reply](replay/v24-wake-shoot.png) |
| Ready GUI during normal shutdown | [Owner pending](replay/v24-guard-linked-normal-owner.png) · [Worker](replay/v24-guard-linked-normal-worker.png) · [Registered worker](replay/v24-guard-native-normal-worker.png) |
| Ready GUI during abort | [Direct](replay/v24-guard-linked-abort-direct.png) · [Worker](replay/v24-guard-linked-abort-worker.png) · [Registered direct](replay/v24-guard-native-abort-direct.png) · [Registered worker](replay/v24-guard-native-abort-worker.png) |

### Running V24

The [extended suite](test_v24_suite.py) uses the ignored local package `build/prism-v24/5DS-114-v24-static-menu.BIN`. It is 245,600 bytes with SHA-256 `adf3b349751fb95a5d7ecbfe0614ada6e4b812bbec1acf6bf30d6b927cb47e17`. All eight files matched across four builds. The linker still reports read/write/execute segments. Keep the private ROM and package local.

From `platform/5DS.114`, set `ROM` to the private stock 1.1.4 ROM1 path and `PRISM_TREE` to the local Prism checkout. Keep the saved V14–V23 packages under `build`. Choose fresh directories for `REBUILD` and `CAPTURES`. The builds used Arm GNU 13.3 and Ghidra 12.2. Host tests used Python 3.13.4 with Unicorn 2.1.4.

```sh
make prism-v24 prism-v24-validate ROM="$ROM"
make prism-v24-test ROM="$ROM"
python3 -B phase4/build_v24.py "$REBUILD" "$ROM"
python3 -B phase4/test_v24_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

The main regression and two follow-ups ran in stages during development. The suite includes all three. The 432 added schedules comprise 128 first paints, 192 dismissals, 64 cancellations with a queued event and 48 later redraws. The checks compare the observed behavior to the expected result, including known limitations. Read the `LIMIT` lines and `$CAPTURES/README.md`.

All 253 images matched an independent run. V24 contributed 64 images, including 31 dark and five partial captures. The remaining 28 show the complete Shoot surface. The two V23 halfway-paint controls at the top of this page are separate from the suite.

| Other rendered V24 controls | Screenshots |
| --- | --- |
| Startup | [GUI only](replay/v24-gui-only.png) · [Ordered](replay/v24-ordered-shoot.png) · [Registered](replay/v24-registered.png) · [No token](replay/v24-no-token.png) |
| Menu and abort | [Shoot](replay/v24-shoot.png) · [Abort](replay/v24-abort.png) |
| File callback | [Waiting](replay/v24-waiting.png) · [Resumed](replay/v24-resumed.png) |
| Timer | [Early removal](replay/v24-early-timer.png) · [Held](replay/v24-timer-held.png) · [Released](replay/v24-timer-released.png) |

Keep testing offline. The next question is how the controller handles a queued stop after the request has cleared, including a second request arriving before dispatch. Preserve Canon's queue order. The missing transfer interrupt still causes an assertion and a sender termination request. Never infer success or repeat an ambiguous command. Startup stalls, preemption, media persistence, cache visibility, LCD scanout and physical shutdown remain unverified.

## V23 first menu attempt during shutdown

### Cancellation before the first display reply

The [cancellation replay](test_start_cancel.py) runs the registered power callbacks with a request, a state 2 message to the simulated peer, then a separate state 4 input. The normal request slot and flag remained set until the cancel callback ran. All 36 V22 controls reached Shoot once, with no shutdown transfer.

> [!WARNING]
> **Blank V22 control during cancellation.** [The first image](replay/v22-cancel-held.png) shows an unpainted surface. Cancellation completed while the display was still waiting for its first reply. [The same run reached Shoot](replay/v22-cancel-shoot.png) after that reply. This is simulator evidence only.

### First menu decision

The V23 application reads the three shutdown sequence slots and the normal request flag on the GUI task. It never follows the sequence pointers. A normal request can defer the first attempt. With all four fields clear, a later type 0 input can trigger one attempt after Canon's handler returns. A dismissal key, execute or abort ends the opportunity. There is no timer, wait loop or new queue operation. A request observed after allocation or before the first paint abandons that attempt.

The [ARM](replay/v23-startup-arm.png) and [Thumb](replay/v23-startup-thumb.png) controls both reached Shoot.

> [!WARNING]
> **Blank before display recovery.** [Cancellation completed](replay/v23-cancel-held.png) while the first display reply was still pending. The same V23 GUI [painted Shoot](replay/v23-cancel-shoot.png) when the reply arrived. The simulator observes CPU pixels and window ownership. LCD presentation remains unknown.

### Display recovery during active shutdown

> [!WARNING]
> **Seven blank captures after GUI readiness.** The simulator's background is dark. Here the first display reply arrived, but the power state blocked the first menu attempt. Each [guard replay](test_guard_wake.py) verifies the root window, allocation count, zero paints, unchanged pixels and return to the stock receive. A blank by itself cannot demonstrate correct behavior. Compare [startup without a shutdown request](replay/v23-display-ready.png).

| Delivery | Normal request | Abort |
| --- | --- | --- |
| Modeled owner | [Waiting for owner](replay/v23-guard-linked-normal-owner.png) · [File worker](replay/v23-guard-linked-normal-worker.png) | [Direct](replay/v23-guard-linked-abort-direct.png) · [Queued](replay/v23-guard-linked-abort-worker.png) |
| Registered owners | [File worker](replay/v23-guard-native-normal-worker.png) | [Direct](replay/v23-guard-native-abort-direct.png) · [Queued](replay/v23-guard-native-abort-worker.png) |

The earlier [V22 comparison](#gui-wake-with-the-registered-owners) shows the late opening on the same schedules. All 282 V23 shutdown overlaps kept the menu closed. Missing replies and lost interrupts still count as unresolved outcomes.

### Cancellation after the GUI is ready

> [!WARNING]
> **Blank while waiting for cancellation.** [After four ordinary inputs](replay/v23-cancel-pending.png) the GUI was ready but the normal request was still active. The simulator's neutral surface remained untouched. [The same GUI opened Shoot](replay/v23-cancel-resumed.png) once after the peer canceled and Canon handled the next input. A canceled request alone does not wake the GUI.

The [late cancellation test](test_late_cancel.py) covers 72 schedules. All 18 ordinary input cases opened once and dismissed cleanly. In 54 cases a dismissal key consumed the opportunity and the next ordinary input did not reopen it. Each input passed through the stock handler. The deferred path retains the cooperative wait callback for the duration of that handler. A stop consumed inside the wait also retires the deferred attempt.

### Power changes during window creation

> [!WARNING]
> **Three blank captures and one late opening.** [Allocation](replay/v23-arrival-allocation.png), [insertion complete](replay/v23-arrival-stage.png) and [paint entry](replay/v23-arrival-paint.png) show the unchanged background. The checks rejected the attempt and released the node. By [the first pixel store](replay/v23-arrival-store.png), the last check had already run and Shoot was painted.

The [32 timing cases](test_guard_arrival.py) inject slot values in Unicorn. In 24 cases the display remained unchanged. In eight cases at the first store, the paint finished. These samples show the timing limit of the checks. They do not model scheduler preemption.

### Reviewing blank screenshots

> [!WARNING]
> **These V23 controls stopped before the first display reply.** None of the dark images below demonstrate a working menu. See [the annotated index](replay/v23-blank-frames.md) for each blank image, the reason for the stop and a rendered comparison. The first-frame controls and the ready GUI suppressions are separate observations.

| Stop | Simulator captures |
| --- | --- |
| Before the first frame | [Before services](replay/v23-before-services.png) · [Ordered wait](replay/v23-ordered-wait.png) · [Before first paint](replay/v23-before-shoot.png) |
| Pending display during shutdown | [Normal](replay/v23-pre-gui-normal.png) · [Abort](replay/v23-pre-gui-abort.png) · [Inline](replay/v23-power-inline.png) · [Worker](replay/v23-power-worker.png) |
| File and property state | [Busy](replay/v23-busy-inline.png) · [Worker replied](replay/v23-busy-worker.png) · [Current](replay/v23-cached-current.png) · [Inactive](replay/v23-cached-inactive.png) |
| Registration | [Before registration](replay/v23-inbox-before.png) · [Before linking](replay/v23-inbox-link.png) |
| Peer response | [Silent](replay/v23-owner-silent.png) · [Execute](replay/v23-owner-execute.png) · [Echo](replay/v23-bridge-echo.png) · [Execute after registration](replay/v23-bridge-execute.png) |
| Registration with the same GUI resuming | [First reply withheld](replay/v23-wake-held.png) · [Shoot after the reply](replay/v23-wake-shoot.png) |

### Startup controls and build isolation

The [GUI-only](replay/v23-gui-only.png), [ordered startup](replay/v23-ordered-shoot.png), [registered](replay/v23-registered.png) and [no-token](replay/v23-no-token.png) controls all reached Shoot. A menu in the no-token case gives no assurance that the camera will receive a shutdown request.

The deferred wait check compiles only in V23. A V22 rebuild from this tree reproduced the pinned V22 application, package and replay record. Debug information in the ELF and map changes with the source layout. Use the original version's commit to reproduce its complete historical manifest.

### Running V23

The local `build/prism-v23/5DS-114-v23-static-menu.BIN` is 245,536 bytes with SHA-256 `a7a2ba2a0e1fcc807a7dac474e06fb13ec51b87761a62bcbd8df85f9409bc414`. The complete eight-file package matched across four builds. The linker still reports read/write/execute segments. Keep the package and ROM local.

From `platform/5DS.114`, set `ROM` to the private 1.1.4 ROM1 path and `PRISM_TREE` to the Prism checkout. Keep the saved V14–V22 packages in `build`. Choose fresh directories for `REBUILD` and `CAPTURES`. The build used Arm GNU 13.3 and Ghidra 12.2. The host replays used Python 3.13.4 and Unicorn 2.1.4.

```sh
make prism-v23 prism-v23-validate ROM="$ROM"
make prism-v23-test ROM="$ROM"
python3 -B phase4/build_v23.py "$REBUILD" "$ROM"
python3 -B phase4/test_v23_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

The V14–V23 run checked 189 PNGs. V23 contributed 48, including 18 rendered controls and 30 blank surfaces. Review `$CAPTURES/README.md` and the `LIMIT` lines. The 282 shutdown overlaps repeat the V22 schedules. The 140 additional cases cover 36 cancellations before GUI wake, 72 after wake and 32 changes during creation. Passing includes reproducing the first-store timing limit and the missing transfer interrupt assertion.

| Rendered controls | Captures |
| --- | --- |
| Menu and abort | [Shoot](replay/v23-shoot.png) · [Abort](replay/v23-abort.png) |
| File callback | [Waiting](replay/v23-waiting.png) · [Resumed](replay/v23-resumed.png) |
| Timer | [Early removal](replay/v23-early-timer.png) · [Held](replay/v23-timer-held.png) · [Released](replay/v23-timer-released.png) |

Keep testing offline. The next test should follow shutdown through a paint that has already started. Check window retirement, event delivery and the underlying surface when the display is busy. Real preemption, media persistence, the external peer's decision, cache visibility, LCD scanout and physical power-off remain unverified. The early wait through 65,536 reads and the assertion after a lost transfer interrupt remain open. Never infer success or repeat an ambiguous command.

## V22 display recovery during shutdown

> [!WARNING]
> **Blank first frame and late menu opening.** The left capture shows the untouched background while the first frame reply is withheld. After the reply, the same GUI opened Shoot while a file callback was outstanding. The right capture still shows the window after simulated task exit. The model provides no evidence that the physical LCD displayed it or that power was removed.

| Waiting for first frame | GUI awake, file worker pending | Sequencer exited |
| --- | --- | --- |
| ![Blank before display reply](replay/v22-media-held.png) | ![Shoot before file reply](replay/v22-media-shoot.png) | ![Shoot surface at simulated exit](replay/v22-media-exit.png) |

The [normal wake test](test_shutdown_wake.py) restores the GUI's saved registers and stack while preserving shared RAM and pending file state. It checks both entry modes, three display waits and three property arrival schedules. The simulator supplies the property owner, scheduling and interrupt outcomes. A reproduced late opening is a finding to investigate.

### When an abort reaches the recovered GUI

> [!WARNING]
> **Blank first frame and stale Shoot pixels.** The first frame is dark because its reply is withheld. The last two images look identical. The abort event released the window before the last capture. The unchanged CPU surface cannot establish window ownership or physical scanout.

| Paused during abort | Shoot opened before file reply | Window released, pixels retained |
| --- | --- | --- |
| ![Blank during abort](replay/v22-abort-wake-held.png) | ![Shoot opened after display wake](replay/v22-abort-wake-shoot.png) | ![Released window with unchanged surface](replay/v22-abort-wake-closed.png) |

The [abort wake replay](test_abort_wake.py) checks the window and queue separately. A direct reply before wake left the late window open. When the GUI consumed a queued abort after waking, the window closed. The simulated idle controller could then respond. With no listener installed the notification returned and the stage remained pending at the observation stop. Timer expiry is outside this schedule.

### Canon power property callbacks

The [property replay](test_power_bridge.py) runs the two owner registrations, both default callbacks, the receive dispatcher and the outgoing change callback. In this model a state 0 request led to an outgoing state 2. A separate incoming state 3 started execution. The external peer's decision remains unknown. The replay also checks acknowledgement handling and the separate abort route.

> [!WARNING]
> **Two blank frames with different results.** The GUI remained at the first display wait for both [state 2 echo](replay/v22-bridge-echo.png) and [state 3 execute](replay/v22-bridge-execute.png). Only the latter produced a transfer. Neither is evidence of successful menu rendering. See [the ready control](replay/v22-display-ready.png).

### GUI wake with the registered owners

> [!WARNING]
> **Both held images are blank.** The simulator paused before the first display reply. The remaining images show the same CPU pixels even when the window has been released. The [combined test](test_bridge_wake.py) reads window ownership and the active property separately.

| Route | First display held | Same GUI after wake | End of the worker case |
| --- | --- | --- | --- |
| Normal | [Blank](replay/v22-peer-normal-held.png) | [Shoot](replay/v22-peer-normal-shoot.png) | [Window open](replay/v22-peer-normal-exit.png) |
| Abort | [Blank](replay/v22-peer-abort-held.png) | [Shoot](replay/v22-peer-abort-shoot.png) | [Window released](replay/v22-peer-abort-closed.png) |

All 30 normal cases in the combined test kept the window open. In 24 of the 36 abort cases, the GUI consumed a later abort event and released the window. Check the event trace before interpreting the PNGs. The normal worker and direct abort traces showed only GUI initialization. A queued abort also delivered type 3 with parameter `0x20`.

### Earlier scenarios on the V22 application

> [!WARNING]
> **The held-frame controls below are blank.** They stop before the first display reply. [The registration pause](replay/v22-wake-held.png) and [the resumed menu](replay/v22-wake-shoot.png) come from the same run. The other rendered controls use separate runs. A blank after readiness fails the suite.

| Scenario | Captures |
| --- | --- |
| Startup and first frame | [Before services](replay/v22-before-services.png) · [Ordered wait](replay/v22-ordered-wait.png) · [Before first paint](replay/v22-before-shoot.png) · [Display ready](replay/v22-display-ready.png) |
| Registration and render controls | [GUI only](replay/v22-gui-only.png) · [Ordered startup](replay/v22-ordered-shoot.png) · [Registered](replay/v22-registered.png) · [No token](replay/v22-no-token.png) |
| First frame held through shutdown | [Normal](replay/v22-pre-gui-normal.png) · [Abort](replay/v22-pre-gui-abort.png) · [Inline](replay/v22-power-inline.png) · [Worker](replay/v22-power-worker.png) |
| First frame held through service checks | [Inline busy](replay/v22-busy-inline.png) · [Worker clear](replay/v22-busy-worker.png) · [Cached current](replay/v22-cached-current.png) · [Cached inactive](replay/v22-cached-inactive.png) |
| First frame held through property checks | [Before registration](replay/v22-inbox-before.png) · [Before linking](replay/v22-inbox-link.png) · [Silent](replay/v22-owner-silent.png) · [Execute](replay/v22-owner-execute.png) |

Both the [ARM](replay/v22-startup-arm.png) and [Thumb](replay/v22-startup-thumb.png) startup controls reached Shoot.

### Running V22

The [extended suite](test_v22_suite.py) adds 354 cases covering 108 normal wakes, 108 abort wakes, 72 property exchanges and 66 combined replays. A pass means the observed behavior matched the test, including the late menu opening and the assertion when a transfer interrupt never arrived. Review the `LIMIT` lines. The application retains V21 behavior with updated version labels.

From `platform/5DS.114`, set `ROM` to the private 1.1.4 ROM1 path and `PRISM_TREE` to the Prism checkout. Keep the V14–V21 packages under `build`. Use fresh directories for `REBUILD` and `CAPTURES`. These checks used Arm GNU 13.3, Ghidra 12.2, Python 3.13.4 and Unicorn 2.1.4.

```sh
make prism-v22 prism-v22-validate ROM="$ROM"
make prism-v22-test ROM="$ROM"
python3 -B phase4/build_v22.py "$REBUILD" "$ROM"
python3 -B phase4/test_v22_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

All eight local files matched across four builds. `build/prism-v22/5DS-114-v22-static-menu.BIN` is 245,280 bytes with SHA-256 `b2140a5b562633abe36f1dd219195e58bf87d24fba2fc78ed86af790cc52a531`. The linker still reports read/write/execute segments. Keep the ROM and package local.

> [!WARNING]
> **59 of 141 captures were blank, including 22 of 45 in V22.** The simulator withheld the first display reply at those stops. Each blank warrants review. `$CAPTURES/README.md` links every one to its explanation and a rendered control. Only the display pairs ending in `-held` and `-shoot` show the same run resuming. A blank after readiness fails verification.

The rendered controls include [Shoot](replay/v22-shoot.png), [abort](replay/v22-abort.png), [media waiting](replay/v22-waiting.png), [media resumed](replay/v22-resumed.png), [early timer removal](replay/v22-early-timer.png), [timer held](replay/v22-timer-held.png) and [timer released](replay/v22-timer-released.png).

Before any camera trial, investigate the first menu attempt during shutdown, the external peer's decision, startup stalls, interrupt loss, media persistence, cache visibility, LCD scanout and physical power-off.

## V21 power requests around registration

**EOS 5DS 1.1.4 · Offline only.** The local package `build/prism-v21/5DS-114-v21-static-menu.BIN` is 245,280 bytes, SHA-256 `a9ddb0c5122f58b29ca3e460bb26516f1b23cfede92232e106859c4a14e170ce`. All eight files matched across four builds. The V21 application differs from V20 only in its version labels. The linker still reports read/write/execute segments.

The [timer hold](replay/v21-timer-held.png), [release](replay/v21-timer-released.png) and [early removal](replay/v21-early-timer.png) controls all preserve the CPU menu. The real owner decision, media persistence, early startup stalls, missed transfer interrupts, physical shutdown and LCD scanout remain open. Keep the private ROM and package local.

The [empty list replay](test_power_inbox.py) starts with no property records. It runs the Canon property lookup, construction, update and subscriber paths with a synthetic four-byte owner declaration. It queues the declaration before subscription, after token delivery, on either side of the subscriber link, or after return. The harness schedules one manager operation at a time. A request that arrives during subscription waits for the operation to finish.

> [!WARNING]
> **Blank display in both inbox captures.** The [before registration](replay/v21-inbox-before.png) and [before linking](replay/v21-inbox-link.png) cases both withhold the first display frame. Neither shows menu output. Compare the [ready display](replay/v21-display-ready.png). The subscriber trace distinguishes the two paths.

The [owner replay](test_owner_reply.py) observes the state 2 request. Only a separate state 3 update starts execution in the tested cases. An absent callback, silence and a state 2 reply each leave the transfer count at zero at the observation point. The harness supplies the owner, message order, hardware replies and acknowledgement delivery.

> [!WARNING]
> **Blank display in both owner captures.** The [silent owner](replay/v21-owner-silent.png) and [execute reply](replay/v21-owner-execute.png) cases both keep the first frame pending. The simulator recorded zero transfers in the first and one in the second. Compare the [visible control](replay/v21-display-ready.png). A blank after display readiness fails the suite.

### Running V21

From `platform/5DS.114`, set `ROM` to the private 1.1.4 ROM1 path and `PRISM_TREE` to the Prism checkout. Use Arm GNU 13.3 and Ghidra 12.2 for the build. The tests here used Python 3.13.4 with Unicorn 2.1.4. Keep the saved V14–V20 packages under `build`. Set `REBUILD` and `CAPTURES` to fresh directories.

```sh
make prism-v21 prism-v21-validate ROM="$ROM"
make prism-v21-test ROM="$ROM"
python3 -B phase4/build_v21.py "$REBUILD" "$ROM"
python3 -B phase4/test_v21_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

The [combined suite](test_v21_suite.py) replays the V21 package, including the new [display wake](test_display_wake.py), then verifies the archived V14–V20 suites. The new schedules comprise 120 registration cases, 180 owner cases and 12 GUI resumes. Reference captures include [Shoot](replay/v21-shoot.png), [abort](replay/v21-abort.png), [media waiting](replay/v21-waiting.png) and [resumed](replay/v21-resumed.png).

> [!WARNING]
> **Review every blank capture.** Open `$CAPTURES/README.md` after each successful suite run. The report lists each dark surface, its reason and a rendered control. Of 31 V21 images, 16 show a pending frame, including the [same-run pause](replay/v21-wake-held.png). The other 15 must show Shoot. The suite also checks 65 historical images, 21 of them blank. These counts cover CPU surfaces only.

Repeat `--compare` for more builds. Review all `LIMIT` lines. Never retry a transfer whose completion is unknown.

## From a blank frame to Shoot in the same run

> [!WARNING]
> **The left frame is blank.** The GUI was paused at the first frame wait while the property manager processed registration. Only after the simulator supplied the missing reply did the same GUI draw Shoot. A blank frame after that reply would fail the pixel check.

| First frame pending | Same GUI after the reply |
| --- | --- |
| ![Unpainted surface during registration](replay/v21-wake-held.png) | ![Shoot after resuming the same CPU and stack](replay/v21-wake-shoot.png) |

The simulator restored the saved registers, stack and pending wait. All 12 runs reached Shoot across ARM and Thumb entry, three display waits and two allocation outcomes. Six also reached Shoot when token allocation failed. A visible menu alone cannot establish shutdown readiness. This test models the context switch and replies and gives no evidence of physical LCD scanout.

See the [same-run replay](test_display_wake.py).

## Reading blank simulator screenshots

> [!WARNING]
> **Blank frame · display anomaly under investigation.** These 960×540 images show the simulator's uniform dark gray background (`#121212`). The replay deliberately withholds the first frame reply. No Shoot pixels have appeared. Matching this background verifies the stop point only. A blank frame after display readiness, or on a camera, remains an unexplained failure.

| First frame reply withheld | Separate run with all display replies |
| --- | --- |
| ![Blank frame before first paint](replay/v21-before-shoot.png) | ![Shoot after display readiness](replay/v21-display-ready.png) |

The 21 dark captures in V18–V20 (3, 7 and 11 respectively) are byte-identical. The harness reads the emulated CPU surface before writing each PNG. These are separate runs. The visible control does not demonstrate recovery of the stalled case. Neither image establishes LCD output.

| Dark capture names | Why the surface stayed blank |
| --- | --- |
| `before-shoot`, `pre-gui-normal`, `pre-gui-abort` from V18 | The GUI waited for the first frame. The two early shutdown runs kept it waiting through simulated task exit. |
| `before-services`, `ordered-wait` from V19 | One run lacked shutdown service setup. The other had created the file object and was waiting for registration. Both stopped before drawing. |
| `power-inline`, `power-worker` from V19 | The shutdown path ran while the GUI remained blocked, regardless of how the file service replied. |
| `busy-inline`, `busy-worker`, `cached-current`, `cached-inactive` from V20 | File and subscription checks ran without releasing the display wait. Their traces distinguish these states. The images alone cannot. |

## V20 file callbacks and cached shutdown requests

> [!WARNING]
> **Blank captures.** V20 adds the file-busy and cached-request captures while the display wait is held. No menu is visible in these four images. [See the frame comparison](#reading-blank-simulator-screenshots).

**EOS 5DS 1.1.4 · Offline only.** The local package `build/prism-v20/5DS-114-v20-static-menu.BIN` is 245,280 bytes, SHA-256 `3d4b226d4477e8f1d8bed758a75b8f2a40271f54ecd651c77ad620797d818e3d`. All eight files matched across four builds. The application differs from V19 only in its version labels. Keep the ROM and package local.

| New replay | Observation |
| --- | --- |
| [64 busy traces](test_file_busy.py) | The [file worker](replay/v20-busy-worker.png) cleared busy after the callback in 28 runs. It remained set through exit in 36 [inline runs](replay/v20-busy-inline.png). The flag alone cannot establish storage activity. |
| [48 requests cached before subscription](test_cached_power.py) | The subscriber ran during registration in all 48. Only the [current property](replay/v20-cached-current.png) generated a completion post for the cached request. The [inactive property](replay/v20-cached-inactive.png) had the same pixels. The harness supplied the cache and the normal execute event. |
| [36 abort timer schedules](test_inline_timer.py) | Four controls had no GUI hold. In 32 cases the GUI dropped its hold on the first wake after the timer reply. Half of those wakes ran with the retired object inaccessible. One transfer per case and no duplicate controller dispatch. |

| Waiting for the timer callback | GUI woke after modeled task retirement |
| --- | --- |
| ![Held request](replay/v20-timer-held.png) | ![Released request](replay/v20-timer-released.png) |

These are identical 960×540 CPU surfaces. The timer cases use the post-paint power fixture. The checks observe the GUI receive timeout and pending state independently of the pixels. Separate controls cover [early removal](replay/v20-early-timer.png), [delayed media](replay/v20-waiting.png) and [resumption](replay/v20-resumed.png).

### Running V20

From `platform/5DS.114`, set `ROM` to the private 1.1.4 ROM1 path and `PRISM_TREE` to the Prism checkout. Use Arm GNU 13.3 and Ghidra 12.2 for the build. The tests here used Python 3.13.4 with Unicorn 2.1.4. Keep the saved V14–V19 packages under `build`. Set `REBUILD` and `CAPTURES` to fresh directories.

```sh
make prism-v20 prism-v20-validate ROM="$ROM"
make prism-v20-test ROM="$ROM"
python3 -B phase4/build_v20.py "$REBUILD" "$ROM"
python3 -B phase4/test_v20_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

The [extended suite](test_v20_suite.py) runs the new cases and prior replay schedules on V20, then checks the archived V14–V19 packages in separate processes. It checks 25 current and 40 historical PNGs, rejects damaged copies of the eight current files and compares the application with V19. Repeat `--compare` for additional builds. Read all `LIMIT` lines.

A missing startup response can still stall before GUI startup. A missing interrupt after submission still leads to the Canon timeout and a termination request. Never retry an ambiguous transfer. The model cannot confirm physical switch delivery, persistence, cache visibility, LCD scanout or safe power-off. Keep testing offline.

Codex assisted with the V20 replay, package, captures and documentation under owner direction.

## V19 startup service availability

> [!WARNING]
> **Blank captures.** The first display reply was held in the service and power tests. The dark frame provides no evidence of successful menu rendering. [See the frame comparison](#reading-blank-simulator-screenshots).

**Offline only · EOS 5DS 1.1.4.** The complete local package at `build/prism-v19/5DS-114-v19-static-menu.BIN` is 245,280 bytes, SHA-256 `c67e743e7484d80d06a369429420fbbaf68382e1538be1c58d5fa4e40a335510`. The inner application differs from V18 by two version-label bytes. All eight files matched across four builds. Keep the private ROM and package local.

[The original GUI fixture](test_service_setup.py) can reach Shoot before supplying the shutdown services. The [startup replay](test_startup_services.py) now runs the original sequencer with its six-row table through the GUI producer. It executes the file constructor and queues the shutdown subscription while modeling unrelated stages, allocation, the property manager, task scheduling and client completions. All six orders of three replies reached Shoot in each entry mode. Withholding any one of them left the GUI queue uncreated.

| File service created, first frame pending | First paint after display replies |
| --- | --- |
| ![Waiting for the first frame](replay/v19-ordered-wait.png) | ![Shoot in the ordered startup replay](replay/v19-ordered-shoot.png) |

The [property replay](test_power_registration.py) consumes the six-property registration packet and verifies the token and subscriber links. Both [successful registration](replay/v19-registered.png) and [token allocation failure](replay/v19-no-token.png) produced identical Shoot pixels in separate runs. Eight [unavailable service cases](test_unavailable_services.py) stopped earlier, at six assertion boundaries and two allocation error logs. No GUI existed at these stops.

| Shutdown with a registered subscriber | Observed before any simulated timer expiry |
| --- | --- |
| [Inline file callback](replay/v19-power-inline.png) | 24 exits with one transfer each. File busy flag still set. |
| [Worker reply](replay/v19-power-worker.png) | 24 exits with one transfer each. Worker cleared the flag. |
| Reply withheld | 24 pending at the observation point. No transfer observed. |

The [shutdown replay](test_registered_shutdown.py) retains the file object, initial flags and token from the startup replay. Power requests enter via the registered subscriber. The fixture supplies the normal execute event, worker state and transfer interrupt. The older post-paint controls also cover [waiting for media](replay/v19-waiting.png), [resumption](replay/v19-resumed.png) and [early timer removal](replay/v19-early-timer.png).

### Running V19

From `platform/5DS.114`, point `ROM` at private ROM1 and `PRISM_TREE` at the local Prism checkout. The build used Arm GNU 13.3 and Ghidra 12.2. Replays used Python 3.13.4 with Unicorn 2.1.4. Keep V14 through V19 packages under `build`. Choose fresh output paths.

```sh
make prism-v19 prism-v19-validate ROM="$ROM"
make prism-v19-test ROM="$ROM"
python3 -B phase4/build_v19.py "$REBUILD" "$ROM"
python3 -B phase4/test_v19_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

The [extended suite](test_v19_suite.py) runs the V19 replays and the V14–V18 controls in separate processes. It checks 19 current and 21 historical screenshots, rejects damaged package copies and verifies input hashes. Repeat `--compare` for more independent V19 builds. Read the `LIMIT` lines on every run.

The replay stops short of complete Canon startup. Real queue timing, power events before subscription, busy flag lifetime, media persistence, transfer loss, cache visibility, LCD presentation and physical shutdown remain open. V8b remains the last camera evidence.

## V18 startup and shutdown before Shoot

> [!WARNING]
> **Blank captures.** The first display reply was held during the early normal and abort exits. Both retained the initial background. [See the frame comparison](#reading-blank-simulator-screenshots).

**Offline only · EOS 5DS 1.1.4.** All eight files matched across five builds. The local package `build/prism-v18/5DS-114-v18-static-menu.BIN` is 245,280 bytes, SHA-256 `c18909b1c761129c1cc41347555ef44dc0114ccc636353055905ef0ac6554d77`. The V17 and V18 applications differ by two version-label bytes. Keep the ROM and all build outputs local.

[The loader test](test_startup_chain.py) runs the packaged copy into a sentinel-filled destination, checks its bounds and continues from that copy into the GUI fixture on the same emulated CPU. [V18](test_v18.py) compares six status streams with the stock sender, each from ARM and Thumb entry. All 12 reached Shoot and completed one simulated shutdown. At nine pauses through 65,536 reads the loader had made no submission. Read 65,537 supplied readiness. The brief pulse and all-ones cases each triggered a store. Neither demonstrates peer acceptance. No timeout or retry was added.

| First frame still outstanding | Separate control with all three replies |
| --- | --- |
| ![Neutral CPU surface before first paint](replay/v18-before-shoot.png) | ![First Shoot paint](replay/v18-display-ready.png) |

[The first display test](test_first_display.py) stops at ring initialization, synchronization or the first frame. In each case the GUI is unready, the ML window is absent and the original wait callback is installed. The [early shutdown test](test_early_shutdown.py) keeps the GUI stopped. With modeled services available, all 12 combinations of entry mode, wait and shutdown route reached one transfer and sequencer exit. In 12 matching cases without the transfer interrupt, Canon's timeout led to a sender termination request. Treat the transfer as unresolved. The [normal](replay/v18-pre-gui-normal.png) and [abort](replay/v18-pre-gui-abort.png) captures from successful early exits both preserve the blank background.

| Replay | Captures |
| --- | --- |
| V17 startup controls | [ARM](replay/v17-startup-arm.png) · [Thumb](replay/v17-startup-thumb.png) |
| V18 delayed startup | [ARM](replay/v18-startup-arm.png) · [Thumb](replay/v18-startup-thumb.png) |
| After first paint | [Normal](replay/v18-shoot.png) · [Timer abort](replay/v18-abort.png) · [Early timer](replay/v18-early-timer.png) |
| Media delay | [Waiting](replay/v18-waiting.png) · [Resumed](replay/v18-resumed.png) |

From `platform/5DS.114`, set `ROM` to private ROM1 and `PRISM_TREE` to the local Prism checkout. Use Arm GNU 13.3, Ghidra 12.2 and Python with Unicorn 2.1.4. Choose fresh output directories. The [extended suite](test_v18_suite.py) needs the saved V14–V17 packages next to V18 under `build`. It runs full schedules separately from the shorter capture passes, rejects damaged copies and checks 21 PNGs. Repeat `--compare` for additional independent V18 builds or omit it when unavailable.

```sh
make prism-v18 prism-v18-validate ROM="$ROM"
make prism-v18-test ROM="$ROM"
python3 -B phase4/build_v18.py "$REBUILD" "$ROM"
python3 -B phase4/test_v18_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

Read the `LIMIT` lines even on a passing run. The simulator supplies task scheduling, power and media services, peer replies and interrupt timing. The screenshots are 960×540 CPU surfaces. Real service availability during startup, permanent peer loss, cache visibility, LCD presentation and physical shutdown remain open. V8b remains the last hardware observation.

## V17 shutdown after media returns

**Offline, 5DS.114 only.** The complete `build/prism-v17/5DS-114-v17-static-menu.BIN` is 245,280 bytes. Its SHA-256 is `023cec0f1f68954ea8832503cb596e95af053c551d727a66d71d2f4f7a727809`. Keep all eight files local. Physical power removal and LCD scanout remain unverified.

The [V16 controls](test_abort_resume.py) reproduce a stranded GUI stage and a timer that was removed before its callback ran. The first V17 candidate missed removal before the first GUI observation. The revised [guard](media_hold.h) requires the same abort service to be seen busy and then idle. It can hold one GUI record during display recovery. A 50 ms receive lets real input through while waiting for media. Timeout 9 causes another check without decrementing the queue. The guard checks identity again after window destruction and clears the copy before dispatch.

| Media busy after display recovery | After the file manager returned and shutdown exited |
| --- | --- |
| ![V17 waiting for media](replay/v17-waiting.png) | ![V17 after the controller reply](replay/v17-resumed.png) |
| Before normal transfer | Timer-driven exit during a sync stall |
| ![V17 normal shutdown](replay/v17-shoot.png) | ![V17 abort](replay/v17-abort.png) |

The [early timer capture](replay/v17-early-timer.png) shows the same 960×540 CPU surface. Each frame came from a separate checkpoint. The replay models scheduling, service delivery, peripheral responses and media. The pictures cannot tell whether the task exited.

From this platform directory, use the private ROM1, Arm GNU 13.3, Ghidra 12.2 and Python with Unicorn 2.1.4. Use a fresh capture destination. The last command runs the extended suite with saved V14 through V17 packages under `build` and a separately built V17 output directory. Omit the optional comparison argument if no second build is available.

```sh
make prism-v17 prism-v17-validate ROM="$ROM"
make prism-v17-test ROM="$ROM"
python3 -B phase4/test_v17_suite.py build "$ROM" "$CAPTURES" --compare "$REBUILD"
```

The [V17 replay](test_v17.py) exercises 20 timing combinations, 13 invalidations, both timer orderings, clock wrap, key delivery and missing replies. The [extended suite](test_v17_suite.py) checks damaged bundle copies, compares stock and packaged startup, runs historical replays and controls, and verifies eight PNGs. Expected limitations are printed explicitly.

**Open issues.** A missing timer and no observed media transition can still strand shutdown. Unlink and callback execution can overlap other work. Absence of a peer can stall startup. Loss of the separate interrupt after transfer still reaches the sender assertion. No resend, inferred completion or hardware test.

## V16 abort replies during a stalled display

**5DS.114 only, offline.** The 244,128-byte `build/prism-v16/5DS-114-v16-static-menu.BIN` has SHA-256 `b98f79beee66d87e30f7213d6acf009f2a8e3fa75ea48f60b5cfd064c7a4a561`. All eight files matched in four builds, including two from the pushed implementation. The LCD and physical shutdown remain unverified.

In [two V15 controls](test_late_replies.py) a controller or file manager callback reached a released sequence. [V16](abort_wait.h) leaves a recognized abort with a published sequence in the GUI queue during a silent display wait. It never reads the published sequence on that path. The stock timer can still finish the GUI stage. If a poll unexpectedly returns an abort, the GUI saves a copy until display recovery. Normal idle shutdown retains the V15 dispatch hold.

After display recovery, the GUI checks for one matching DryOS receiver and a consistent queue before reading the sequence. It rejects a busy file manager, a linked abort timer or an ambiguous lookup. The task scan is limited to 1,024 entries outside local interrupt exclusion. The timer walk is limited to 32 entries inside it. Neither limit measures real hardware latency. Absence from the list cannot exclude a timer already removed for delivery.

**Shutdown can still stall.** A timer spent on the media stage cannot advance the GUI too. If the display recovers while media is still busy, this guard can suppress the only remaining GUI request. No retry or acknowledgement is manufactured. A missing transfer interrupt still reaches the stock assertion path.

From the platform directory use the private ROM1, Arm GNU 13.3, Ghidra 12.2 and Unicorn 2.1.4. The first two commands use the saved V15 package. Use a fresh capture directory.

```sh
python3 -B phase4/test_late_replies.py build/prism-v15 "$ROM"
python3 -B phase4/test_media_return.py build/prism-v15 "$ROM"
make prism-v16 ROM="$ROM"
make prism-v16-validate ROM="$ROM"
make prism-v16-test ROM="$ROM"
python3 -B phase4/test_v16.py build/prism-v16 "$ROM" "$CAPTURES"
```

| XIMR pending before normal transfer | Sync pending after the timer-driven abort exited |
| --- | --- |
| ![V16 emulated Shoot window before transfer](replay/v16-shoot.png) | ![V16 emulated Shoot window after abort](replay/v16-abort.png) |

Both independent CPU surface captures show the same static frame. The [replay](test_v16.py) models service delivery, tasks, queue objects, media and hardware timing. No camera or card operation was performed.

## V15 shutdown scheduling and abort lifetime

**EOS 5DS 1.1.4 only. Offline experiment.** The complete package stays in `build/prism-v15/5DS-114-v15-static-menu.BIN` with seven supporting files. The 243,104-byte package has SHA-256 `f34286a600b287d4aab0bbbced1332d3a776dd0410d6662599bfc50b265fcaa8`. No camera or SD step.

Use the platform directory, the private ROM1, Arm GNU 13.3, Ghidra 12.2 and Unicorn 2.1.4. Use fresh directories for the build and the captures.

```sh
make prism-v15 ROM="$ROM"
make prism-v15-validate ROM="$ROM"
make prism-v15-test ROM="$ROM"
python3 -B phase4/test_v15.py build/prism-v15 "$ROM" "$CAPTURES"
python3 -B phase4/test_abort_lifetime.py build/prism-v14 "$ROM"
```

The last command is a negative control using the previous package. With timer delivery delayed until after V14's direct abort completion, the timer read released sequence memory. V15 leaves abort completion to Canon. A late timer can now run while the task is still alive in the tested case. A missing timer or an abort during file manager work can still leave the stock controller blocked.

For normal idle shutdown, [V15](deferred_post.h) uses Canon's per-task dispatch hold around the GUI post. It restores local IRQs and releases the controller mutex before resuming dispatch. [The queue replay](test_post.py) shows why masking IRQs alone was insufficient. [The package replay](test_v15.py) runs the stock post, task selection and mutex release with synthetic kernel objects. It models the context swap, media, persistence and peripheral timing. The guard also checks the watched queue generation before rereading sequence state and looks at the oldest eligible GUI records when more than 64 are queued.

| Normal shutdown before final transfer | Abort after the timer and task exit |
| --- | --- |
| ![V15 emulated Shoot surface during an XIMR wait](replay/v15-shoot.png) | ![V15 emulated Shoot surface after timer-driven abort](replay/v15-abort.png) |

The CPU surface stayed unchanged in both runs. LCD scanout, timing on the camera and physical shutdown remain unverified. The separate missing transmit interrupt still reaches Canon's assertion handler. V15 never retries the command or supplies a synthetic acknowledgement.

Codex produced the V15 changes, replay tools, captures and documentation with owner direction.

## V14 shutdown timing and transfer readiness

**EOS 5DS 1.1.4 only. Offline experiment.** The complete local package is `build/prism-v14/5DS-114-v14-static-menu.BIN` (242,656 bytes, SHA-256 `2699eea945b62a4fb2375b8f6756f5efd45827fd8c6cf1a008c1c2d706942f86`). Keep the seven verification files alongside it. No SD or camera step.

Use the 5DS platform directory with Arm GNU 13.3, Ghidra 12.2, the private ROM1 and Unicorn 2.1.4. Start with fresh build and capture directories.

```sh
make prism-v14 ROM="$ROM"
make prism-v14-validate ROM="$ROM"
make prism-v14-test ROM="$ROM"
python3 -B phase4/test_v14.py build/prism-v14 "$ROM" "$CAPTURES"
```

The [V14 guard](shutdown_guard.h) tracks an eligible lifecycle event across timed display waits. It remembers the queue slot, sequencer, task and queue. It checks for cancellation, replacement or an already completed GUI stage before dispatch. On abort, Canon's 400 ms timer gains one tick when armed. V14 waits at least 420 ms on Canon's clock before considering its own shortcut. A real display response can still resume ordinary dispatch.

A busy transfer gets up to 16 checks on existing GUI waits. The guard verifies the stock PIO sender, IRQ registration, semaphore handles, counts and ready bit. If still unavailable, V14 leaves handling to the normal controller. It rechecks after the 1 ms controller lock attempt. Local IRQ exclusion covers the final sequence checks and stock GUI callback, including the nonblocking post. The fast return in the sequence logger is required. This critical section still needs hardware review. These observations cannot reserve a future transfer.

[The simulator](test_v14.py) runs the stock abort timer, cancellation handler, transfer sender and installed assertion path. It models the kernel, scheduling, registers, interrupt arrival, media and persistence. Early and delayed transfer interrupts each let the sequencer finish exactly once. A permanently missing interrupt after transmission still reaches Canon's 30 s timeout and request to terminate the sending task. The port never fabricates a completion, resends the command or forces power off. Physical shutdown and LCD presentation remain unverified.

| Transmitter recovered during XIMR stall | Canon timer won during sync stall |
| --- | --- |
| ![V14 CPU frame before shutdown transfer](replay/v14-shoot.png) | ![V14 CPU frame after abort task exit](replay/v14-abort.png) |

Both 960×540 images are independent CPU surface reads. The unchanged static Shoot window remains in the outstanding frame.

## V13 idle shutdown

**EOS 5DS 1.1.4 only. Offline experiment.** The complete local package is `build/prism-v13/5DS-114-v13-static-menu.BIN` (241,504 bytes, SHA-256 `3343a9bf3dac4a756ffbf5b64c29b5126c4a31755fb533a8103a87f99c29c8d7`). Keep the seven companion files for verification. Neither LCD presentation nor physical power-off has been tested.

From the platform directory, use the same Arm GNU 13.3, Ghidra, private ROM1 and Unicorn 2.1.4 environment as V12. Use fresh output and capture directories.

```sh
make prism-v13 ROM="$ROM"
make prism-v13-validate ROM="$ROM"
make prism-v13-test ROM="$ROM"
python3 -B phase4/test_v13.py build/prism-v13 "$ROM" "$CAPTURES"
```

The [opt-in build](v13.mk) retains the passive Shoot window. Canon's idle controller normally calls `GUILock_ShutDownSyncTurnOffDisplay` before reporting GUI completion. [V13](idle_shutdown.h) allows the GUI alone to report completion after four consecutive 50 ms timeouts for the same outstanding stock sync or XIMR command. It requires a real queued shutdown event, a matching live sequencer stage, the sole idle controller under its mutex, no pending idle callbacks, an inactive history timer and no recording. V13 calls the stock GUI callback with mask `0x8000` once in the tested path. Other conditions retain the [V12 path](gui_wait.h). The timeout count is a heuristic. The display sender keeps its outstanding command and window.

[Packaged replay](test_v13.py) runs Canon request, execute and abort stages through command `0x180f` and the exit of the corresponding sequencer. The kernel, external property transitions, card operation, persistence services and transfer interrupt are modeled. The normal sequence waited for the file manager. The abort replay supplied its media callback before Canon's own timeout. The test with a missing independent transport interrupt reached Canon's IPC assertion. The GUI completion shortcut after initialization remains experimental. Cancellation, concurrent timers, other tasks, transport faults and earlier stalls can still prevent shutdown.

| Pending XIMR during shutdown | After abort with sync still pending |
| --- | --- |
| ![V13 shutdown replay](replay/v13-shoot.png) | ![V13 abort replay](replay/v13-abort.png) |

The two 960×540 CPU surface captures match byte for byte. The neutral root fill and the static Shoot frame remain in RAM while the display peer is silent. These pictures cannot show the LCD state or power rails.

## V12 cooperative GUI wait

**EOS 5DS with 1.1.4 only. Offline experiment.** The complete local package is `build/prism-v12/5DS-114-v12-static-menu.BIN` (240,224 bytes, SHA-256 `859182de82d17a82def27f540233886e1d36f8c99b4b4c3e921575c2d3c0ee7a`). Keep the inner `v12.bin` and the other six files with it for verification. No SD or camera step.

From this platform directory use the existing Arm GNU 13.3 and Ghidra environment with the private ROM1 file. Replay and capture require Unicorn 2.1.4. Use a new destination for each capture.

```sh
make prism-v12 ROM="$ROM"
make prism-v12-validate ROM="$ROM"
python3 -B phase4/test_v12.py build/prism-v12 "$ROM"
python3 -B phase4/capture_gui.py v12 build/prism-v12 "$ROM" "$CAPTURES"
```

[V12](v12.mk) retains V11's passive window. [gui_wait.h](gui_wait.h) temporarily replaces the stock RAM wait callback around an eligible post-init GUI dispatch. For this task's synchronous sender only, a 50 ms event wait gives Canon a chance to check for completion even after a lost wake. The interval bounds one wait. The transaction can still take indefinitely long. The original sender retains its packet, semaphore, status and index comparison. No forced completion or extra redraw is issued.

Only a validated suspend or abort actually received from GuiMainQueue takes priority. Ordinary messages ahead of it are copied and dispatched in order once the original handler returns. Window release also waits for that return. The backlog holds 64 records. A deeper queue, another task holding a needed lock, a foreign slot or a wait outside this callback can still stall progress. The callback changes shared RAM. Live lock ordering, timing and memory ownership require review. A peer that never completes still leaves the sender waiting.

[The replay](test_v12.py) drives both synchronous display stages and observes the shutdown notifications during the stall. The key-to-redraw action, kernel primitives, property consumer and display processor are modeled. The replay cannot establish that every shutdown participant finishes, that the camera powers off, or that the menu reaches the LCD.

![V12 Shoot from emulated GUI memory](replay/v12-shoot.png)

The PNG is the full 960 × 540 CPU surface from the packaged application over an opaque neutral test background. The capture utility can also replay [V10](replay/v10-shoot.png) and [V11](replay/v11-shoot.png) by changing the version and bundle directory. All three runs produced the same static menu. Capture SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.

Codex produced the V12 code, tests, replay captures and notes with owner direction.

## V11 passive static menu

![V11 emulator surface after a stock refresh](replay/v11-shoot.png)

Captured from the V11 package with a neutral test root using [the replay utility](capture_gui.py).

**EOS 5DS 1.1.4 only. Offline candidate.** The complete local package is `build/prism-v11/5DS-114-v11-static-menu.BIN` (238,560 bytes, SHA-256 `495c7f75db17a274c3c6a57af07bc2e90aa5695b62ab982d6c37fa696536194e`). The smaller `v11.bin` is for verification. Build output stays local. No deployment step or camera test.

From this platform directory use the existing offline Arm GNU 13.3 and Ghidra environment with the private ROM1 file. The replay needs Unicorn 2.1.4. On separate hosts, transfer all eight files as a unit. Use a fresh `PRISM_V11_OUT` for a repeat build.

```sh
make prism-v11 ROM="$ROM"
make prism-v11-validate ROM="$ROM"
python3 -B phase4/test_v11.py build/prism-v11 "$ROM"
```

[V11](v11.mk) reuses the V10 one-shot GUI profile. [The passive painter](passive.h) stages the same static Shoot panel after the original type-5 handler returns. It submits no display request and leaves the dirty flag alone. A later Canon refresh determines when it becomes visible. The panel uses the compositing flag at window offset +8 so the stock root redraw can cover the screen in one pass. Canon owns cache cleaning and presentation. No settings are read or changed.

- A 19,392-byte buffer holds up to 3,072 background runs with duplicate-row reuse. On overflow or busy startup V11 skips the panel. MENU, PLAY and half-press remove it quietly before forwarding the key. Restoration requires a clean, idle, topmost surface and preserves pixels that differ from the snapshot. The next stock refresh controls when the restored image appears.
- Suspend and abort skip restoration. The normal cleanup path releases the owned window under Canon's redraw suppression and preserves the previous nesting level. If ownership cannot be proved, cleanup avoids dereferencing a foreign node for removal. The original event still goes to Canon.
- [The replay](test_v11.py) checks the package through the GUI, protects the queue from writes during activation, and forbids access to the queue and pixels during shutdown. It traces Canon's notification send and separately invokes the supplied completion callbacks. DryOS services, consumer scheduling, root fill and peer behavior are modeled.
- **Remaining limit.** The stock loader and display waits are unchanged. A lost reply inside a Canon request can still stall the GUI before a shutdown event runs. No timeout, artificial acknowledgement or forced release is used. Physical shutdown, cache visibility, buffer lifetime and menu timing need independent review before a camera trial.

Codex assisted with implementation, analysis, tests and documentation.

## V10 static menu package

![V10 emulator surface after the initial submission](replay/v10-shoot.png)

Captured from the V10 package with a neutral test root using [the replay utility](capture_gui.py).

**EOS 5DS 1.1.4 only. Offline candidate.** The complete package is `build/prism-v10/5DS-114-v10-static-menu.BIN` (237,792 bytes, SHA-256 `ace4ed60007e44aa08b68be773644ce6b45d778dc255ef4cd9437b3e479d846b`). The smaller `v10.bin` is the inner payload used by the verifier. The build targets have no deployment step. Keep both files off cards pending hardware review.

From `platform/5DS.114` in the existing offline build environment, with `ROM` set to the private ROM1 path, use Arm GNU 13.3 and Python 3. The last step uses Unicorn 2.1.4 and can run on a separate host with the same bundle.

```sh
make prism-v10 ROM="$ROM"
make prism-v10-validate ROM="$ROM"
python3 -B phase4/test_v10.py build/prism-v10 "$ROM"
```

- [build_v10.py](build_v10.py) uses a temporary source tree and [v10.mk](v10.mk). The committed Shoot PNG, decoded palette and runs, core, package and symbol record are pinned. A different output in the destination fails the build. `PRISM_V10_OUT` selects a separate directory for a clean repeat.
- The V10 profile installs the guarded GUI override, removes the dispatch hook on the matching switch and leaves the ordinary application registry dormant. [v10.c](v10.c) calls the stock handler first on type 5. If its completion and the single-root screen checks pass, it tries once to show a static 720 × 480 Shoot window. The image is fixed. It cannot report current settings or navigate. The package has no dependency on external fonts or menu files.
- The [shared painter](static_menu.c) draws in the native clip through the stock RGB descriptor. V10 checks the display queue before writing. A store barrier precedes the dirty flag. Canon's normal sender performs the data cache clean. Suspend and abort request removal without a repaint. MENU, PLAY and half-shutter are candidate dismissal events and are passed through. Only the MENU code was exercised in the integrated key test.
- [test_v10.py](test_v10.py) checks the package, relocated startup, task switch, original GUI callback, window, cache instruction order, fallback and withdrawal. The host supplies kernel and memory services, unrelated startup calls, root fill, hardware state and peer replies. The test never inserts a menu call. The stock loader and display waits can still block indefinitely. A GUI shutdown event cannot interrupt a stuck send. LCD output, live ownership, timing and shutdown on hardware are unverified.

## Offline LCD packet replay

This test runs independently of every camera target. Nothing here enables physical output. It requires the reviewed V9 package with its symbol record, the pinned 5DS.114 ROM, Arm GNU 13.3 and Python with Unicorn 2.1.4. Run from `platform/5DS.114`.

```sh
make prism-lcd-fixture
python3 -B phase4/test_lcd.py build/prism-v9 "$ROM" build/lcd-test.elf
python3 -B phase4/test_present.py build/prism-v9 "$ROM" build/lcd-present.elf
python3 -B phase4/test_v7bc.py build "$ROM"
```

The first three steps are also available as `make prism-lcd-test`. For a split host set `PRISM_LCD_DIR` to a separate local directory during compilation and pass each ELF to Python. The last step needs the retained V7b and V7c directories. The optional fourth argument to `test_lcd.py` is a **new local directory** for seven simulated queue records. Keep these out of Git. Prism's `research/5ds/ghidra/Check5DSLcd.java` checks the records with selected Xtensa code from the same private ROM.

- [lcd_packet.c](lcd_packet.c) prepares a private copy from a caller-owned snapshot and an immutable surface. [test_lcd.py](test_lcd.py) compares every byte against output from five Canon setters. The host supplies the snapshot, I/O, allocation and kernel responses and redirects the argument to the stock XIMR wrapper only inside Unicorn. Each frame uses an independent queue setup.
- The linked menu produced six visible frames and a transparent close. The final record contains only the original layer. A delayed response, an allocation retry, a failed result and a withheld response exercise different paths. The ARM side can remain blocked. Neither rotation nor a zero result proves a completed draw.
- The private surface in this test is independent of the renderer. A real implementation still needs an ownership protocol for a stable frame, display replacement and cancellation, cache visibility, memory headroom, and evidence that the compositor has finished reading the surface. Physical controls remain disabled.
- [test_v7bc.py](test_v7bc.py) compares the original images with full delays. It checks state after the reordered marker and clear, relocation, cache routine return and the init wrapper with simulated services. The historical V7b incident remains unresolved. Keep both diagnostic packages off cards.

### Composition and reuse

[test_present.py](test_present.py) drives a separate entry in the ARM fixture. The host supplies serialized calls and stable source snapshots. The six V9 screens use binary alpha. A fully opaque menu pixel replaces the underlying pixel. A transparent one preserves all four bytes of the synthetic Canon input. The stock single-layer packet references only the private result. Partial menu coverage is unsupported and aborts preparation.

- The CPU can redraw its source after composition. In the reusable model, the display image stays protected until a successful matching reply **and** five ordered, matching tile completions. The horizontal input intervals are [0,256), [224,480), [448,704), [672,928), [896,960). No camera binding supplies these completion events.
- In the separate still test the first finished image stays immutable for the entire session. After a reply the CPU can prepare the next header for either stock output only if the proposed composite matches the held pixels. Close leaves storage pinned. This costs 2,073,600 bytes plus metadata and alignment beyond the CPU frame. The test assumes the caller owns the storage throughout.
- For cross-processor replay, give the presentation script a new directory as its fourth argument. Run Prism's Ghidra check on it with the extra argument `composed`. Repeat the Python invocation with the same directory and `--trace path/to/ghidra.log`. This compares every submitted record to the export and checks the input raster using the recorded tile intervals. The records and log remain private.

These exercises end at the mixer inputs. They cannot prove the device's last read, cache behavior, output color, timing or LCD visibility. Nothing here patches refresh on a camera.

### Static Shoot at GUI startup

This **offline-only** experiment uses Canon's native window manager and one existing 960 × 540 input. [test_gui_start.py](test_gui_start.py) feeds the stock type-5 initialization record through the V9 GUI body with synthetic kernel and subsystem replies. [test_static.py](test_static.py) models one call to [static_menu.c](static_menu.c) after the original handler returns, using the saved event type and GUI stack. It resumes the real loop through its next receive. There is no camera-side call site in V9.

From `platform/5DS.114`, use the pinned V9 build, private ROM1, GNU Arm Embedded 13.3 and a Python environment with Unicorn 2.1.4. Set `OUT` to a private scratch directory and `ROM` to the local ROM1 path.

```sh
arm-none-eabi-gcc -Os -Wall -Wextra -Werror -march=armv7-r -marm -ffreestanding -fno-builtin -ffunction-sections -fstack-usage -c phase4/static_menu.c -o "$OUT/static-menu.o"
arm-none-eabi-ld -N -Ttext=0x100000 -e static_menu --gc-sections -o "$OUT/static-menu.elf" "$OUT/static-menu.o"
python3 -B phase4/test_static.py build/prism-v9 "$ROM" "$OUT/static-menu.elf"
```

The fixture packs the previously verified V9 Shoot tab into 10,070 read-only bytes. The gallery generator uses simulated navigation before startup replay. No keys are sent to the startup path. The resulting window is static. It does not read or change settings. The callback paints just the clipped rectangle and marks the borrowed stock input dirty. A full root invalidation leaves the opaque window intact. Removal asks Canon to repaint the uncovered area. The test checks the original packet, the set/way cache clean and notification order on eight alternating submissions. The ELF is a test input only. The replay models the GUI handoff, root fills, memory allocation, OS and display peer. It cannot establish live ownership, cache coherence, shutdown timing or LCD visibility.

## V9 staged application

**EOS 5DS 1.1.4 only. Offline evidence.** The [isolated rules](v9.mk) redirect just the two startup calls in `boot-d678.o`. The [entry](v9.c) and ordinary ML worker use the same admission check in `src/init.c`. The normal application build has no V9 entry. The staged binary has no switch to install the ordinary hooks.

Use the [toolchain below](#reproduce) with the Prism relocation harness from `15ebdc15d` or later. From this platform directory, keep the private ROM local. The Python replay can run separately on a host with Unicorn 2.1.4 and the same ML sources.

```sh
make prism-v9
make prism-v9-validate
(cd build/prism-v9 && sha256sum -c SHA256SUMS)
make prism-v9-test
python3 -B phase4/test_v9.py build/prism-v9 "$ROM" --ordinary --gallery build/v9-frames
```

Set `PRISM_V9_OUT` for a separate bundle and pass the same path to Python. The gallery requires a new directory. [The builder](build_v9.py) uses an isolated source tree, deterministic version text and the ordinary console dependency. [Verification](verify_v9.py) checks the private ROM, fixed addresses, both ELF load images, the calls in the init wrapper, all four relocated branches, registry, replay symbols, footer and package. A different existing bundle is refused. All generated binaries stay in ignored build directories.

| File | Bytes | SHA-256 |
|---|---:|---|
| Complete `5DS-114-v9-application.bin` | 225,120 | `5c037d6bbcf22ecbc7bbf186a73c55b17d3e99d93d47f1b85f1c0edb49a2b5d8` |
| Internal `v9.bin` | 221,312 | `a26097f0b0b8a1ce0afc8a931bbdcf6ed280e660f40d13f27c2294437b109b80` |

### What runs by default

The standard outer loader still performs its identity checks and dual DIGIC exchange. The application reserves 252,160 bytes and leaves 880,884 bytes in the modeled user pool. After Canon init returns, V9 requests at most one 16 KiB worker with priority 30. A preexisting dispatcher or failed task request prevents progression. The worker waits 500 ms for the creation result, claims the run once, then waits 4,250 ms. It checks the reservation and all 15 task descriptors totaling 151,552 stack bytes. It takes two samples 250 ms apart.

Both samples must pass the stock system-object bounds, ML task identity and 15-slot admission checks. Each requires at least 8 KiB to the current stack base and 384 KiB reported free in the malloc pool. These are conservative V9 thresholds. Neither predicts peak usage, fragmentation or future allocations. The separate display-ready and slot words are recorded only in private RAM, without following the pointer. Success requests two 600 ms lights separated by 300 ms, starting around five seconds after worker entry. Failures produce no success signal. The shared lamp cannot establish why a check failed or whether the task returned.

### What runs in emulation

[The staged replay](test_v9.py) executes the packaged loader and the inner entry at separate boundaries. It resumes at the relocated stock Thumb cstart, checks the real descriptor stores and uses a separate stock constructor with a synthetic task slot. It permits only expected memory writes and checks rejection paths. Creation, scheduling and elapsed time are simulated. A missing peer stalls the loader. The harness bounds observation only.

With `--ordinary`, Unicorn separately directs the two staged calls to the ordinary hooks in the same linked bytes. This mode exercises the 21 callbacks, 15 tasks, private menu and teardown. Each task ran first in one of 15 rotations, with 225 balanced returns. The test reports overwritten stack bytes through the first waits and shutdown. It excludes interrupt frames and real kernel work. Actual controls, LCD ownership, storage, peak memory, shutdown and recovery remain open. Both links retain RWX segment warnings.

## Offline task core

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

The replay neither executes a Canon scheduler nor predicts actual task timing. The renderer touches only the private buffer. There is no full-system emulation, physical display output or SD readback. The ordinary application's candidate button numbers come from the 5DS.114 Thumb dispatch at `FE2FC7F8` and need physical confirmation. The full build uses `CONFIG_NO_BFNT` to avoid an unverified Canon font pointer.

## Application compile and link status

The standard 5DS.114 application compiles with Arm GNU 13.3.Rel1. In a clean LF checkout, use the environment above and run these commands from the ML root. The compile target builds the same inputs as the normal inner application link. The services, GUI, property and clock tests include `prism-phase4-platform-test` and check the local ROM. The GUI, property, clock, I/O and video tests also run isolated ML code under Unicorn.

```bash
export READELF=arm-none-eabi-readelf
make -C platform/5DS.114 -j4 prism-phase4-compile
make -C platform/5DS.114 prism-phase4-services-test
make -C platform/5DS.114 prism-phase4-gui-test
make -C platform/5DS.114 prism-phase4-property-test
make -C platform/5DS.114 prism-phase4-clock-test
make -C platform/5DS.114 prism-phase4-dispatch-test
make -C platform/5DS.114 prism-phase4-debug-test
make -C platform/5DS.114 prism-phase4-card-test
make -C platform/5DS.114 prism-phase4-io-test
make -C platform/5DS.114 prism-phase4-video-test
make -C platform/5DS.114 prism-phase4-engine-test
make -C platform/5DS.114 -j4 prism-phase4-application-test
```

**Both ELFs link with zero undefined symbols and no remaining relocations.** The compile target produced 112 top-level objects and zero compiler errors. The normal build also compiled the outer loader inputs. The linker initially reported 61 undefined names at 239 sites. After the first interface fixes it reported 45 names at 99 sites. File operations reduced that to 33 at 67 sites and memory services to 23 at 37 sites. The startup flag and GUI queue brought the count to 21 at 33 sites. Dialog support reduced it to 15 at 26 sites, then property registration and cleanup to 13 at 24 sites. The three read-only getters brought the count to 10 at 18 sites. Calendar reads reduced it to nine at 13 sites and date timer cancellation to eight at 12 sites. The dispatch slot and trampoline reduced that to six at ten sites. Console output brought it to five at nine sites. Excluding the unused bootblock writer left three at seven sites. The cached EDMAC reader replaced five generic read sites. Omitting unused ENGIO write wrappers removed the last two. The RWX segment warning remains. This port no longer builds TCC.

### Ordinary application checks

The [application audit](check_application.py) checks both ARMv7-R ELFs against their flat files. It checks the exception index, firmware signature, embedded application, transfer, footer and XOR. It also checks the GUI override, 15 tasks, 21 initialization records and 127 property records. The reviewed build has a 220,352-byte core and a 224,256-byte package. Version strings, time and host identity can change sizes and hashes across builds.

The ordinary startup reserves 251,136 bytes from the synthetic DryOS user pool. The remaining 881,908 bytes exceed the compiled floor of 524,304. Registered task stacks total 151,552 bytes. Runtime heap pressure, Canon allocations and scheduler capacity remain unmeasured.

The [ARM replay](test_application.py) executes the linked entry through BSS clearing and four relocated branches, stopping at the first cache call. It resumes separately at the ML creator and initialization wrappers. The replay runs the GUI prologue to its first receive separately. The GUI signals readiness after `gui_init_end` once the queue handle is valid, independently of its first button event. The original 50 × 50 ms event wait still gives SET time to arrive. A released screen, missing or misaligned descriptor or missing bitmap gets at most 50 × 100 ms of requested sleep. This five-second limit is provisional. A missing GUI, lost surface, different hook owner, full task table, zero or odd task handle leaves ML off. All thirteen cases preserve Canon's simulated result. The wrapper requests a 16 KiB stack for `ml_init` only when the prerequisites hold.

The [worker replay](test_worker.py) enters the linked `ml_init` separately with private DryOS task state. Its 42 scenarios exercise card routing, SET policy, semaphore errors, capacity checks, shutdown and failures at every task launch. It substitutes font loading, event notification, menu, debug, configuration, callback bodies and task creation. The success case checks all 21 callback entries and 15 task requests. A separate allocator case runs ML bookkeeping and Canon heap code on a private 640 KiB arena with lock calls simulated. It checks guard bytes, accounting, release and bad memory reports. It also checks startup DMA selection and accounting with simulated pool reports and backend returns. The 5DS leaves the stock power policy intact and admits the worker at most once per boot.

The [callback replay](test_callbacks.py) runs the 21 linked initialization routines in order, including menu construction, two display allocations and a registration request for 101 unique property IDs. The ordinary application wraps semaphore and queue creation so a failed handle can stop even a void callback sequence. The test checks 43 injected failures before task creation. OS calls, file inputs, memory fills, the font result and task creation are simulated here. The property manager never delivers live data.

The callback sequence requests 1,047,764 bytes before font storage, guards and OS overhead. Two 960 × 540 byte buffers account for 1,036,800 bytes. A separate run uses ML allocator selection with a private 640 KiB Canon heap and simulated AllocateMemory reports. With 768 KiB or 1,280 KiB available in the second pool, zero or one display buffer fits. The worker aborts and restores that pool. The earlier arenas and menus retain 10,788 bytes in the test heap. At 3 MiB both buffers fit. These scenarios do not measure live headroom. Already published resources and registrations can survive later failures.

The [font replay](test_fonts.py) runs the linked worker through the real ML font loader with synthetic allocations and FileIO responses. Use a checkout with `data/fonts`. On the 5DS the five bundled RBF fonts are required in `ML/FONTS`. They use contiguous maps and character IDs 32 to 159. The large font supplies the fallback. The port skips optional bitmap.bfn loading. Both drives passed with byte-for-byte glyph checks. Eighteen failure cases tested malformed headers, invalid widths, short reads, missing files, open errors and allocation failures. The worker stopped before menu initialization and released staged font data. A failed load is latched for that boot.

The task table holds 119 entries on this firmware. The stock startup code sets the limit at `FE0EE33E`. The RAM task routines use the table at `467C`, count at `4644` and limit at `46B0`. Capacity checks are snapshots. A failed launch disables ML and stops further launches. A 5DS task starts in a wrapper that waits for the whole batch. On a failed launch or shutdown the wrapper returns before calling the task body. On success the worker releases all 15 wrappers after the existing 500 ms delay. Property deliveries after disablement still acknowledge Canon and skip ML handlers. This does not undo earlier callback effects or prove DryOS reclaimed the tasks.

The [settings replay](test_settings.py) exercises the linked read-only loader on both drives. The 5DS reads optional `ML/SETTINGS/magic.cfg` up to 16 KiB. Only `menu.first` (−1 through −10) and `menu.upside.down` (0 or 1) apply. Unknown assignments are ignored. Invalid or duplicate supported values reject the entire file. Presets, MENUS.CFG and autosave remain disabled. The loader counts candidate .mo or .MO filenames with stems up to eight bytes across at most 128 directory entries. Counts in `startup_inventory` are diagnostic. It neither opens modules nor modifies LOADING.LCK. TCC and external module execution are excluded. The application check rejects low-level FileIO writer imports and the replay verifies that ML rejects writable opens and write requests. Canon can still use its own storage services.

For separate tool hosts, run `make -j4 prism-phase4-application-check` here. Copy the matching `build/autoexec.bin`, `build/magiclantern.bin` and `build/application.json` to the replay host. The JSON binds both binaries to this build. Run the following with Unicorn and the same local ROM, from this platform directory. Keep all outputs local.

```sh
set -e
for name in identity application worker fonts settings callbacks queues tasks \
            screen display delivery menu teardown integration interfaces dual cycles
do
    python3 -B "phase4/test_${name}.py" build "$ROM"
done
```

The ordinary build passes the firmware base to the assembler. Six optional exports lacked both callers and providers. The 5DS Makefile skips their forced linker requests. Restoring those requests with the same objects produced identical application bytes. A real unresolved call still failed. No external modules were tested.

### Task synchronization

The [queue replay](test_queues.py) runs the stock ARM veneers and low RAM Thumb wrappers. It models the kernel and assertion handler. Queue creation owns one four-byte word for each requested slot. A kernel result of −2 becomes 13 on post and 9 on receive. A wait result of −4 becomes 11. Timeouts in milliseconds are converted to seconds and nanoseconds. An invalid handle can reach a Canon assertion before returning 7.

The 5DS initializes both one-slot redraw queues and the shooting lock before publishing the task batch. Duplicate repaint requests need only one pending word. Producers check the release gate and shutdown. The shooting task gives up its lock before each queue wait. Live View uses the existing timed wait on this port and no longer creates an unused vsync queue.

The [task replay](test_tasks.py) collects the 15 requests from the linked initialization worker and enters each task through the release wrapper. Each uses its requested stack with unmapped gaps. Four rounds alternate traversal order, checking the first and subsequent idle waits. The clock crosses a simulated 20-bit wrap. The 5DS audio meter returns zero. The generic meter addresses at C0920110 and C0920114 remain unverified and unmapped.

The replay posts duplicate redraws, consumes each queue separately, injects failed waits and checks a 50 ms backoff. It also exercises a cancelled focus request, a failed notification mutex take, shooting lock failures and shutdown while reacquiring the lock. All 15 tasks return with balanced stacks after shutdown with both queues and three signals pending. The independent Canon GUI loop retries invalid handles and failed receives after 20 ms. It forwards one event to a simulated handler, skips stale data and avoids counter underflow.

These are bounded, cooperative runs with simulated kernel services. Preemption, actual wait durations, active capture, camera display timing, live property delivery and resource reclamation still need verification.

### Display ownership

The [stock screen replay](test_screen.py) runs the 5DS.114 initializer, surface constructor, compositor setup, four posted refresh attempts, a failed message allocation and teardown. Each 960 × 540 allocation places a 28-byte MARV descriptor immediately after the pixel block. The RGBA source at DB5C uses four bytes per pixel. The YUV pair at DB60 and DB64 uses two bytes per pixel and separate opacity planes. DB68 selects the next output. These are Canon resources.

The stock refresh copies the source and destination descriptors into the 768-byte context at 5BB18, then copies that context into a message. The pixels stay in the original allocations. Teardown clears DB58 and DB68. The descriptor slots and retained test messages still contain old addresses.

`UpdateOSDVram` (FE594A9E) supplies pixel and opacity addresses twice. The stock queue path (FE553830) posts commands 15h, 15h and 00h across two objects. FE553944 takes the semaphore at each object's +14h. Running FE52FC1C and FE52F780 separately reaches the corresponding give. The replay checks each pair at the kernel veneers. It supplies queue transport, wait results, logging and allocation. It cannot establish callback order, scanout, or release of an ML layer.

A failed compositor allocation, post result 1 or take result 1 still permits rotation. Never treat DB68 or the wrapper return as a release signal. Before enabling physical output, establish an independent layer and a completion event for that exact frame. On replacement or shutdown stop submissions, drain outstanding work, restore the original selection only if the display instance is unchanged, and verify stock playback and menu redraw. The current renderer never attaches a layer.

The [5DS renderer](../display.c) treats the live screen flag, MARV header and pixel address as readiness evidence. It checks the descriptor signature, format, dimensions, trailing PMEM address and placement after the pixel block. The address filter excludes low memory and addresses outside the low RAM and cache alias windows. These checks cannot prove that memory is still mapped. Only the ML indexed canvas is exposed for drawing. The real and idle accessors share its 720 × 480 viewport at (120, 30) in the 960 × 540 image. The 5DS has no XOR-derived idle buffer. Full clears affect that private canvas. The application object audit rejects imports of `XimrExe` and `bmp_vram_info`.

On demand, the redraw task requests a 2,073,600-byte private RGBA frame with ML guard accounting. It keeps the allocator's preferred reserve and excludes temporary shooting pools. Allocation failure leaves the request pending for a 500 ms retry. The task takes the drawing lock with a 20 ms timeout and checks the screen and cancellation between rows. A new request during conversion remains pending. Display loss, replacement and task exit retire the allocation. No code submits the frame to Canon. A verified layer handoff, completion signal and recovery path are still needed.

The [display replay](test_display.py) runs the linked redraw and notification tasks with simulated OS services and read-only Canon descriptor pages. It checks all 518,400 pixels against an independent pattern, transparent clearing, clipping, invalid surface metadata, allocation pressure, lock contention and mid-frame changes. It also checks a complete frame rendered with ML's bundled fonts. To export the simulated notification to a new PNG, run `python3 -B phase4/test_display.py build "$ROM" --preview build/notification.png`. The file contains the private frame only. Thread preemption, display timing, physical scanout and camera memory headroom remain untested.

### Property delivery during redraw

The [manager replay](test_delivery.py) runs the linked registration call, the stock event 3 consumer, notification at FE34D714, cleanup at FE4661F4 and event 5 completion. It checks the 101 unique subscriptions, linked callback and saved token, cached delivery without a pending request, and a single acknowledgement per pending update. The property records, allocation, queue transport and completion service are fixtures. No camera property is written.

The test pauses the linked redraw task while it owns the drawing lock. It switches to a separate stack, delivers one of 12 display properties and resumes the same conversion. It checks all 28 handler entries in table order, a single refresh after the last handler and a single cleanup. During delivery the output is read-only and the indexed canvas must remain unchanged. The redraw task drops stale work, retains a pending refresh and reconverts all 518,400 pixels. This also covers five updates in succession and a callback at the final validity store.

Checks include cached HTP, early GUI state with the task gate held, invalid buffers, truncated video mode, byte-sized ALO fields and unrelated updates. The 5DS output callback skips synthetic GUI events. Live View changes leave the audio hardware alone. Shutdown request 0 and abort 1 cancel ML work without LEDs, delayed calls or settings writes. The redraw task retires its own frame and late notifications receive cleanup without dispatch.

The [shutdown replay](test_teardown.py) covers all 15 tasks with the menu open. The renderer retires its private allocation. The menu trees, callback arenas, indexed canvas, mirror, fonts, two queues, two recursive locks and 15 semaphores remain boot-scoped. Keep the token available for late cleanup. No verified unregister, join and handle destruction sequence permits an in-place restart. A second startup worker is ignored. Layer submission stays disabled.

### Menu entry and exit

The [menu replay](test_menu.py) starts the linked menu, menu redraw and conversion tasks with separate stacks. It restores the five named font metrics alongside the RBF tables. It checks a queued redraw while closed, independent queue and property histories, and cancellation before the first open request is consumed.

An open or close request records the desired state. The menu task wakes the painter using the one-slot redraw queue. A transition invalidates the current frame until the painter has acquired the recursive bitmap lock and drawn or cleared the private canvas. A busy first acquisition has a 20 ms timeout. A pending transition can retry at the next 500 ms queue timeout. A failed unlock stops the painter and blocks further conversion. The 5DS path leaves the date timer, card LED and Canon front buffer alone and avoids the synthetic GUI redraw on close.

The test pauses the converter halfway through a frame and runs both menu tasks while the lock belongs to the converter. It checks entry, dismissal, stale work, a full queue, a blocked redraw, an unlock failure, half-shutter, display loss, mode change, playback, a Canon warning and shutdown. SET, wheel, Q, MENU and erase events go directly to the ML handlers. The tests make no claim about physical buttons or shooting functions.

#### Menu frames

The linked 5DS application drew these 960 × 540 frames in private memory with bundled ML fonts. The replay supplied the day, task scheduling and key events. The build text comes from the temporary build container. The camera LCD was never driven.

| 1 · Development warning | 2 · Help after SET |
| --- | --- |
| ![Magic Lantern development warning](menu-preview/warning.png) | ![Help and shortcut rows](menu-preview/help.png) |
| **3 · Shoot tab** | **4 · Shoot Preferences after Q** |
| ![Shoot tab with Shoot Preferences selected](menu-preview/shoot.png) | ![Shoot Preferences list with one picture selected](menu-preview/shoot-preferences.png) |
| **5 · Focus** | **6 · Prefs** |
| ![Focus tab and Live View warning](menu-preview/focus.png) | ![Preferences with Lens Info Prefs selected](menu-preview/prefs.png) |

| 7 · After MENU | What the replay verified |
| --- | --- |
| ![Transparency grid after menu dismissal](menu-preview/closed-grid.png) | All 518,400 pixels in the [original frame](menu-preview/closed.png) were transparent black. The checkerboard marks transparent pixels in this inspection view. Restoring Canon’s physical display remains unverified. |

Run `python3 -B phase4/test_menu.py build "$ROM" --gallery build/menu-frames` with a new output directory to reproduce the gallery. The test checks full-frame hashes for Shoot, Shoot Preferences, Focus and Prefs. The two screens showing build metadata can vary across builds.

### Platform identity

The ordinary loader compares the ROM product word at `FE141674` with `80000382` and all six bytes of `1.1.4\0` at `FE0EEB74` before entering C. This supplements the existing firmware signature. The diagnostic paths retain their original code. [Identity replay](test_identity.py) enters the packaged loader in both instruction sets and stops at C startup or the stock entry. This checks routing on readable ROM pages, without running stock startup on a mismatched model.

The replay also checks the stock literals behind the shutter button, BV control, display request, current GUI mode and display descriptor. It compares the daylight matrix with the 5DS entry in the DNG table. The 21 event codes, exposure limits, rating and sleep interval remain review values. Freezing them detects edits but cannot confirm their live semantics.

### Startup to task entry

[Integrated replay](test_integration.py) keeps the linked core, BSS, GUI state and dispatch hook across the cache and synthetic Canon init boundaries. A separate private copy of the stock Thumb constructor at `80001747` receives each request through a supplied free slot and stack. The worker takes argument zero. Each application task receives its 20-byte registration record through the common gate, then gets the word at record +16. Entry points in the linked image use ARM state.

The constructor stores entry, argument, stack base, size, self and saved context at offsets 12, 16, 28, 32, 48 and 80. The initial 64-byte frame is aligned down to eight bytes with Thumb PC `80001723` and CPSR `F3`. Check the worker's 16 KiB stack and 15 separately mapped stacks (151,552 bytes combined) for an intact low 64-byte guard through their first waits. Replay supplies the worker stack separately from the constructor scratch space. Slot allocation, preemption, actual free heap, stack peaks and scheduler capacity remain unmeasured.

### Input and card boundaries

[Interface replay](test_interfaces.py) resumes one linked GUI loop at each queue receive. Two synthetic erase events open and close the same menu shown by the [menu tests](test_menu.py). It checks the private frame on each transition, drops an invalid type and an internal negative key, then observes playback at the Canon handler boundary. The result covers the supplied numeric events only.

A memory backend below the stock file wrappers checks a 769-byte payload on A and B through create, write, close, reopen, read and close. The harness rejects short counts, write/read errors, failed close and same-length corruption. No filesystem, card controller, write support in the application or physical persistence is implied.

### Dual DIGIC dependency

[Transmit replay](test_dual.py) runs the matching ARM path in the pinned 5DS ROM from FE025A70 through FE0297A8 to FE029110. The ordinary loader does the same poll of D0034020 bit 4 and writes 00020040 to D0034014 once. It then clears D20C0084 and transfers to the copied core after the second cache boundary. Tests use private register pages and intercept both cache calls. They stop at the core entry.

With bit 4 clear for 16 polls, both paths were still waiting. The limit is in the test only. No acknowledgement, actual processor state or recovery from a stalled peer is established. Changing the wait or skipping the send requires independent evidence of a safe return path.

The application audit rejects explicit ML RPC symbols. The build excludes foreign boot fixups and master mode. Keep image-engine changes, frame submission, transfers and raw capture off. The presence of the ordinary property registration function or DMA-capable allocation does not identify a remote processor. No claim about indirect stock dependencies follows from these guards.

### QEMU scope

Run `python3 -B phase4/check_qemu.py /path/to/qemu-eos` against Git revision `4b667a1d3c08ab7a55835d15ddbd884fa754946d`. The check reads tracked objects only. A LIMIT result documents coverage gaps. Another revision requires a new review.

* No 5DS profile was found in `hw/eos` or `magiclantern/cam_config`. The 7D2 and 7D2S profiles are separate machines with different current-task addresses. DIGIC 6 defaults to one CPU. CPU1 creation requires more than one.
* The D0034020 case in `hw/eos/eos.c` returns random data. A lucky bit 4 could release the loader without a peer. No explicit switch cases for D0034014 or D20C0084 were found there. Generic MMIO handling cannot establish delivery.
* Historical dumper change `b1ee727bc76a468c1a114d582c18e6aa5f1d8a3b` reports a 5DS bootloader test of SD selection (drive 2). The change supplies no coupled machine, trace, CF validation or full application result.

The deterministic [loader tests](test_dual.py) exercise the known CPU instructions. A complete emulator would also need measured peer transitions, cache behavior, interrupts, display ownership, button routing and card controllers. No substitute camera model was booted.

### Cold starts and remaining checks

[Cycle replay](test_cycles.py) starts with dirty BSS in a fresh machine each time. Five starts with an occupied hook, missing GUI, released surface, lost surface or full task table stop before worker creation. Each is followed by a healthy run. Six healthy runs including the baseline produced identical inventories of initializers, allocations, synchronization objects and tasks. All 90 task returns balanced their stacks with guards intact. Same-boot relaunch remains blocked.

| Boundary | Observed offline | Evidence still needed |
| --- | --- | --- |
| Loader | Exact identity, package copy, transmit ordering and core entry | Independent cold starts, actual peer state and cache behavior |
| Startup | Reservation, task frames, first waits and shutdown | Free task slots, peak pool and stack usage, concurrent exits, subscription lifetime |
| Display | Private redraw and clearing, stock callback arguments | A dedicated layer, frame completion and return to an unchanged Canon screen |
| Input | Queued erase events, filtered internal codes and forwarded playback | Actual button IDs and stock controls through playback and menu exit |
| Storage | Read-only application and memory-backed wrapper comparisons | Owner verification of complete saved files, normal shutdown and clean restart |

The latest [menu gallery](#menu-frames) remains representative. A fresh render matched six PNGs byte for byte. The warning and Help images differed only on their build timestamp and host line. No camera screen was captured. Keep both Phase 4 images off cards. The latest hardware evidence is the [V8b power-on marker](../README.md#v8b-delayed-worker).

### Engine mirror

The [5DS reader](../edmac-readonly.c) accepts aligned 32-bit reads in D0000000–D005FFFF only when RAM A6E8 holds 41D80000. The ENGINE_MIRROR descriptor at FEA09AF8 reserves 60000 hex bytes. Stock Thumb FE416614 masks to 19 bits, a larger window. ML checks the window before using one snapshot of the pointer. Failure returns all ones, which can also be a valid cached word.

[Replay](test_engine.py) compared flags, start address and packed length for 26 channels against the stock reader with synthetic, read-only mirror data. FEA35354 supplies the channel bases. The generic live state, current pointer, routing and geometry helpers are excluded. The port omits the ENGIO writers, vignetting task and gain overrides. Both gain getters report unity. No live register access or DMA transfer was tested.

Canon's DisablePowerSave call at FE112176 also identified the variadic event dispatcher at FE4658AE. The old FE465806 binding was inside semaphore setup. The [service replay](test_services.py) checks lookup failure and argument delivery to a synthetic handler. It never invokes a real named event.

### Card and partition access

The ordinary 5DS application uses Canon FileIO. Its only references to `sd_device` and `fsuDecodePartitionTable` came from the optional bootblock writer. The platform selects `ML_BOOTFLAGS_OBJ = n` and rejects restore after format, boot flag changes and the bootblock object. Neither raw binding is exported. The raw writer assumes an array and would interpret the SD controller handle as a second device.

[The ROM replay](test_card.py) runs the stock SD constructor and first-partition reader with a synthetic device and guest-read-only sector. FE2F3340 stores the device pointer at 13448. The read callback uses 1344C for a controller handle. Both CF and SD callers use FE2BF276, where decoding starts inline at FE2BF2E4. This routine updates the device record and cannot substitute for ML's two-argument partition decoder.

The tests exercise FAT16, both common FAT32 types and type 07, missing devices, allocation failure, short reads, bad signatures and unsupported types. An extent beyond capacity logs a warning yet returns zero. A successful return alone cannot validate partition bounds. The test simulates the controller, CF callback, allocation, synchronization and logging. It never accesses physical cards.

The [ML path fixture](test_card_paths.c) tests the ordinary dual-slot logic with simulated directory and file results. ML paths use the card containing ML. DCIM paths follow Canon's shooting selection. Explicit drive paths retain their prefix. On 5DS, a single ML directory wins. With two ML directories, exactly one card must have `AUTOEXEC.BIN`. No directory or an unresolved tie stops ML before it opens fonts or settings. Canon boot priority remains unverified.

The 5DS port hides the preferred-card control and omits its write request. A missing, malformed or unknown selection leaves the last valid drive unchanged. DCIM suffixes use at most five payload bytes and a terminator. Offline checks rejected a wrong path, acceptance of a short selection and a read past the reported suffix length. No physical media or live property delivery was tested.

### Task dispatch

[The replay](test_dispatch.py) builds one task using the 5DS.114 constructor at 80001746, the ARM veneer at 80006DD8 and the Thumb context builder at FE0F782C. A synthetic free list and stack replace the live system. The saved PC is 80001723. The dispatcher at 80000836 calls the slot at 46EC with the reason, previous task and next task. The [compiled ML hook](test_dispatch.c) uses one inert test mapping for the real GUI entry.

The test checks that only the matching task entry changes, that the trampoline passes the original argument and that an occupied slot, a late call and invalid frames leave the task alone. Interrupt helpers, the final context switch, task body and teardown are simulated. No scheduler or live GUI runs. The separate task core has no dispatch hook.

### Debug output

[The assertion fixture](test_debug.c) links ML's `snprintf` and the normal assertion handler. [The replay](test_debug.py) executes the stock bounded formatter, console formatter, stream callback and flush against synthetic RAM. ML's `uart_printf` name refers to the console function at FE465788. Stock calls include FE0A3820 and the formatter's own error path at 80007284 via the ARM veneer at 80006FCC.

The checks cover register and stack arguments, literal percent signs, the 511-byte message limit, trace space, a non-writable stream and a failed write. The console can return a positive character count even on a failed flush. The test checks the bytes and stream error separately. Locks, the device write, task name, stack trace and crash request are simulated. No physical UART route or live assertion handling has been verified. Crash logging and the Canon assertion hook remain disabled.

### File and memory tests

The 22 bindings are confined to the ordinary application. [The service table](services.py) pairs each symbol with stock 5DS.114 call sites. The object check verifies 47 new BL or BLX destinations and the Thumb bits or ARM veneers. [The ROM replay](test_services.py) executes the selected wrappers from the pinned local ROM. Lower-level file operations, locks, cache maintenance and resource callbacks are simulated. No card or camera is connected to the test.

- The stock sequence at FE0AEBFA creates, writes, closes, opens, reads, closes and removes the same file. FE4D4110 uses the 64-bit seek wrapper with the offset in R2/R3 and the origin on the stack. The test exercises A and B paths, short transfers, failure returns, file size and directory iteration.
- The stock heap runs on a synthetic 4 KiB arena. The test checks block splitting, exhaustion, accounting and coalescing. The DMA pair at FE0CB92A and FE0CB968 returns a 32-byte-aligned alias and recovers the original allocation for release. The selected allocation path returns zero on failure.
- The suite dispatchers use three slots starting at 5440. Tests check callback arguments, empty and two-chunk lists, and ordinary chunk addresses. Actual allocation ownership, scheduling, concurrent timeout behavior, ring buffers, cache coherence, media integrity and lower-level card access remain open.
- [The ML caller fixture](test_io.c) links the buffered read path and tests the suite logic with synthetic responses. It checks short reads, EOF, errors, invalid counts, failed allocations, empty or undersized chunks, matched release and a callback delivered after a timeout. The shared allocator now bounds the fallback index when SRM is unavailable.

### GUI and dialog tests

The eight resolved names include ML's own `_set_at_startup` flag, which is needed even with preset menus disabled. The remaining seven are firmware bindings. They affect the ordinary application only.

- [The ROM replay](test_gui.py) executes `GUI_Control` and the stock producer. It checks the four words of a 16-byte event, the queue pointer and count, and wrap at 0x401 entries. It follows a synthetic SET event through the first GUI handler to the button dispatcher.
- The replay runs the Canon creation, dispatch, redraw and removal paths with simulated allocation, locks, event delivery and drawing. A 5DS.114 controller occupies 24 bytes. Dispatch uses its first two words as the callback and private object. Removal restores the previous controller and clears the signature.
- Canon stores the Live View creation result before testing the error bit. The replay reproduced a value of 5 in that slot. [The compiled ML fixture](test_gui.c) checks dialog ownership and rejects invalid pointers, types, callbacks and windows. On this model ML skips redraw if the Live View object fails validation.
- Two temporary builds verified the checks. Substituting the movie guide callback for `PlayMain_handler` failed the platform check. Removing the Live View handler comparison caused the ML fixture to accept a playback dialog and fail its test.

These checks cannot establish object lifetime during concurrent changes, physical key mapping, real queue timing or display output. No Phase 4 camera run has taken place.

### Properties and custom functions

The 5DS port receives these settings through the existing ML property dispatcher. It has no setters for them. Property writes stay disabled.

| Setting | Property | Payload and behavior |
| --- | --- | --- |
| Auto Lighting Optimizer | `0x8000003D` | Three bytes. Read the effective mode from byte zero, range 0–3. Default to off until a valid value arrives. |
| Highlight Tone Priority | `0x8000004A` | One aligned 32-bit word, 0 or 1. Default to 0. |
| Mirror lockup | `0x80000047` | One aligned 32-bit word. The menu contains 0, 1 and 3–7. Missing or malformed input gives −1. Only a confirmed 0 allows ML's normal release path. |

[ROM replay](test_properties.py) follows the registration packet from a stock subscriber to the token callback and an initial value delivery. It checks cleanup for a pending property, a late cleanup and the three display handlers against the ROM menu tables. Allocation, queues, lookup, windows and scheduling are simulated. The [compiled fixture](test_properties.c) links ML's dispatcher, the 5DS getters and the mirror release decision. It checks registration filtering, duplicate handlers, one cleanup per delivery, null and malformed payloads, and recovery. It places the three ALO bytes at the end of mapped memory.

Four altered builds failed as expected with a wrong cleanup address, a four-byte ALO read, acceptance of mirror value 2 and a disabled release guard. The restored test ELF matched the clean build. The actual callback lengths, initial delivery order, camera menus and shutter timing still need hardware confirmation. No property write or shutter operation was issued.

### Clock and timers

The ordinary application uses six reviewed bindings for this group. Two resolve the remaining clock references. Four replace inherited addresses that landed inside other routines. [The replay](test_clock.py) runs selected ROM paths under Unicorn using synthetic RAM and a simulated timer register.

- [The ARM caller](test_clock.c) passes one pointer to `LoadCalendarFromRTC`. Both the 40-byte cache copy and the queued completion callback delivered a synthetic February 29, 2024 timestamp with guard words intact. The adjacent routine that also sets system time is excluded.
- Canon's menu timer saves a handle at FC64. `CancelDateTimer` calls `CancelTimer` with that handle and restores 0x17. The replay scheduled another timer with a colliding hash, canceled the menu timer and checked that the other timer remained active. It also tested repeated cancellation, invalid handles, exhaustion and a zero delay.
- The high-precision wrappers use a 20-bit counter. Checks cover callback arguments, wraparound, an expired deadline, disabled timers and channel assignment. The replay stops at the hardware programming call. No external stock caller was identified for `SetHPTimerNextTick` or the single-argument calendar reader. Their evidence comes from their own code, shared callees and offline behavior.
- A missed deadline can invoke the overrun callback immediately. On 5DS.114, ML's optional startup fade now ends with the lamp off on error, overrun or normal completion. [The ARM test](test_fade.c) substitutes the lamp and timer services. It does not change the V7 markers.

Six wrong bindings, a caller with the wrong month convention and a fade that reused its scheduling callback on overrun each failed their checks. Physical RTC accuracy, time zone handling, interrupt timing and live menu behavior remain untested.

### What the checks establish

- [The platform check](check_platform.py) covers 29 platform symbols and 34 service symbols. It verifies the ARM veneers, stock branch destinations, dialog callbacks, initialized signature pointers, seven GUI entries and four named VRAM reservations against the pinned firmware and reviewed constants. It also checks the allocator base, the read-only providers' imports, both stock property cleanup tail calls, the RTC copy and request paths and the timer dispatch calls. Task and console checks include the relocated literals and veneers. The ordinary build keeps FileIO and excludes raw bootblock imports. Deliberate changes to a semaphore address and a VRAM address failed these checks. Calling conventions, buffer ownership and display behavior need independent validation.
- `test_video.c` exercises the real video property handler and recording guard in emulation. It checks the nominal rate and rounded integer for 29.97 and 59.94 fps, Live View and mode changes, null and truncated inputs, invalid rates, recovery and both recording flags. The 5DS build uses nominal property values only. It has no calibrated sensor clock or FPS override.
- The port defers optional work during recording. It leaves AF button reassignment, focus confirmation, HD DMA access, Canon front buffer control, SRM and dynamic range calibration unavailable. The standard application still contains unreviewed calls and inherited addresses. The eight imports and private renderer of the separate task core are unchanged.
- Two fresh task builds reproduced the pinned binaries. Both ELF files matched the earlier files after removing debug information. Use a fresh `PRISM_PHASE4_OUT` to preserve a previous archive if the publisher detects different files. The 80D.103 control linked, the V7k binaries reproduced byte for byte and the 18 V7k checks passed.

### Model references

[Canon's EOS 5DS specifications](https://www.usa.canon.com/support/p/eos-5ds) give the 1/8000 s limit and ±5 EV exposure range. The [Canon Camera Museum](https://global.canon/en/c-museum/product/dslr828.html) lists ±3 EV flash compensation. The [launch announcement](https://www.the-digital-picture.com/Press-Release/Canon-EOS-5Ds-and-5Ds-R.aspx) gives the 150,000-cycle rating. [DPReview's hardware review](https://www.dpreview.com/reviews/3179047006/canon-eos-5ds-sr/) documents the lack of a headphone jack. ML's `src/lens.c` maps 1/8000 s to raw code 160. The daylight matrix comes from model `0x80000382` in `modules/raw_video/mlv_rec/dng/camera_id.h`. The 11 ms sleep floor follows other DIGIC 6 ports and remains unmeasured on the 5DS.

Codex assisted with firmware analysis, implementation, tests and documentation in the personal fork.
