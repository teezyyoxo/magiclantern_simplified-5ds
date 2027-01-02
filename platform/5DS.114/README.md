# EOS 5DS • firmware 1.1.4

Project Prism builds on upstream Magic Lantern. This platform targets the 5DS with stock firmware 1.1.4, model ID 0x80000382. The 5DS R has a separate platform. The diagnostic images are removable SD autoboot experiments. V5, V6a–c and V7a–k are experimental diagnostic identifiers independent of Magic Lantern release versions. The owner observed v5 loader entry twice and could open the Canon menu afterward. V6 is complete through the outer pre-transfer checkpoint. V7a reached the inner entry marker. [V7k reached the post-init marker](#v7k-post-init-hook) after Canon initialization returned. Full ML initialization, DryOS task hooks and ML features still need hardware validation.

[![Prism checklist totals and progress by phase](phase4/progress.svg)](phase4/README.md#v1350-camera-checklist)

## V1350 Which task receives a channel event or late power signal

V1341–1350 follow a successful channel receive into responder message 7. In 72 separate startup schedules a late power interrupt left one signal pending. Only the explicit resume selected the USB manager. [Report](phase4/README.md#v1350-which-task-receives-a-channel-event-or-late-power-signal) · [Updated checklist](phase4/README.md#v1350-camera-checklist) · [8 simulator screenshots](phase4/replay/v1350-display-observations.md) · **Camera tests remain on hold.**

## V1340 When a peer reply can update status after the copy

V1331–1340 separate a cleanup indication from the final check that queues work. One later handler call can add a second notice. Each notice independently samples the peer before updating status. [Report](phase4/README.md#v1340-when-a-peer-reply-can-update-status-after-the-copy) · [Updated checklist](phase4/README.md#v1340-camera-checklist) · [8 simulator screenshots](phase4/replay/v1340-display-observations.md) · **Camera tests remain on hold.**

## V1330 What the channel completion event reports

V1321–1330 follow the block return into the event task. Both tested results post event 2 with the requested length. Only the successful result copies bytes into the destination. [Report](phase4/README.md#v1330-what-the-channel-completion-event-reports) · [Updated checklist](phase4/README.md#v1330-camera-checklist) · [8 simulator screenshots](phase4/replay/v1330-display-observations.md) · **Camera tests remain on hold.**

## V1320 Which length the channel receiver uses

V1311–1320 trace channel 2 from the callback to its block wait. The first length controls the request. A later nonzero read permits transfer and the block length rounds up to a multiple of four. [Report](phase4/README.md#v1320-which-length-the-channel-receiver-uses) · [Updated checklist](phase4/README.md#v1320-camera-checklist) · [8 simulator screenshots](phase4/replay/v1320-display-observations.md) · **Camera tests remain on hold.**

## V1310 How named responder dispatch reaches the owner guard

V1301–1310 follow the responder table through registration, lookup and dispatch. A repeat start stops at the owner guard. A named shutdown followed by another start can refresh the state callbacks. [Report](phase4/README.md#v1310-how-named-responder-dispatch-reaches-the-owner-guard) · [Updated checklist](phase4/README.md#v1310-camera-checklist) · [8 simulator screenshots](phase4/replay/v1310-display-observations.md) · **Camera tests remain on hold.**

## V1300 What a late processor completion wakes after two USB replies

V1291–1300 found no independent manager wake or reboot request in 68 startup schedules. A late processor interrupt left one signal pending for the suspended power task. Only the explicit resume selected the USB manager. [Report](phase4/README.md#v1300-what-a-late-processor-completion-wakes-after-two-usb-replies) · [Updated checklist](phase4/README.md#v1300-camera-checklist) · [8 simulator screenshots](phase4/replay/v1300-display-observations.md) · **Camera tests remain on hold.**

## V1290 How a channel request follows the pending reply

V1281–1290 trace register 29 bit 3 to channel 2 and command 7. The earlier queued reply updates status first. The channel worker then requests a 10 ms sleep and checks the bit again. [Report](phase4/README.md#v1290-how-a-channel-request-follows-the-pending-reply) · [Updated checklist](phase4/README.md#v1290-camera-checklist) · [8 simulator screenshots](phase4/replay/v1290-display-observations.md) · **Camera tests remain on hold.**

## V1280 Which registers are sampled after acknowledgement

V1271–1280 follow the acknowledgement through the FPGA worker. Register 29 is next. Another queued notice rechecks register 24 before it can fetch a new kind from register 25. [Report](phase4/README.md#v1280-which-registers-are-sampled-after-acknowledgement) · [Updated checklist](phase4/README.md#v1280-camera-checklist) · [8 simulator screenshots](phase4/replay/v1280-display-observations.md) · **Camera tests remain on hold.**

## V1270 When USB client initialization can run again

V1261–1270 follow the owner clear to responder teardown. A subsequent initialization reads the current provider state again. The trace establishes a conditional path, with no automatic teardown observed. [Report](phase4/README.md#v1270-when-usb-client-initialization-can-run-again) · [Updated checklist](phase4/README.md#v1270-camera-checklist) · [8 simulator screenshots](phase4/replay/v1270-display-observations.md) · **Camera tests remain on hold.**

## V1260 Who registers the USB state callbacks

V1251–1260 trace one direct caller of the combined setter. Both the startup wrapper and a function table entry reach the same client owner check. Neither repeats registration while the owner is active. [Report](phase4/README.md#v1260-who-registers-the-usb-state-callbacks) · [Updated checklist](phase4/README.md#v1260-camera-checklist) · [8 simulator screenshots](phase4/replay/v1260-display-observations.md) · **Camera tests remain on hold.**

## V1250 Active USB provider while the manager is suspended

V1241–1250 found a fresh status 2 and an active provider with no client open. Neither order of the two controlled USB replies resumed the manager in 48 schedules. [Report](phase4/README.md#v1250-active-usb-provider-while-the-manager-is-suspended) · [Updated checklist](phase4/README.md#v1250-camera-checklist) · [8 simulator screenshots](phase4/replay/v1250-display-observations.md) · **Camera tests remain on hold.**

## V1240 Which reply reaches the client first

V1231–1240 trace two queued notices through acknowledgement and client dispatch. Current register reads determine callback order. Both mixed orders deliver message 10, but leave different counter values. [Report](phase4/README.md#v1240-which-reply-reaches-the-client-first) · [Updated checklist](phase4/README.md#v1240-camera-checklist) · [8 simulator screenshots](phase4/replay/v1240-display-observations.md) · **Camera tests remain on hold.**

## V1230 What the scan and the interrupt actually enqueue

V1221–1230 follow command 22 through the live scan, board installer and worker queue. Both producers issue command 21 without a reply kind. [Report](phase4/README.md#v1230-what-the-scan-and-the-interrupt-actually-enqueue) · [Updated checklist](phase4/README.md#v1230-camera-checklist) · [8 simulator screenshots](phase4/replay/v1230-display-observations.md) · **Camera tests remain on hold.**

## V1220 Alternate activation after command 27

V1211–1220 trace status 1 through a second manager wait and the alternate open. Selector 1 is visible before the callback, and both USB30Drv reply slots stay at their defaults. [Report](phase4/README.md#v1220-alternate-activation-after-command-27) · [Updated checklist](phase4/README.md#v1220-camera-checklist) · [8 simulator screenshots](phase4/replay/v1220-display-observations.md) · **Camera tests remain on hold.**

## V1210 First active provider and first open after command 24

V1201–1210 separate the worker’s first active store from the manager’s first open. The disabled input leaves the initial status 2 untouched and still leads to an open. [Report](phase4/README.md#v1210-first-active-provider-and-first-open-after-command-24) · [Updated checklist](phase4/README.md#v1210-camera-checklist) · [8 simulator screenshots](phase4/replay/v1210-display-observations.md) · **Camera tests remain on hold.**

## V1200 USB reply handling before and after client enable

V1191–1200 found no independent manager wake in 48 pre-enable schedules. After enable, kind 13 clears two client fields. In 24 paired runs it left an earlier message 10 intact. [Report](phase4/README.md#v1200-usb-reply-handling-before-and-after-client-enable) · [Updated checklist](phase4/README.md#v1200-camera-checklist) · [8 simulator screenshots](phase4/replay/v1200-display-observations.md) · **Camera tests remain on hold.**

## V1190 Early client scheduling across both state registrations

V1181–1190 run the client before its task identifier is stored, just after the store, between callbacks and after both callbacks. All four schedules reach both reply setters with selector 2. [Report](phase4/README.md#v1190-early-client-scheduling-across-both-state-registrations) · [Updated checklist](phase4/README.md#v1190-camera-checklist) · [8 simulator screenshots](phase4/replay/v1190-display-observations.md) · **Camera tests remain on hold.**

## V1180 When the first open can install reply handlers

V1171–1180 follow the two posted messages to client sleep or the first open. A valid handle alone does not establish which handlers were installed. [Report](phase4/README.md#v1180-when-the-first-open-can-install-reply-handlers) · [Updated checklist](phase4/README.md#v1180-camera-checklist) · [8 simulator screenshots](phase4/replay/v1180-display-observations.md) · **Camera tests remain on hold.**

## V1170 Which USB notifications reach the initial client queue

V1161–1170 follow the startup caller through both state registrations and real queue posts. The client can still receive two closes when driver setup exits early. [Report](phase4/README.md#v1170-which-usb-notifications-reach-the-initial-client-queue) · [Updated checklist](phase4/README.md#v1170-camera-checklist) · [8 simulator screenshots](phase4/replay/v1170-display-observations.md) · **Camera tests remain on hold.**

## V1160 Where the default USB reply handlers come from

V1151–1160 trace the default reply handlers to the initialized data copy. Driver creation preserves both pairs. The client owner starts in the separate cleared region. [Report](phase4/README.md#v1160-where-the-default-usb-reply-handlers-come-from) · [Updated checklist](phase4/README.md#v1160-camera-checklist) · [8 simulator screenshots](phase4/replay/v1160-display-observations.md) · **Camera tests remain on hold.**

## V1150 USB recovery before client registration

V1141–1150 found no independent USB manager wake in 48 schedules and four late-word controls. The same kind 1 reply that starts client work after enable reached a return-only callback while the manager was suspended. [Report](phase4/README.md#v1150-usb-recovery-before-client-registration) · [Updated checklist](phase4/README.md#v1150-camera-checklist) · [8 simulator screenshots](phase4/replay/v1150-display-observations.md) · **Camera tests remain on hold.**

## V1140 Successive peer records and final word ownership

V1131–1140 track three peer records with identical request fields. The successor can change with the queue flag. Every completion used a separate record and no original job was resubmitted. [Report](phase4/README.md#v1140-successive-peer-records-and-final-word-ownership) · [Updated checklist](phase4/README.md#v1140-camera-checklist) · [8 simulator screenshots](phase4/replay/v1140-display-observations.md) · **Camera tests remain on hold.**

## V1130 Polling and repeat events on the outgoing peer request

V1121–1130 follow the 0x480A record through the local 0xFFF2 writer. Up to 144 readiness reads produced a single packet. Two additional active send events did not transmit it again. [Report](phase4/README.md#v1130-polling-and-repeat-events-on-the-outgoing-peer-request) · [Updated checklist](phase4/README.md#v1130-camera-checklist) · [8 simulator screenshots](phase4/replay/v1130-display-observations.md) · **Camera tests remain on hold.**

## V1120 Which command wakes the stop waiter

V1111–1120 follow a supplied kind 1 reply from interrupt 170 through client retirement. With one credit left by command 22, command 27 wakes the stop waiter and command 23 leaves one new credit. [Report](phase4/README.md#v1120-which-command-wakes-the-stop-waiter) · [Updated checklist](phase4/README.md#v1120-camera-checklist) · [8 simulator screenshots](phase4/replay/v1120-display-observations.md) · **Camera tests remain on hold.**

## V1110 USB interrupt registration and the waiting driver

V1101–1110 follow interrupt 170 through the board enable write and the original USB30Drv receive. The interrupt posts command 21. Three reply paths leave the setup credit unchanged. [Report](phase4/README.md#v1110-usb-interrupt-registration-and-the-waiting-driver) · [Updated checklist](phase4/README.md#v1110-camera-checklist) · [8 simulator screenshots](phase4/replay/v1110-display-observations.md) · **Camera tests remain on hold.**

## V1100 USB completion after an explicit manager resume

V1091–1100 found no independent USB manager wake in 48 schedules. After an explicit resume, client message 2 led to driver command 22. Retaining the setup credit let the client mark itself enabled before the driver ran. [Report](phase4/README.md#v1100-usb-completion-after-an-explicit-manager-resume) · [Updated checklist](phase4/README.md#v1100-camera-checklist) · [8 simulator screenshots](phase4/replay/v1100-display-observations.md) · **Camera tests remain on hold.**

## V1090 Which queue receives message two

V1081–1090 follow an explicit manager resume through the saved client frame. Message 2 reached the client while the USB30Drv worker stayed on a separate queue. [Report](phase4/README.md#v1090-which-queue-receives-message-two) · [Updated checklist](phase4/README.md#v1090-camera-checklist) · [8 simulator screenshots](phase4/replay/v1090-display-observations.md) · **Camera tests remain on hold.**

## V1080 Return from the receive interrupt to the original waiter

V1071–1080 run a missed handshake and a supplied second 0xFFF4 through interrupt return. The original waiter completed once. Later copies left a single credit without repeating its callback. [Report](phase4/README.md#v1080-return-from-the-receive-interrupt-to-the-original-waiter) · [Updated checklist](phase4/README.md#v1080-camera-checklist) · [8 simulator screenshots](phase4/replay/v1080-display-observations.md) · **Camera tests remain on hold.**

## V1070 Local receiver ownership of the final reply

V1061–1070 trace the local receiver from event 4 through 7 and 9. One completion path emits 0xFFF4 once. The other calls a record callback. No resend appeared in the tested timeout paths. [Report](phase4/README.md#v1070-local-receiver-ownership-of-the-final-reply) · [Updated checklist](phase4/README.md#v1070-camera-checklist) · [8 simulator screenshots](phase4/replay/v1070-display-observations.md) · **Camera tests remain on hold.**

## V1060 USB30Drv alternate entries and queue teardown

V1051–1060 resolve the two apparent extra entries near command loads and follow the queue through teardown. Neither is a command 2 sender. Commands 2 and 24 reach the same setup function. [Report](phase4/README.md#v1060-usb30drv-alternate-entries-and-queue-teardown) · [Updated checklist](phase4/README.md#v1060-camera-checklist) · [8 simulator screenshots](phase4/replay/v1060-display-observations.md) · **Camera tests remain on hold.**

## V1050 Idle restore and USB recovery after task exit

V1041–1050 follow the OS restore to idle in 16 of 24 schedules. The other eight wait on the peer or property. A supplied command 2 woke the driver worker in all 24. Only an explicit resume selected the USB manager. [Report](phase4/README.md#v1050-idle-restore-and-usb-recovery-after-task-exit) · [Updated checklist](phase4/README.md#v1050-camera-checklist) · [8 simulator screenshots](phase4/replay/v1050-display-observations.md) · **Camera tests remain on hold.**

## V1040 Peer reception across the resource deadline

V1031–1040 deliver 0xFFF4 through the receive vector on the resource clock. A clear sense input on read 31 still worked. With all 31 reads busy, the sender stayed blocked until a separate delivery. [Report](phase4/README.md#v1040-peer-reception-across-the-resource-deadline) · [Updated checklist](phase4/README.md#v1040-camera-checklist) · [8 simulator screenshots](phase4/replay/v1040-display-observations.md) · **Camera tests remain on hold.**

## V1030 USB30Drv queue and dispatch ownership

V1021–1030 trace 29 caller paths through the same packet to dispatch. Only the supplied value 2 reached the command 2 entry. Command 24 takes a separate route. [Report](phase4/README.md#v1030-usb30drv-queue-and-dispatch-ownership) · [Updated checklist](phase4/README.md#v1030-camera-checklist) · [8 simulator screenshots](phase4/replay/v1030-display-observations.md) · **Camera tests remain on hold.**

## V1020 Sequencer through OS task retirement

V1011–1020 carry the original return frame through six startup entries. The OS retired the task in 16 of 24 schedules and selected idle each time. USB stayed suspended. [Report](phase4/README.md#v1020-sequencer-through-os-task-retirement) · [Updated checklist](phase4/README.md#v1020-camera-checklist) · [8 simulator screenshots](phase4/replay/v1020-display-observations.md) · **Camera tests remain on hold.**

## V1010 Task exit and replacement selection

V1001–1010 follow the OS return path. An eligible task leaves its ready row and hands off to the next task. A positive deferral count keeps the caller on the row. [Report](phase4/README.md#v1010-task-exit-and-replacement-selection) · [Updated checklist](phase4/README.md#v1010-camera-checklist) · [8 simulator screenshots](phase4/replay/v1010-display-observations.md) · **Camera tests remain on hold.**

## V1000 Sequencer return and independent USB recovery

V991–1000 follow all six entries through the sequencer return. Startup returned in 16 of 24 schedules. USB stayed suspended in those 24 and in 12 more runs with ten additional simulated seconds. [Report](phase4/README.md#v1000-sequencer-return-and-independent-usb-recovery) · [Updated checklist](phase4/README.md#v1000-camera-checklist) · [8 simulator screenshots](phase4/replay/v1000-display-observations.md) · **Camera tests remain on hold.**

## V990 Peer wait across the resource timer

V981–990 put the blocked sender and resource worker on one clock. Both orders at 110 ms completed the peer bit. With the signal omitted the original request remained active through 330 ms. [Report](phase4/README.md#v990-peer-wait-across-the-resource-timer) · [Updated checklist](phase4/README.md#v990-camera-checklist) · [8 simulator screenshots](phase4/replay/v990-display-observations.md) · **Camera tests remain on hold.**

## V980 Repeated notices after client registration

V971–980 follow two 0x1111 notices through the queue created during index 4. The initial state suppressed command 10. A supplied state change allowed one forwarding action. Neither path repeated 0x1000. [Report](phase4/README.md#v980-repeated-notices-after-client-registration) · [Updated checklist](phase4/README.md#v980-camera-checklist) · [8 simulator screenshots](phase4/replay/v980-display-observations.md) · **Camera tests remain on hold.**

## V970 Client state and callback registration

V961–970 execute both services before the 0x1000 reply. The client writes state zero and installs four callbacks. None has to fire for the reply to reach the sequencer. [Report](phase4/README.md#v970-client-state-and-callback-registration) · [Updated checklist](phase4/README.md#v970-camera-checklist) · [8 simulator screenshots](phase4/replay/v970-display-observations.md) · **Camera tests remain on hold.**

## V960 Index 5 and terminal property delivery

V951–960 run index 5 through the sequencer return. The same worker registered the 0x80010000 owner and delivered the value one. Both modeled diagnostic returns still reached cleanup. [Report](phase4/README.md#v960-index-5-and-terminal-property-delivery) · [Updated checklist](phase4/README.md#v960-camera-checklist) · [8 simulator screenshots](phase4/replay/v960-display-observations.md) · **Camera tests remain on hold.**

## V950 Index 4 completion and USB recovery

V941–950 trace all three index 4 bits. Startup received index 5 in 8 of 44 USB schedules and all four extra queued worker runs. The USB manager stayed suspended in all 48 observations. [Report](phase4/README.md#v950-index-4-completion-and-usb-recovery) · [Updated checklist](phase4/README.md#v950-camera-checklist) · [8 simulator screenshots](phase4/replay/v950-display-observations.md) · **Camera tests remain on hold.**

## V940 Index 4 property delivery

V931–940 run index 4 through its return. Property 0x80030003 kept the subscription at 255. The other three supplied values cleared 0x200000 and queued removal. [Report](phase4/README.md#v940-index-4-property-delivery) · [Updated checklist](phase4/README.md#v940-camera-checklist) · [8 simulator screenshots](phase4/replay/v940-display-observations.md) · **Camera tests remain on hold.**

## V930 Drive worker and readiness results

V921–930 follow a queued drive request into FileMgr. Both modeled results cleared 0x2000. The error flag distinguished failure, and a held request left the bit pending. [Report](phase4/README.md#v930-drive-worker-and-readiness-results) · [Updated checklist](phase4/README.md#v930-camera-checklist) · [8 simulator screenshots](phase4/replay/v930-display-observations.md) · **Camera tests remain on hold.**

## V920 Property selection and FileMgr delivery

V911–920 carry the selected page into FileMgr. The recorded scan chose slot 15. All six late orders retained 0x80 across three page choices and both key 2 inputs. [Report](phase4/README.md#v920-property-selection-and-filemgr-delivery) · [Updated checklist](phase4/README.md#v920-camera-checklist) · [8 simulator screenshots](phase4/replay/v920-display-observations.md) · **Camera tests remain on hold.**

## V910 Peer response and startup timing

V901–910 follow the outgoing 0x480A request to its callback. A supplied 0xFFF4 worked before and during the wait. With no signal the request stayed active and startup still owed 0x100000. [Report](phase4/README.md#v910-peer-response-and-startup-timing) · [Updated checklist](phase4/README.md#v910-camera-checklist) · [8 simulator screenshots](phase4/replay/v910-display-observations.md) · **Camera tests remain on hold.**

## V900 Property scheduling and USB recovery

V891–900 follow four property worker wakes and both FileMgr completions. Startup reached index 4 in 28 of 48 USB schedules. The manager stayed suspended in all 48 until an explicit resume. [Report](phase4/README.md#v900-property-scheduling-and-usb-recovery) · [Updated checklist](phase4/README.md#v900-camera-checklist) · [8 simulator screenshots](phase4/replay/v900-display-observations.md) · **Camera tests remain on hold.**

## V890 File and peer callbacks through index four

V881–890 join the actual startup callbacks. Twelve of 29 controlled schedules delivered index 4 to the sequencer. The later FileMgr callback required the earlier file wait to clear. [Report](phase4/README.md#v890-file-and-peer-callbacks-through-index-four) · [Updated checklist](phase4/README.md#v890-camera-checklist) · [8 simulator screenshots](phase4/replay/v890-display-observations.md) · **Camera tests remain on hold.**

## V880 FileMgr prepare and count delivery

V871–880 trace the original count through FileMgr. Delivery before prepare cleared 0x80. Later delivery updated the count while 0x80 stayed pending. [Report](phase4/README.md#v880-filemgr-prepare-and-count-delivery) · [Updated checklist](phase4/README.md#v880-camera-checklist) · [8 simulator screenshots](phase4/replay/v880-display-observations.md) · **Camera tests remain on hold.**

## V870 Registration delivery and FileMgr defaults

V861–870 run four registrations on the property worker and follow 21 FileMgr posts and one inline default on each of 16 candidate pages. [Report](phase4/README.md#v870-registration-delivery-and-filemgr-defaults) · [Updated checklist](phase4/README.md#v870-camera-checklist) · [8 simulator screenshots](phase4/replay/v870-display-observations.md) · **Camera tests remain on hold.**

## V860 Property and FileMgr receive order

V851–860 follow all six startup messages through the two native receive loops. When both workers were ready the scheduler chose the property worker first. [Report](phase4/README.md#v860-property-and-filemgr-receive-order) · [Updated checklist](phase4/README.md#v860-camera-checklist) · [8 simulator screenshots](phase4/replay/v860-display-observations.md) · **Camera tests remain on hold.**

## V850 Stage registration and independent USB recovery

V841–850 follow startup through USB registration. A late command 2 woke the driver worker in all 40 schedules. The manager stayed suspended until an explicit resume. [Report](phase4/README.md#v850-stage-registration-and-independent-usb-recovery) · [Updated checklist](phase4/README.md#v850-camera-checklist) · [8 simulator screenshots](phase4/replay/v850-display-observations.md) · **Camera tests remain on hold.**

## V840 Driver completion and lock ownership

V831–840 distinguish the common completion from the lock release and trace a retained credit into the optional command 27 wait. [Report](phase4/README.md#v840-driver-completion-and-lock-ownership) · [Updated checklist](phase4/README.md#v840-camera-checklist) · [8 simulator screenshots](phase4/replay/v840-display-observations.md) · **Camera tests remain on hold.**

## V830 USB30Drv command builder coverage

V821–830 check 29 command loads feeding 27 direct transfers to the USB30Drv builder. None of these loads selects command 2. [Report](phase4/README.md#v830-usb30drv-command-builder-coverage) · [Updated checklist](phase4/README.md#v830-camera-checklist) · [8 simulator screenshots](phase4/replay/v830-display-observations.md) · **Camera tests remain on hold.**

## V820 Blocked stage consumer and FileMgr delivery

V811–820 restore the waiting startup task and follow six messages to two separate service inboxes. [Report](phase4/README.md#v820-blocked-stage-consumer-and-filemgr-delivery) · [Updated checklist](phase4/README.md#v820-camera-checklist) · [8 simulator screenshots](phase4/replay/v820-display-observations.md) · **Camera tests remain on hold.**

## V810 Startup stage queue consumption

V801–810 follow the queued index into file setup after the resource and serial bits clear. [Report](phase4/README.md#v810-startup-stage-queue-consumption) · [Updated checklist](phase4/README.md#v810-camera-checklist) · [8 simulator screenshots](phase4/replay/v810-display-observations.md) · **Camera tests remain on hold.**

## V800 Storage completion and independent USB recovery

V791–800 observe 32 stage posts in 40 schedules and no automatic USB manager resume. [Report](phase4/README.md#v800-storage-completion-and-independent-usb-recovery) · [Updated checklist](phase4/README.md#v800-camera-checklist) · [8 simulator screenshots](phase4/replay/v800-display-observations.md) · **Camera tests remain on hold.**

## V790 FileMgr results on the restored resource worker

V781–790 show that FileMgr values 1 and 2 both release 0x200 while the error case publishes unknown capacity. [Report](phase4/README.md#v790-filemgr-results-on-the-restored-resource-worker) · [Updated checklist](phase4/README.md#v790-camera-checklist) · [8 simulator screenshots](phase4/replay/v790-display-observations.md) · **Camera tests remain on hold.**

## V780 One peer packet and a storage correction

V771–780 complete the resource step on a delivered storage property without a second peer notification. [Report](phase4/README.md#v780-one-peer-packet-and-a-storage-correction) · [Updated checklist](phase4/README.md#v780-camera-checklist) · [8 simulator screenshots](phase4/replay/v780-display-observations.md) · **Camera tests remain on hold.**

## V770 Storage properties request resource work

V761–770 identify a storage property as a second entry into the resource timer gate. [Report](phase4/README.md#v770-storage-properties-request-resource-work) · [Updated checklist](phase4/README.md#v770-camera-checklist) · [8 simulator screenshots](phase4/replay/v770-display-observations.md) · **Camera tests remain on hold.**

## V760 Peer packet timing across resource expiry

V751–760 separate packet arrival from worker dispatch across the first 110 ms interval. [Report](phase4/README.md#v760-peer-packet-timing-across-resource-expiry) · [Updated checklist](phase4/README.md#v760-camera-checklist) · [8 simulator screenshots](phase4/replay/v760-display-observations.md) · **Camera tests remain on hold.**

## V750 Resource and power tasks on a shared clock

A deferred resource visit could cross USB lock release in the replay. When both priority 17 tasks became ready on the timeout tick, the resource worker ran first. The power wait had already expired. [Report](phase4/README.md#v750-resource-and-power-tasks-on-a-shared-clock) · [Updated checklist](phase4/README.md#v750-camera-checklist) · [8 simulator screenshots](phase4/replay/v750-display-observations.md) · **Camera tests remain on hold.**

## V740 Returning to the sleeping resource worker

A deferred timer post restored the saved worker directly from interrupt return. The worker processed event 29 and blocked again. The new interval expired without another post. [Report](phase4/README.md#v740-returning-to-the-sleeping-resource-worker) · [Updated checklist](phase4/README.md#v740-camera-checklist) · [8 simulator screenshots](phase4/replay/v740-display-observations.md) · **Camera tests remain on hold.**

## V730 Readiness at the deferred resource visit

The deferred visit used the latest resource values. Becoming ready while the message was queued was sufficient. Becoming ready after that visit required another notification in the replay. [Report](phase4/README.md#v730-readiness-at-the-deferred-resource-visit) · [Updated checklist](phase4/README.md#v730-camera-checklist) · [8 simulator screenshots](phase4/replay/v730-display-observations.md) · **Camera tests remain on hold.**

## V720 Resource handoff and interrupt return

A waiting priority 17 worker received the message directly. It ran on interrupt return only when the interrupted task had lower priority. A full inbox rejected the post. [Report](phase4/README.md#v720-resource-handoff-and-interrupt-return) · [Updated checklist](phase4/README.md#v720-camera-checklist) · [8 simulator screenshots](phase4/replay/v720-display-observations.md) · **Camera tests remain on hold.**

## V710 Resource timer duration and repeated work

The worker requested 100 ms and the timer added 10 ms. Up to 16 repeats left one deferred event at the original deadline. A single request expired quietly. [Report](phase4/README.md#v710-resource-timer-duration-and-repeated-work) · [Updated checklist](phase4/README.md#v710-camera-checklist) · [8 simulator screenshots](phase4/replay/v710-display-observations.md) · **Camera tests remain on hold.**

## V700 Continuous timer interrupts after the power timeout

Across eight runs to 300 simulated seconds, the periodic clock kept running. A late processor interrupt left one pending signal. Neither the power task nor USB setup resumed. [Report](phase4/README.md#v700-continuous-timer-interrupts-after-the-power-timeout) · [Updated checklist](phase4/README.md#v700-camera-checklist) · [8 simulator screenshots](phase4/replay/v700-display-observations.md) · **Camera tests remain on hold.**

## V690 The stored clock sets the processor deadline

The wait used the stored clock without reading the fine counter. With an aligned clock the 30-second deadline fired on its exact tick. The five-millisecond difference in V650 depended on a supplied timestamp. [Report](phase4/README.md#v690-the-stored-clock-sets-the-processor-deadline) · [Updated checklist](phase4/README.md#v690-camera-checklist) · [8 simulator screenshots](phase4/replay/v690-display-observations.md) · **Camera tests remain on hold.**

## V680 Paired command delivery and the power task

The sender woke when a receiver write triggered the simulated interrupt. With the link disconnected it timed out even after a successful callback. Neither outcome reopened USB. [Report](phase4/README.md#v680-paired-command-delivery-and-the-power-task) · [Updated checklist](phase4/README.md#v680-camera-checklist) · [8 simulator screenshots](phase4/replay/v680-display-observations.md) · **Camera tests remain on hold.**

## V670 Exact command lookup and the extra registry check

A second lookup for 0x1807 did not deliver 0x180F to its callback. Direct 0x1807 and 0x100B commands each set the callback flag when registered. [Report](phase4/README.md#v670-exact-command-lookup-and-the-extra-registry-check) · [Updated checklist](phase4/README.md#v670-camera-checklist) · [8 simulator screenshots](phase4/replay/v670-display-observations.md) · **Camera tests remain on hold.**

## V660 Receive signal order and the last input poll

The receiver changed its output twice before application dispatch. It completed on a clear input at read 31 and reached an assertion if the input stayed high. [Report](phase4/README.md#v660-receive-signal-order-and-the-last-input-poll) · [Updated checklist](phase4/README.md#v660-camera-checklist) · [8 simulator screenshots](phase4/replay/v660-display-observations.md) · **Camera tests remain on hold.**

## V650 Processor interrupt return and the startup clock

The processor interrupt could wake the waiter directly. Once the clock selected timeout, a late interrupt left one pending signal. USB setup stayed suspended in both orders. [Report](phase4/README.md#v650-processor-interrupt-return-and-the-startup-clock) · [Updated checklist](phase4/README.md#v650-camera-checklist) · [8 simulator screenshots](phase4/replay/v650-display-observations.md) · **Camera tests remain on hold.**

## V640 UI lock replies and the two direct reboot property callers

The version dialog accepted a matching lock reply and ignored both USB values for the shared key. The two direct callers required separate application entries. [Report](phase4/README.md#v640-ui-lock-replies-and-the-two-direct-reboot-property-callers) · [Updated checklist](phase4/README.md#v640-camera-checklist) · [8 simulator screenshots](phase4/replay/v640-display-observations.md) · **Camera tests remain on hold.**

## V630 Native response of the focused completion item

The registered item method forwarded the startup power notification unchanged. Three other controller events selected item 6 with the default class settings. [Report](phase4/README.md#v630-native-response-of-the-focused-completion-item) · [Updated checklist](phase4/README.md#v630-camera-checklist) · [8 simulator screenshots](phase4/replay/v630-display-observations.md) · **Camera tests remain on hold.**

## V620 How the controller delivers item six

The controller can pass event 6 directly or substitute the focused item ID. The startup power message reached confirmation only when the test supplied the substitution response. [Report](phase4/README.md#v620-how-the-controller-delivers-item-six) · [Updated checklist](phase4/README.md#v620-camera-checklist) · [8 simulator screenshots](phase4/replay/v620-display-observations.md) · **Camera tests remain on hold.**

## V610 Reboot requests from two completion dialogs

The two event 6 callbacks belong to flash and lens firmware completion dialogs. Confirmation requested a reboot. Termination and deletion cleared the handles without posting the property. [Report](phase4/README.md#v610-reboot-requests-from-two-completion-dialogs) · [Updated checklist](phase4/README.md#v610-camera-checklist) · [8 simulator screenshots](phase4/replay/v610-display-observations.md) · **Camera tests remain on hold.**

## V600 USB release during a processor wait and the reboot request

USB released its lock while the processor was still waiting. Neither a late interrupt nor an explicit reboot request resumed USB setup through 300 simulated seconds. [Report](phase4/README.md#v600-usb-release-during-a-processor-wait-and-the-reboot-request) · [Updated checklist](phase4/README.md#v600-camera-checklist) · [8 simulator screenshots](phase4/replay/v600-display-observations.md) · **Camera tests remain on hold.**

## V590 Processor interrupt ordering at the timeout boundary

At the same simulated deadline, an interrupt processed first completed the wait. Processing the timer first left a late credit and two suspended tasks. [Report](phase4/README.md#v590-processor-interrupt-ordering-at-the-timeout-boundary) · [Updated checklist](phase4/README.md#v590-camera-checklist) · [8 simulator screenshots](phase4/replay/v590-display-observations.md) · **Camera tests remain on hold.**

## V580 Two task suspensions after the processor timeout

The first USB diagnostic left its report flag set. The processor assertion skipped a second report and suspended the power worker. Clearing the flag changed the report count but left both tasks suspended. [Report](phase4/README.md#v580-two-task-suspensions-after-the-processor-timeout) · [Updated checklist](phase4/README.md#v580-camera-checklist) · [8 simulator screenshots](phase4/replay/v580-display-observations.md) · **Camera tests remain on hold.**

## V570 Native processor wait and deadline

The processor command took the channel and armed a 30 second completion wait. An interrupt before timeout returned the channel. Expiry reached the assertion with the channel still held. [Report](phase4/README.md#v570-native-processor-wait-and-deadline) · [Updated checklist](phase4/README.md#v570-camera-checklist) · [8 simulator screenshots](phase4/replay/v570-display-observations.md) · **Camera tests remain on hold.**

## V560 Processor completion vectors and semaphore ownership

Both interrupt configurations installed the same completion handler. Its link state selected either the transmit semaphore or the channel owner. Neither selection resumed USB setup. [Report](phase4/README.md#v560-processor-completion-vectors-and-semaphore-ownership) · [Updated checklist](phase4/README.md#v560-camera-checklist) · [8 simulator screenshots](phase4/replay/v560-display-observations.md) · **Camera tests remain on hold.**

## V550 Power transfer and independent USB startup recovery

Both serial frames retired and the processor transfer completed, yet USB setup remained suspended at 300 simulated seconds. The delayed USB signal was still present after explicit resumption. [Report](phase4/README.md#v550-power-transfer-and-independent-usb-startup-recovery) · [Updated checklist](phase4/README.md#v550-camera-checklist) · [8 simulator screenshots](phase4/replay/v550-display-observations.md) · **Camera tests remain on hold.**

## V540 Power acknowledgment and serial frame order

The power worker requested processor command `0x180F` before the property task ran. Tracked input produced a power change followed by a separate acknowledgment. [Report](phase4/README.md#v540-power-acknowledgment-and-serial-frame-order) · [Updated checklist](phase4/README.md#v540-camera-checklist) · [8 simulator screenshots](phase4/replay/v540-display-observations.md) · **Camera tests remain on hold.**

## V530 Queued power callback through the GUI and controller

The queued callback and the timer could each complete stage 1. When the timer was spent on stage 0, a missing listener or an undrained GUI event left the worker waiting. [Report](phase4/README.md#v530-queued-power-callback-through-the-gui-and-controller) · [Updated checklist](phase4/README.md#v530-camera-checklist) · [8 simulator screenshots](phase4/replay/v530-display-observations.md) · **Camera tests remain on hold.**

## V520 Inline second stage callback and timer ordering

With GUI readiness clear, the callback posted stage 1 before the timer mask changed. All four timer orders produced one property request. [Report](phase4/README.md#v520-inline-second-stage-callback-and-timer-ordering) · [Updated checklist](phase4/README.md#v520-camera-checklist) · [8 simulator screenshots](phase4/replay/v520-display-observations.md) · **Camera tests remain on hold.**

## V510 Power property delivery after the USB abort

The power worker handed `0x80020001` to the waiting property task. Its owner posted group 4 item 1 while the incoming abort stayed pending. [Report](phase4/README.md#v510-power-property-delivery-after-the-usb-abort) · [Updated checklist](phase4/README.md#v510-camera-checklist) · [8 simulator screenshots](phase4/replay/v510-display-observations.md) · **Camera tests remain on hold.**

## V500 Power callback order and independent startup recovery

The timer could finish the second power stage after the worker changed masks. Across 16 USB response cases the manager remained suspended at 300 simulated seconds. [Report](phase4/README.md#v500-power-callback-order-and-independent-startup-recovery) · [Updated checklist](phase4/README.md#v500-camera-checklist) · [8 simulator screenshots](phase4/replay/v500-display-observations.md) · **Camera tests remain on hold.**

## V490 Incoming power abort and the two stage sequence

The separate group 2 item 12 input reached the power subscriber. A nondefault value created a priority 17 sequence and requested a 400 ms timer while USB remained suspended. [Report](phase4/README.md#v490-incoming-power-abort-and-the-two-stage-sequence) · [Updated checklist](phase4/README.md#v490-camera-checklist) · [8 simulator screenshots](phase4/replay/v490-display-observations.md) · **Camera tests remain on hold.**

## V480 Property handoff before manager suspension

A waiting priority 20 worker queued the serial abort before the priority 25 manager finished posting the error. Equal or lower worker priority reversed that order. [Report](phase4/README.md#v480-property-handoff-before-manager-suspension) · [Updated checklist](phase4/README.md#v480-camera-checklist) · [8 simulator screenshots](phase4/replay/v480-display-observations.md) · **Camera tests remain on hold.**

## V470 Receiving candidate replies through the serial handlers

The last serial word handed message 10 directly to a waiting property worker. The constructed replies left the setup manager suspended, including after a tracked update completed. [Report](phase4/README.md#v470-receiving-candidate-replies-through-the-serial-handlers) · [Updated checklist](phase4/README.md#v470-camera-checklist) · [8 simulator screenshots](phase4/replay/v470-display-observations.md) · **Camera tests remain on hold.**

## V460 Incoming abort candidates and property lookup

The outgoing group 3 item 3 had no matching fixed receive row. Item 2 updated the action property. Neither input resumed the USB manager. [Report](phase4/README.md#v460-incoming-abort-candidates-and-property-lookup) · [Updated checklist](phase4/README.md#v460-camera-checklist) · [8 simulator screenshots](phase4/replay/v460-display-observations.md) · **Camera tests remain on hold.**

## V450 Startup recovery after the USB diagnostic and serial abort

Completing the abort locally left the manager suspended. An explicit resume let the client reuse a late setup signal, while a full property queue led to another suspension. [Report](phase4/README.md#v450-startup-recovery-after-the-usb-diagnostic-and-serial-abort) · [Updated checklist](phase4/README.md#v450-camera-checklist) · [8 simulator screenshots](phase4/replay/v450-display-observations.md) · **Camera tests remain on hold.**

## V440 Serial abort pauses and local completion

A low request could not restart a paused abort. An additional incoming clock let the original frame finish. Local completion left the USB manager suspended. [Report](phase4/README.md#v440-serial-abort-pauses-and-local-completion) · [Updated checklist](phase4/README.md#v440-camera-checklist) · [8 simulator screenshots](phase4/replay/v440-display-observations.md) · **Camera tests remain on hold.**

## V430 Abort dispatch and serial sender gates

The abort reached a serial slot only with the action owner installed and both sender conditions satisfied. The property worker went back to sleep in every case. [Report](phase4/README.md#v430-abort-dispatch-and-serial-sender-gates) · [Updated checklist](phase4/README.md#v430-camera-checklist) · [8 simulator screenshots](phase4/replay/v430-display-observations.md) · **Camera tests remain on hold.**

## V420 Registration order and the first saved error

With the error owner installed, the property worker translated value 29 and dequeued an abort request. Late registration and a previously saved error both suppressed a new request. [Report](phase4/README.md#v420-registration-order-and-the-first-saved-error) · [Updated checklist](phase4/README.md#v420-camera-checklist) · [8 simulator screenshots](phase4/replay/v420-display-observations.md) · **Camera tests remain on hold.**

## V410 USB error reporting through the property queue

An empty property queue delivered the USB diagnostic after manager suspension. A full queue rejected the post and entered a second diagnostic. [Report](phase4/README.md#v410-usb-error-reporting-through-the-property-queue) · [Updated checklist](phase4/README.md#v410-camera-checklist) · [8 simulator screenshots](phase4/replay/v410-display-observations.md) · **Camera tests remain on hold.**

## V400 Setup deadline during bulk restart and independent recovery

The fourteenth missed readiness reply carried setup past 15 seconds in replay. The driver later signalled completion, but the manager stayed suspended through the 300 second check. [Report](phase4/README.md#v400-setup-deadline-during-bulk-restart-and-independent-recovery) · [Updated checklist](phase4/README.md#v400-camera-checklist) · [8 simulator screenshots](phase4/replay/v400-display-observations.md) · **Camera tests remain on hold.**

## V390 Channel restart and readiness after a missed interrupt

A controller read could time out and still return the retained ready value. With zero retained, 13 missed reads and a fresh ready reply still allowed setup to finish before 15 seconds. [Report](phase4/README.md#v390-channel-restart-and-readiness-after-a-missed-interrupt) · [Updated checklist](phase4/README.md#v390-camera-checklist) · [8 simulator screenshots](phase4/replay/v390-display-observations.md) · **Camera tests remain on hold.**

## V380 Idle cancellation and queued bulk work

Reacquiring activity cancelled the idle timer. The queued block still ran and reached its return pool, including when the idle callback had already fired. [Report](phase4/README.md#v380-idle-cancellation-and-queued-bulk-work) · [Updated checklist](phase4/README.md#v380-camera-checklist) · [8 simulator screenshots](phase4/replay/v380-display-observations.md) · **Camera tests remain on hold.**

## V370 Bulk interrupt delivery and setup after a failed block

The worker reported a failed block to the driver, yet a later status 2 still opened the client. The receive reply bytes independently selected whether to send the payload. [Report](phase4/README.md#v370-bulk-interrupt-delivery-and-setup-after-a-failed-block) · [Updated checklist](phase4/README.md#v370-camera-checklist) · [8 simulator screenshots](phase4/replay/v370-display-observations.md) · **Camera tests remain on hold.**

## V360 Mode 3 bulk dispatch and completion ownership

The bulk worker woke the driver on success and failure. Both paths returned the descriptor, and neither woke the setup manager directly. [Report](phase4/README.md#v360-mode-3-bulk-dispatch-and-completion-ownership) · [Updated checklist](phase4/README.md#v360-camera-checklist) · [8 simulator screenshots](phase4/replay/v360-display-observations.md) · **Camera tests remain on hold.**

## V350 Late USB callbacks and recovery after a second diagnostic

A late block callback released the driver but left the manager suspended. A missing receive callback eventually suspended both tasks. [Report](phase4/README.md#v350-late-usb-callbacks-and-recovery-after-a-second-diagnostic) · [Updated checklist](phase4/README.md#v350-camera-checklist) · [8 simulator screenshots](phase4/replay/v350-display-observations.md) · **Camera tests remain on hold.**

## V340 USB setup while a bulk transfer is pending

With a block still pending the 15 second manager wait expired first. Receive armed a 60 second timer. Send armed no driver timer. [Report](phase4/README.md#v340-usb-setup-while-a-bulk-transfer-is-pending) · [Updated checklist](phase4/README.md#v340-camera-checklist) · [8 simulator screenshots](phase4/replay/v340-display-observations.md) · **Camera tests remain on hold.**

## V330 Three live deadlines during the USB enable scan

Ten missing controller interrupts used the full client wait. Each one-second expiry still ran the private callback. Nine misses allowed enable with immediate replies elsewhere. [Report](phase4/README.md#v330-three-live-deadlines-during-the-usb-enable-scan) · [Updated checklist](phase4/README.md#v330-camera-checklist) · [8 simulator screenshots](phase4/replay/v330-display-observations.md) · **Camera tests remain on hold.**

## V320 Nested controller deadlines during USB setup and enable

All 34 controller calls fit at 294 ms each. At 295 ms each the client expired on the final status read while the driver was still waiting. [Report](phase4/README.md#v320-nested-controller-deadlines-during-usb-setup-and-enable) · [Updated checklist](phase4/README.md#v320-camera-checklist) · [8 simulator screenshots](phase4/replay/v320-display-observations.md) · **Camera tests remain on hold.**

## V310 USB setup from the driver queue to the first client wait

The worker requested two 20 ms sleeps. Status 1 sent command 27 before open, while status 2 allowed a fresh command 22 wait. [Report](phase4/README.md#v310-usb-setup-from-the-driver-queue-to-the-first-client-wait) · [Updated checklist](phase4/README.md#v310-camera-checklist) · [8 simulator screenshots](phase4/replay/v310-display-observations.md) · **Camera tests remain on hold.**

## V300 USB completion ownership and the two timeout paths

Expiry of command 22 suspended the client with one signal available. Four later timer checks left it suspended. [Report](phase4/README.md#v300-usb-completion-ownership-and-the-two-timeout-paths) · [Updated checklist](phase4/README.md#v300-camera-checklist) · [8 simulator screenshots](phase4/replay/v300-display-observations.md) · **Camera tests remain on hold.**

## V299 Enable completion at its own deadline

A late command 22 signal left the client at diagnostic 0x166 with enable clear. Giving first allowed the client to finish. [Report](phase4/README.md#v299-enable-completion-at-its-own-deadline) · [Updated checklist](phase4/README.md#v299-camera-checklist) · [8 simulator screenshots](phase4/replay/v299-display-observations.md) · **Camera tests remain on hold.**

## V298 Signal order with a fixed worker wake

With the same 20 ms worker wake and final ready order, only the signal-first case published selector 2. [Report](phase4/README.md#v298-signal-order-with-a-fixed-worker-wake) · [Updated checklist](phase4/README.md#v298-camera-checklist) · [8 simulator screenshots](phase4/replay/v298-display-observations.md) · **Camera tests remain on hold.**

## V297 Both USB timers due together

At 15,000 and 15,001 ms both timers expired. The worker ran first and the manager still returned 9. [Report](phase4/README.md#v297-both-usb-timers-due-together) · [Updated checklist](phase4/README.md#v297-camera-checklist) · [8 simulator screenshots](phase4/replay/v297-display-observations.md) · **Camera tests remain on hold.**

## V296 Delayed worker wake before setup expiry

Servicing the sleep at 10,000 or 14,999 ms still allowed setup to complete and a fresh enable deadline to be armed. [Report](phase4/README.md#v296-delayed-worker-wake-before-setup-expiry) · [Updated checklist](phase4/README.md#v296-camera-checklist) · [8 simulator screenshots](phase4/replay/v296-display-observations.md) · **Camera tests remain on hold.**

## V295 Cold open after the worker sleep

The worker resumed after 20 ms and signalled the manager in time. The client received the open with a zero count. [Report](phase4/README.md#v295-cold-open-after-the-worker-sleep) · [Updated checklist](phase4/README.md#v295-camera-checklist) · [8 simulator screenshots](phase4/replay/v295-display-observations.md) · **Camera tests remain on hold.**

## V294 First wake on the shared timer list

At 19 ms both waits remained pending. At 20 ms interrupt return selected the worker and retained the manager deadline. [Report](phase4/README.md#v294-first-wake-on-the-shared-timer-list) · [Updated checklist](phase4/README.md#v294-camera-checklist) · [8 simulator screenshots](phase4/replay/v294-display-observations.md) · **Camera tests remain on hold.**

## V293 Two live timers in USB setup

The actual 20 millisecond worker sleep and 15 second manager wait occupied the same timer list. [Report](phase4/README.md#v293-two-live-timers-in-usb-setup) · [Updated checklist](phase4/README.md#v293-camera-checklist) · [8 simulator screenshots](phase4/replay/v293-display-observations.md) · **Camera tests remain on hold.**

## V292 Retirement with no surplus signal

The on-time interrupt path reached the same USB retirement state with zero completions remaining. [Report](phase4/README.md#v292-retirement-with-no-surplus-signal) · [Updated checklist](phase4/README.md#v292-camera-checklist) · [8 simulator screenshots](phase4/replay/v292-display-observations.md) · **Camera tests remain on hold.**

## V291 Direct stop on the interrupt path

The driver received command 23 directly and woke its own waiting client. No token was left over. [Report](phase4/README.md#v291-direct-stop-on-the-interrupt-path) · [Updated checklist](phase4/README.md#v291-camera-checklist) · [8 simulator screenshots](phase4/replay/v291-display-observations.md) · **Camera tests remain on hold.**

## V290 Matched completion before the close

The client queued its close only after command 27 completed and the driver blocked again. [Report](phase4/README.md#v290-matched-completion-before-the-close) · [Updated checklist](phase4/README.md#v290-camera-checklist) · [8 simulator screenshots](phase4/replay/v290-display-observations.md) · **Camera tests remain on hold.**

## V289 Command 27 without signal reuse

The later interrupt led to a blocking command 27 wait before any close was queued. [Report](phase4/README.md#v289-command-27-without-signal-reuse) · [Updated checklist](phase4/README.md#v289-camera-checklist) · [8 simulator screenshots](phase4/replay/v289-display-observations.md) · **Camera tests remain on hold.**

## V288 Kind 1 after enable publication

After enable the same kind 1 reply generated packet 10 with no earlier timeout or manual resume. [Report](phase4/README.md#v288-kind-1-after-enable-publication) · [Updated checklist](phase4/README.md#v288-camera-checklist) · [8 simulator screenshots](phase4/replay/v288-display-observations.md) · **Camera tests remain on hold.**

## V287 Late notification to the waiting driver

An interrupt after enable delivered command 21 to the blocked driver. The client stayed on its queue. [Report](phase4/README.md#v287-late-notification-to-the-waiting-driver) · [Updated checklist](phase4/README.md#v287-camera-checklist) · [8 simulator screenshots](phase4/replay/v287-display-observations.md) · **Camera tests remain on hold.**

## V286 Kind 1 before enable publication

The pending reply reached the first callback while enable was clear. The client received no packet 10. [Report](phase4/README.md#v286-kind-1-before-enable-publication) · [Updated checklist](phase4/README.md#v286-camera-checklist) · [8 simulator screenshots](phase4/replay/v286-display-observations.md) · **Camera tests remain on hold.**

## V285 Enable publication on the quiet path

The worker blocked on its next receive before the client set its enable field. The timer and completion were then empty. [Report](phase4/README.md#v285-enable-publication-on-the-quiet-path) · [Updated checklist](phase4/README.md#v285-camera-checklist) · [8 simulator screenshots](phase4/replay/v285-display-observations.md) · **Camera tests remain on hold.**

## V284 Direct completion of command 22

The command 22 signal made the waiting client ready. No surplus token appeared. [Report](phase4/README.md#v284-direct-completion-of-command-22) · [Updated checklist](phase4/README.md#v284-camera-checklist) · [8 simulator screenshots](phase4/replay/v284-display-observations.md) · **Camera tests remain on hold.**

## V283 Scan while the client waits

Both scan outcomes reached the completion with the client still waiting for command 22. [Report](phase4/README.md#v283-scan-while-the-client-waits) · [Updated checklist](phase4/README.md#v283-camera-checklist) · [8 simulator screenshots](phase4/replay/v283-display-observations.md) · **Camera tests remain on hold.**

## V282 Enable without an earlier token

The client blocked on command 22 with the enable field clear and the worker selected. [Report](phase4/README.md#v282-enable-without-an-earlier-token) · [Updated checklist](phase4/README.md#v282-camera-checklist) · [8 simulator screenshots](phase4/replay/v282-display-observations.md) · **Camera tests remain on hold.**

## V281 On time setup without a resume

An on-time setup completion delivered the open with no surplus signal or diagnostic. [Report](phase4/README.md#v281-on-time-setup-without-a-resume) · [Updated checklist](phase4/README.md#v281-camera-checklist) · [8 simulator screenshots](phase4/replay/v281-display-observations.md) · **Camera tests remain on hold.**

## V280 Alternate enable and the USB completion

Alternate enable restored its own lock and left the separate USB completion available. [Report](phase4/README.md#v280-alternate-enable-and-the-usb-completion) · [Updated checklist](phase4/README.md#v280-camera-checklist) · [8 simulator screenshots](phase4/replay/v280-display-observations.md) · **Camera tests remain on hold.**

## V279 Next open on the original client stack

The client received the alternate open after the earlier USB object had been released. [Report](phase4/README.md#v279-next-open-on-the-original-client-stack) · [Updated checklist](phase4/README.md#v279-camera-checklist) · [8 simulator screenshots](phase4/replay/v279-display-observations.md) · **Camera tests remain on hold.**

## V278 Alternate open before progress publication

The alternate callback queued an open before the alternate progress field reached 2. [Report](phase4/README.md#v278-alternate-open-before-progress-publication) · [Updated checklist](phase4/README.md#v278-camera-checklist) · [8 simulator screenshots](phase4/replay/v278-display-observations.md) · **Camera tests remain on hold.**

## V277 The alternate selector takes effect

The client published selector 1 before notifying the already initialized alternate driver. [Report](phase4/README.md#v277-the-alternate-selector-takes-effect) · [Updated checklist](phase4/README.md#v277-camera-checklist) · [8 simulator screenshots](phase4/replay/v277-display-observations.md) · **Camera tests remain on hold.**

## V276 USB retirement before alternate selection

The USB object was retired and the callback entries returned to their defaults before the next selector call. [Report](phase4/README.md#v276-usb-retirement-before-alternate-selection) · [Updated checklist](phase4/README.md#v276-camera-checklist) · [8 simulator screenshots](phase4/replay/v276-display-observations.md) · **Camera tests remain on hold.**

## V275 Stop return with one spare signal

The original stop wait returned zero after the worker blocked again. Its timer cleared and one completion remained. [Report](phase4/README.md#v275-stop-return-with-one-spare-signal) · [Updated checklist](phase4/README.md#v275-camera-checklist) · [8 simulator screenshots](phase4/replay/v275-display-observations.md) · **Camera tests remain on hold.**

## V274 The stop signal arrives second

Command 23 left a second signal available with the client already ready. [Report](phase4/README.md#v274-the-stop-signal-arrives-second) · [Updated checklist](phase4/README.md#v274-camera-checklist) · [8 simulator screenshots](phase4/replay/v274-display-observations.md) · **Camera tests remain on hold.**

## V273 Stop dispatch after the client wake

The worker received the queued stop before the newly ready client ran. [Report](phase4/README.md#v273-stop-dispatch-after-the-client-wake) · [Updated checklist](phase4/README.md#v273-camera-checklist) · [8 simulator screenshots](phase4/replay/v273-display-observations.md) · **Camera tests remain on hold.**

## V272 Inactive and delayed command 27 inputs

An inactive input and a delayed ready bit both led to a wake before the worker took command 23. [Report](phase4/README.md#v272-inactive-and-delayed-command-27-inputs) · [Updated checklist](phase4/README.md#v272-camera-checklist) · [8 simulator screenshots](phase4/replay/v272-display-observations.md) · **Camera tests remain on hold.**

## V271 Command 27 wakes the stop waiter

The completion from command 27 made the client waiting for command 23 ready. The stop message remained queued. [Report](phase4/README.md#v271-command-27-wakes-the-stop-waiter) · [Updated checklist](phase4/README.md#v271-camera-checklist) · [8 simulator screenshots](phase4/replay/v271-display-observations.md) · **Camera tests remain on hold.**

## V270 Worker selected by the stop wait

The stop wait armed a 10 second timer. The selected worker decoded 27 with command 23 still queued. [Report](phase4/README.md#v270-worker-selected-by-the-stop-wait) · [Updated checklist](phase4/README.md#v270-camera-checklist) · [8 simulator screenshots](phase4/replay/v270-display-observations.md) · **Camera tests remain on hold.**

## V269 Stop queued behind command 27

The client processed its close and queued command 23 before command 27 ran. [Report](phase4/README.md#v269-stop-queued-behind-command-27) · [Updated checklist](phase4/README.md#v269-camera-checklist) · [8 simulator screenshots](phase4/replay/v269-display-observations.md) · **Camera tests remain on hold.**

## V268 Client close before driver dispatch

The successful wait changed USB progress from 2 to 1 and queued a close on the same client. [Report](phase4/README.md#v268-client-close-before-driver-dispatch) · [Updated checklist](phase4/README.md#v268-camera-checklist) · [8 simulator screenshots](phase4/replay/v268-display-observations.md) · **Camera tests remain on hold.**

## V267 Command 27 consumes the prior completion

Command 27 used the signal left by command 22. Clearing that signal made the client block for the worker. [Report](phase4/README.md#v267-command-27-consumes-the-prior-completion) · [Updated checklist](phase4/README.md#v267-camera-checklist) · [8 simulator screenshots](phase4/replay/v267-display-observations.md) · **Camera tests remain on hold.**

## V266 Command selected by packet 10

Packet 10 entered the command 27 sender while the driver waited and one prior signal was available. [Report](phase4/README.md#v266-command-selected-by-packet-10) · [Updated checklist](phase4/README.md#v266-camera-checklist) · [8 simulator screenshots](phase4/replay/v266-display-observations.md) · **Camera tests remain on hold.**

## V265 Client dispatch of packet 10

The next empty driver receive selected the client. Its original receive frame returned packet 10. [Report](phase4/README.md#v265-client-dispatch-of-packet-10) · [Updated checklist](phase4/README.md#v265-camera-checklist) · [8 simulator screenshots](phase4/replay/v265-display-observations.md) · **Camera tests remain on hold.**

## V264 Packet 10 delivery from the worker

Packet 10 reached the waiting client directly. The worker remained at the head of priority 25. [Report](phase4/README.md#v264-packet-10-delivery-from-the-worker) · [Updated checklist](phase4/README.md#v264-camera-checklist) · [8 simulator screenshots](phase4/replay/v264-display-observations.md) · **Camera tests remain on hold.**

## V263 Packet selection for reply kind 1

The first registered callback selected packet 10 with selector 2 and advanced the client counter from zero to one. [Report](phase4/README.md#v263-packet-selection-for-reply-kind-1) · [Updated checklist](phase4/README.md#v263-camera-checklist) · [8 simulator screenshots](phase4/replay/v263-display-observations.md) · **Camera tests remain on hold.**

## V262 Client fields cleared by reply kind 13

The second registered callback cleared client offsets 44 and 60. The enable field and completion remained set. [Report](phase4/README.md#v262-client-fields-cleared-by-reply-kind-13) · [Updated checklist](phase4/README.md#v262-camera-checklist) · [8 simulator screenshots](phase4/replay/v262-display-observations.md) · **Camera tests remain on hold.**

## V261 Status storage for reply kind 12

Kind 12 combined the last two fields into a status word and left the completion available. [Report](phase4/README.md#v261-status-storage-for-reply-kind-12) · [Updated checklist](phase4/README.md#v261-camera-checklist) · [8 simulator screenshots](phase4/replay/v261-display-observations.md) · **Camera tests remain on hold.**

## V260 Delayed reply through the worker poll

Zero, one and four unmatched polls all reached acknowledgement when the reply bit arrived. [Report](phase4/README.md#v260-delayed-reply-through-the-worker-poll) · [Updated checklist](phase4/README.md#v260-camera-checklist) · [8 simulator screenshots](phase4/replay/v260-display-observations.md) · **Camera tests remain on hold.**

## V259 Reply acknowledgement and driver completion

A matching poll led to four field reads and a reply acknowledgement. The completion stayed available. [Report](phase4/README.md#v259-reply-acknowledgement-and-driver-completion) · [Updated checklist](phase4/README.md#v259-camera-checklist) · [8 simulator screenshots](phase4/replay/v259-display-observations.md) · **Camera tests remain on hold.**

## V258 Inactive input during reply handling

A reply still present at dispatch entered the handler. With the input inactive the handler reported the condition and returned without consuming the signal. [Report](phase4/README.md#v258-inactive-input-during-reply-handling) · [Updated checklist](phase4/README.md#v258-camera-checklist) · [8 simulator screenshots](phase4/replay/v258-display-observations.md) · **Camera tests remain on hold.**

## V257 Reply cleared before dispatch

Command 21 left the completion count unchanged when the reply bit had cleared by the next read. [Report](phase4/README.md#v257-reply-cleared-before-dispatch) · [Updated checklist](phase4/README.md#v257-camera-checklist) · [8 simulator screenshots](phase4/replay/v257-display-observations.md) · **Camera tests remain on hold.**

## V256 Three empty receives

After a quiet scan the driver blocked again. The client, manager and driver each waited on a different queue and one completion remained available. [Report](phase4/README.md#v256-three-empty-receives) · [Updated checklist](phase4/README.md#v256-camera-checklist) · [8 simulator screenshots](phase4/replay/v256-display-observations.md) · **Camera tests remain on hold.**

## V255 Command 22 completion ownership

The worker gave the completion semaphore with no waiter. One token remained even with a reply already queued. [Report](phase4/README.md#v255-command-22-completion-ownership) · [Updated checklist](phase4/README.md#v255-camera-checklist) · [8 simulator screenshots](phase4/replay/v255-display-observations.md) · **Camera tests remain on hold.**

## V254 Registration before command 22 completion

Registration results 0 and 5 both reached the completion call with the same queue contents. [Report](phase4/README.md#v254-registration-before-command-22-completion) · [Updated checklist](phase4/README.md#v254-camera-checklist) · [8 simulator screenshots](phase4/replay/v254-display-observations.md) · **Camera tests remain on hold.**

## V253 Which scan sample queues command 21

Only the last register 24 sample determined whether command 21 appeared in the driver queue. [Report](phase4/README.md#v253-which-scan-sample-queues-command-21) · [Updated checklist](phase4/README.md#v253-camera-checklist) · [8 simulator screenshots](phase4/replay/v253-display-observations.md) · **Camera tests remain on hold.**

## V252 Driver setup before the register scan

Command 22 cleared bit 0x800 and preserved the other supplied mask bits. The completion count stayed zero. [Report](phase4/README.md#v252-driver-setup-before-the-register-scan) · [Updated checklist](phase4/README.md#v252-camera-checklist) · [8 simulator screenshots](phase4/replay/v252-display-observations.md) · **Camera tests remain on hold.**

## V251 Command 22 after early enable

The worker selected command 22 after releasing the message storage. The client was already enabled and waiting for its next message. [Report](phase4/README.md#v251-command-22-after-early-enable) · [Updated checklist](phase4/README.md#v251-camera-checklist) · [8 simulator screenshots](phase4/replay/v251-display-observations.md) · **Camera tests remain on hold.**

## V250 Which completion enabled the client

After an explicit manager resume, the client used the late command 24 signal to finish its command 22 wait before the driver decoded 22. [Report](phase4/README.md#v250-which-completion-enabled-the-client) · [Updated checklist](phase4/README.md#v250-camera-checklist) · [8 simulator screenshots](phase4/replay/v250-display-observations.md) · **Camera tests remain on hold.**

## V249 Suspension after the late completion

The registered diagnostic suspended the manager. The worker and client remained on separate queues and the completion count stayed at one. [Report](phase4/README.md#v249-suspension-after-the-late-completion) · [Updated checklist](phase4/README.md#v249-camera-checklist) · [8 simulator screenshots](phase4/replay/v249-display-observations.md) · **Camera tests remain on hold.**

## V248 Timer callback before completion

Expiry first returned 9 and reached diagnostic 0x20c with one late completion available. [Report](phase4/README.md#v248-timer-callback-before-completion) · [Updated checklist](phase4/README.md#v248-camera-checklist) · [8 simulator screenshots](phase4/replay/v248-display-observations.md) · **Camera tests remain on hold.**

## V247 Completion before the timer callback

A signal before the deadline callback preserved success even though the manager ran after the callback. [Report](phase4/README.md#v247-completion-before-the-timer-callback) · [Updated checklist](phase4/README.md#v247-camera-checklist) · [8 simulator screenshots](phase4/replay/v247-display-observations.md) · **Camera tests remain on hold.**

## V246 Second lock release in the manager

The manager released the already available binary lock. The call returned zero and the count stayed at one. [Report](phase4/README.md#v246-second-lock-release-in-the-manager) · [Updated checklist](phase4/README.md#v246-camera-checklist) · [8 simulator screenshots](phase4/replay/v246-display-observations.md) · **Camera tests remain on hold.**

## V245 Timer cleanup at the wait return

The timer stayed linked after the worker released the lock and blocked again. The returning manager removed it. [Report](phase4/README.md#v245-timer-cleanup-at-the-wait-return) · [Updated checklist](phase4/README.md#v245-camera-checklist) · [8 simulator screenshots](phase4/replay/v245-display-observations.md) · **Camera tests remain on hold.**

## V244 Completion before driver lock release

The first signal made the manager ready behind the worker. The timer was still linked and the lock count was still zero. [Report](phase4/README.md#v244-completion-before-driver-lock-release) · [Updated checklist](phase4/README.md#v244-camera-checklist) · [8 simulator screenshots](phase4/replay/v244-display-observations.md) · **Camera tests remain on hold.**

## V243 Command 24 on the driver queue

The manager queued command 24 and blocked. The selected worker received that exact message from the ten entry ring. [Report](phase4/README.md#v243-command-24-on-the-driver-queue) · [Updated checklist](phase4/README.md#v243-camera-checklist) · [8 simulator screenshots](phase4/replay/v243-display-observations.md) · **Camera tests remain on hold.**

## V242 Command 24 without an available signal

An empty completion put the manager on a 15 second timer and left the worker running. [Report](phase4/README.md#v242-command-24-without-an-available-signal) · [Updated checklist](phase4/README.md#v242-camera-checklist) · [8 simulator screenshots](phase4/replay/v242-display-observations.md) · **Camera tests remain on hold.**

## V241 Two takes in the cold open

A preexisting completion let the manager consume one signal and finish the open without blocking. [Report](phase4/README.md#v241-two-takes-in-the-cold-open) · [Updated checklist](phase4/README.md#v241-camera-checklist) · [8 simulator screenshots](phase4/replay/v241-display-observations.md) · **Camera tests remain on hold.**

## V240 Return from lock preemption

When the higher priority waiter blocked, the manager resumed and published selector 2 ahead of the client. [Report](phase4/README.md#v240-return-from-lock-preemption) · [Updated checklist](phase4/README.md#v240-camera-checklist) · [8 simulator screenshots](phase4/replay/v240-display-observations.md) · **Camera tests remain on hold.**

## V239 Higher priority lock waiter

The priority 24 waiter interrupted the manager before selector publication. The client stayed behind the manager. [Report](phase4/README.md#v239-higher-priority-lock-waiter) · [Updated checklist](phase4/README.md#v239-camera-checklist) · [8 simulator screenshots](phase4/replay/v239-display-observations.md) · **Camera tests remain on hold.**

## V238 Order after waking a lock waiter

An equal priority waiter joined behind the client. A lower priority waiter occupied a separate row. [Report](phase4/README.md#v238-order-after-waking-a-lock-waiter) · [Updated checklist](phase4/README.md#v238-camera-checklist) · [8 simulator screenshots](phase4/replay/v238-display-observations.md) · **Camera tests remain on hold.**

## V237 Driver lock release without a waiter

With an empty lock wait list the manager published selector 2 and the client then reached command 22. [Report](phase4/README.md#v237-driver-lock-release-without-a-waiter) · [Updated checklist](phase4/README.md#v237-camera-checklist) · [8 simulator screenshots](phase4/replay/v237-display-observations.md) · **Camera tests remain on hold.**

## V236 Return after the client blocks

A manager whose 200 ms delay expired resumed when the client blocked on an empty queue. [Report](phase4/README.md#v236-return-after-the-client-blocks) · [Updated checklist](phase4/README.md#v236-camera-checklist) · [8 simulator screenshots](phase4/replay/v236-display-observations.md) · **Camera tests remain on hold.**

## V235 Manager wake at the sleep deadline

At 20 ms the manager rejoined the ready list behind the running client. [Report](phase4/README.md#v235-manager-wake-at-the-sleep-deadline) · [Updated checklist](phase4/README.md#v235-camera-checklist) · [8 simulator screenshots](phase4/replay/v235-display-observations.md) · **Camera tests remain on hold.**

## V234 Zero delay and one millisecond sleep

A zero delay left the manager running. One millisecond put the manager on the timer list and selected the client. [Report](phase4/README.md#v234-zero-delay-and-one-millisecond-sleep) · [Updated checklist](phase4/README.md#v234-camera-checklist) · [8 simulator screenshots](phase4/replay/v234-display-observations.md) · **Camera tests remain on hold.**

## V233 Clock service with an empty timer list

The manager stayed first at all five supplied clock values with an empty timer list. [Report](phase4/README.md#v233-clock-service-with-an-empty-timer-list) · [Updated checklist](phase4/README.md#v233-camera-checklist) · [8 simulator screenshots](phase4/replay/v233-display-observations.md) · **Camera tests remain on hold.**

## V232 Interrupt return with two tasks ready

Interrupt return kept the manager current unless the replay requested rotation first. [Report](phase4/README.md#v232-interrupt-return-with-two-tasks-ready) · [Updated checklist](phase4/README.md#v232-camera-checklist) · [8 simulator screenshots](phase4/replay/v232-display-observations.md) · **Camera tests remain on hold.**

## V231 Nested dispatch holds

The inner release left the manager running. The outer release selected the client. [Report](phase4/README.md#v231-nested-dispatch-holds) · [Updated checklist](phase4/README.md#v231-camera-checklist) · [8 simulator screenshots](phase4/replay/v231-display-observations.md) · **Camera tests remain on hold.**

## V230 Requests to rotate the ready list

The current row and explicit row 25 both rotated. A request for the empty row 24 succeeded without moving either task. [Report](phase4/README.md#v230-requests-to-rotate-the-ready-list) · [Updated checklist](phase4/README.md#v230-camera-checklist) · [8 simulator screenshots](phase4/replay/v230-display-observations.md) · **Camera tests remain on hold.**

## V229 End of the seven packet sequence

After all seven packets the client and driver queues had no outstanding messages. One signal remained available. [Report](phase4/README.md#v229-end-of-the-seven-packet-sequence) · [Updated checklist](phase4/README.md#v229-camera-checklist) · [8 simulator screenshots](phase4/replay/v229-display-observations.md) · **Camera tests remain on hold.**

## V228 Seventh packet stop and completion

The new command 22 worker supplied a signal. The seventh packet consumed it in the stop wait with command 23 still queued. [Report](phase4/README.md#v228-seventh-packet-stop-and-completion) · [Updated checklist](phase4/README.md#v228-camera-checklist) · [8 simulator screenshots](phase4/replay/v228-display-observations.md) · **Camera tests remain on hold.**

## V227 Generated close on the resumed client

The sixth open generated a seventh packet, a close. Its enable wait took the prior stop signal while command 22 was still queued. [Report](phase4/README.md#v227-generated-close-on-the-resumed-client) · [Updated checklist](phase4/README.md#v227-camera-checklist) · [8 simulator screenshots](phase4/replay/v227-display-observations.md) · **Camera tests remain on hold.**

## V226 Reuse during the USB handoff

With reuse set, the client requested a 200 ms delay and kept the alternate object through entry to shutdown. [Report](phase4/README.md#v226-reuse-during-the-usb-handoff) · [Updated checklist](phase4/README.md#v226-camera-checklist) · [8 simulator screenshots](phase4/replay/v226-display-observations.md) · **Camera tests remain on hold.**

## V225 Reopen after the stop report control

A supplied report return allowed cleanup. A subsequent open installed a third object in both USB rows without changing the alternate rows. [Report](phase4/README.md#v225-reopen-after-the-stop-report-control) · [Updated checklist](phase4/README.md#v225-camera-checklist) · [8 simulator screenshots](phase4/replay/v225-display-observations.md) · **Camera tests remain on hold.**

## V224 Client release after two stops

A successful stop wait released the new client. The alternate event contexts and USB row 2 retained their values at return. [Report](phase4/README.md#v224-client-release-after-two-stops) · [Updated checklist](phase4/README.md#v224-camera-checklist) · [8 simulator screenshots](phase4/replay/v224-display-observations.md) · **Camera tests remain on hold.**

## V223 Client ownership at stop expiry

At the stop expiry report both drivers were inactive and the USB client was still published. [Report](phase4/README.md#v223-client-ownership-at-stop-expiry) · [Updated checklist](phase4/README.md#v223-camera-checklist) · [8 simulator screenshots](phase4/replay/v223-display-observations.md) · **Camera tests remain on hold.**

## V222 Stop order across two active drivers

The close requested alternate event 4 and then USB command 23. Both enable flags were clear at the USB wait. [Report](phase4/README.md#v222-stop-order-across-two-active-drivers) · [Updated checklist](phase4/README.md#v222-camera-checklist) · [8 simulator screenshots](phase4/replay/v222-display-observations.md) · **Camera tests remain on hold.**

## V221 Close from the inactive alternate level

The client decoded its pending close and entered alternate stop with both enable flags still set. [Report](phase4/README.md#v221-close-from-the-inactive-alternate-level) · [Updated checklist](phase4/README.md#v221-camera-checklist) · [8 simulator screenshots](phase4/replay/v221-display-observations.md) · **Camera tests remain on hold.**

## V220 Pending close across USB enable

The alternate close packet survived the successful USB enable wait with the new client still installed. [Report](phase4/README.md#v220-pending-close-across-usb-enable) · [Updated checklist](phase4/README.md#v220-camera-checklist) · [8 simulator screenshots](phase4/replay/v220-display-observations.md) · **Camera tests remain on hold.**

## V219 Shared owner gate on alternate notification

The active owner posted a close for all three alternate service results. Clearing the owner flag suppressed each post. [Report](phase4/README.md#v219-shared-owner-gate-on-alternate-notification) · [Updated checklist](phase4/README.md#v219-camera-checklist) · [8 simulator screenshots](phase4/replay/v219-display-observations.md) · **Camera tests remain on hold.**

## V218 Close notification during USB handoff

The falling alternate level posted a close to the shared client before the lock release and USB enable. [Report](phase4/README.md#v218-close-notification-during-usb-handoff) · [Updated checklist](phase4/README.md#v218-camera-checklist) · [8 simulator screenshots](phase4/replay/v218-display-observations.md) · **Camera tests remain on hold.**

## V217 Alternate shutdown before USB enable

The alternate level cleared before the driver sent its notification. USB enable was still inactive. [Report](phase4/README.md#v217-alternate-shutdown-before-usb-enable) · [Updated checklist](phase4/README.md#v217-camera-checklist) · [8 simulator screenshots](phase4/replay/v217-display-observations.md) · **Camera tests remain on hold.**

## V216 Callback owners during the sixth open

The USB record acquired two new event contexts while both alternate contexts still referred to the previous client. [Report](phase4/README.md#v216-callback-owners-during-the-sixth-open) · [Updated checklist](phase4/README.md#v216-camera-checklist) · [8 simulator screenshots](phase4/replay/v216-display-observations.md) · **Camera tests remain on hold.**

## V215 Sixth packet on the alternate client stack

The sixth packet requested another command 22. A prior completion was available before the new wait. [Report](phase4/README.md#v215-sixth-packet-on-the-alternate-client-stack) · [Updated checklist](phase4/README.md#v215-camera-checklist) · [8 simulator screenshots](phase4/replay/v215-display-observations.md) · **Camera tests remain on hold.**

## V214 Rotation after the selector store

Rotating the priority 25 row one store later gave the client a USB handle and command 22 before the timer. [Report](phase4/README.md#v214-rotation-after-the-selector-store) · [Updated checklist](phase4/README.md#v214-camera-checklist) · [8 simulator screenshots](phase4/replay/v214-display-observations.md) · **Camera tests remain on hold.**

## V213 Equal priority rotation before release

An explicit rotation put the newly ready client first at priority 25. Its open reached line 0x52C. [Report](phase4/README.md#v213-equal-priority-rotation-before-release) · [Updated checklist](phase4/README.md#v213-camera-checklist) · [8 simulator screenshots](phase4/replay/v213-display-observations.md) · **Camera tests remain on hold.**

## V212 Higher priority client comparison

Changing the blocked client to priority 24 selected it inside the open post. The early open reached report 0x52C. [Report](phase4/README.md#v212-higher-priority-client-comparison) · [Updated checklist](phase4/README.md#v212-camera-checklist) · [8 simulator screenshots](phase4/replay/v212-display-observations.md) · **Camera tests remain on hold.**

## V211 Command 22 after equal priority delivery

The manager retained its turn after the open. The client posted command 22 after timer registration when the manager blocked. [Report](phase4/README.md#v211-command-22-after-equal-priority-delivery) · [Updated checklist](phase4/README.md#v211-camera-checklist) · [8 simulator screenshots](phase4/replay/v211-display-observations.md) · **Camera tests remain on hold.**

## V210 Cold closes before the waiting open

The client drained two close packets without constructing an object. Its next receive selected the manager. [Report](phase4/README.md#v210-cold-closes-before-the-waiting-open) · [Updated checklist](phase4/README.md#v210-camera-checklist) · [8 simulator screenshots](phase4/replay/v210-display-observations.md) · **Camera tests remain on hold.**

## V209 First receive after manager blocking

The manager blocked on a second empty queue. The selected client returned from its receive with the open and selector 2. [Report](phase4/README.md#v209-first-receive-after-manager-blocking) · [Updated checklist](phase4/README.md#v209-camera-checklist) · [8 simulator screenshots](phase4/replay/v209-display-observations.md) · **Camera tests remain on hold.**

## V208 Manager callback with a blocked client

The registered callback delivered its open at selector zero. The manager stayed current through USB publication and timer registration. [Report](phase4/README.md#v208-manager-callback-with-a-blocked-client) · [Updated checklist](phase4/README.md#v208-camera-checklist) · [8 simulator screenshots](phase4/replay/v208-display-observations.md) · **Camera tests remain on hold.**

## V207 Client delivery and scheduling

Direct delivery woke the client at the end of the ready list. Four further scheduler checks retained the manager. [Report](phase4/README.md#v207-client-delivery-and-scheduling) · [Updated checklist](phase4/README.md#v207-camera-checklist) · [8 simulator screenshots](phase4/replay/v207-display-observations.md) · **Camera tests remain on hold.**

## V206 Client queue blocking

A blocking receive removed the client from the equal priority list and selected the manager. [Report](phase4/README.md#v206-client-queue-blocking) · [Updated checklist](phase4/README.md#v206-camera-checklist) · [8 simulator screenshots](phase4/replay/v206-display-observations.md) · **Camera tests remain on hold.**

## V205 Ready list tie breaking

At equal priority the scheduler picked the first task inserted. Reversing insertion reversed the result. [Report](phase4/README.md#v205-ready-list-tie-breaking) · [Updated checklist](phase4/README.md#v205-camera-checklist) · [8 simulator screenshots](phase4/replay/v205-display-observations.md) · **Camera tests remain on hold.**

## V204 Task priority forwarding

Both task wrappers passed the requested priority to the kernel without changing it. [Report](phase4/README.md#v204-task-priority-forwarding) · [Updated checklist](phase4/README.md#v204-camera-checklist) · [8 simulator screenshots](phase4/replay/v204-display-observations.md) · **Camera tests remain on hold.**

## V203 Worker creation cleanup

Five supplied construction failures released the acquired worker resources in reverse order. The manager still recorded result 5. [Report](phase4/README.md#v203-worker-creation-cleanup) · [Updated checklist](phase4/README.md#v203-camera-checklist) · [8 simulator screenshots](phase4/replay/v203-display-observations.md) · **Camera tests remain on hold.**

## V202 Manager storage before task creation

Secondary storage had 1200 entries and two empty cursors when task creation was requested. Manager publication came later. [Report](phase4/README.md#v202-manager-storage-before-task-creation) · [Updated checklist](phase4/README.md#v202-camera-checklist) · [8 simulator screenshots](phase4/replay/v202-display-observations.md) · **Camera tests remain on hold.**

## V201 Manager queue and task creation

The manager requested a 1200 entry queue and a second store before creating the worker at priority 25. [Report](phase4/README.md#v201-manager-queue-and-task-creation) · [Updated checklist](phase4/README.md#v201-camera-checklist) · [8 simulator screenshots](phase4/replay/v201-display-observations.md) · **Camera tests remain on hold.**

## V200 Cold manager priority

The manager and client both requested priority 25. Two close packets preceded the manager request. [Report](phase4/README.md#v200-cold-manager-priority) · [Updated checklist](phase4/README.md#v200-camera-checklist) · [8 simulator screenshots](phase4/replay/v200-display-observations.md) · **Camera tests remain on hold.**

## V199 USB selection and timer registration after resume

The alternate client ran while setup stayed suspended. Only the explicit resume reached the next open, USB selection and timer registration. [Report](phase4/README.md#v199-usb-selection-and-timer-registration-after-resume) · [Updated checklist](phase4/README.md#v199-camera-checklist) · [8 simulator screenshots](phase4/replay/v199-display-observations.md) · **Camera tests remain on hold.**

## V198 Manager state during the timer retry

Message 8 checked the manager state after the requested 100 ms sleep. Only final state 2 led to a repost. [Report](phase4/README.md#v198-manager-state-during-the-timer-retry) · [Updated checklist](phase4/README.md#v198-camera-checklist) · [8 simulator screenshots](phase4/replay/v198-display-observations.md) · **Camera tests remain on hold.**

## V197 Timer message delivery under queue pressure

When the first send failed, the timer path released the first envelope and submitted a replacement around the same message 8 payload. [Report](phase4/README.md#v197-timer-message-delivery-under-queue-pressure) · [Updated checklist](phase4/README.md#v197-camera-checklist) · [8 simulator screenshots](phase4/replay/v197-display-observations.md) · **Camera tests remain on hold.**

## V196 Manager timer at the second timeout

Status 1 led to a second wait on the same handle. Neither expiry had a new manager timer available. [Report](phase4/README.md#v196-manager-timer-at-the-second-timeout) · [Updated checklist](phase4/README.md#v196-camera-checklist) · [8 simulator screenshots](phase4/replay/v196-display-observations.md) · **Camera tests remain on hold.**

## V195 Manager timer at the first timeout

Command 24 reached its expiry diagnostic with no open posted or timer registered. The timer appeared after a supplied return. [Report](phase4/README.md#v195-manager-timer-at-the-first-timeout) · [Updated checklist](phase4/README.md#v195-camera-checklist) · [8 simulator screenshots](phase4/replay/v195-display-observations.md) · **Camera tests remain on hold.**

## V194 Alternate client enable during suspension

The client consumed the alternate open and enabled its driver. Setup stayed suspended through both wake requests and four scheduler checks. [Report](phase4/README.md#v194-alternate-client-enable-during-suspension) · [Updated checklist](phase4/README.md#v194-camera-checklist) · [8 simulator screenshots](phase4/replay/v194-display-observations.md) · **Camera tests remain on hold.**

## V193 Second alternate client open

The second alternate open replaced both registered contexts while using the same driver and completion routine. [Report](phase4/README.md#v193-second-alternate-client-open) · [Updated checklist](phase4/README.md#v193-camera-checklist) · [8 simulator screenshots](phase4/replay/v193-display-observations.md) · **Camera tests remain on hold.**

## V192 Alternate registrations at client release

The alternate close helper restored the completion slot and row 1. Row 2 retained its values at release and return. [Report](phase4/README.md#v192-alternate-registrations-at-client-release) · [Updated checklist](phase4/README.md#v192-camera-checklist) · [8 simulator screenshots](phase4/replay/v192-display-observations.md) · **Camera tests remain on hold.**

## V191 Alternate callback delivery

Both registrations forwarded message 5 with the supplied token. The inactive owner made no further posts. [Report](phase4/README.md#v191-alternate-callback-delivery) · [Updated checklist](phase4/README.md#v191-camera-checklist) · [8 simulator screenshots](phase4/replay/v191-display-observations.md) · **Camera tests remain on hold.**

## V190 Alternate client callback installation

The alternate open installed the current client in event rows 1 and 2 and retained row 0. [Report](phase4/README.md#v190-alternate-client-callback-installation) · [Updated checklist](phase4/README.md#v190-camera-checklist) · [8 simulator screenshots](phase4/replay/v190-display-observations.md) · **Camera tests remain on hold.**

## V189 Alternate driver construction

The constructor copied a 92-byte template and replaced two service fields. The published driver slot did not change during construction. [Report](phase4/README.md#v189-alternate-driver-construction) · [Updated checklist](phase4/README.md#v189-camera-checklist) · [8 simulator screenshots](phase4/replay/v189-display-observations.md) · **Camera tests remain on hold.**

## V188 Alternate open before setup resumes

The retained alternate driver posted an open before resume. Explicitly resuming setup posted a second open. [Report](phase4/README.md#v188-alternate-open-before-setup-resumes) · [Updated checklist](phase4/README.md#v188-camera-checklist) · [8 simulator screenshots](phase4/replay/v188-display-observations.md) · **Camera tests remain on hold.**

## V187 Alternate selection during suspended setup

The close reached alternate mode 1 and left one USB completion pending. Neither suspended task continued before explicit resume. [Report](phase4/README.md#v187-alternate-selection-during-suspended-setup) · [Updated checklist](phase4/README.md#v187-camera-checklist) · [8 simulator screenshots](phase4/replay/v187-display-observations.md) · **Camera tests remain on hold.**

## V186 Client cleanup during suspended setup

Releasing the client restored the default callbacks. The selector stayed 2 with mode and USB progress zero, and setup remained suspended. [Report](phase4/README.md#v186-client-cleanup-during-suspended-setup) · [Updated checklist](phase4/README.md#v186-camera-checklist) · [8 simulator screenshots](phase4/replay/v186-display-observations.md) · **Camera tests remain on hold.**

## V185 Client dispatch between publication stores

The selector alone allowed the client to open. Client enable and the returning manager both published mode 2. [Report](phase4/README.md#v185-client-dispatch-between-publication-stores) · [Updated checklist](phase4/README.md#v185-camera-checklist) · [8 simulator screenshots](phase4/replay/v185-display-observations.md) · **Camera tests remain on hold.**

## V184 Client dispatch after publication

The same packets opened a USB client and posted command 22 after selector publication and before timer registration. [Report](phase4/README.md#v184-client-dispatch-after-publication) · [Updated checklist](phase4/README.md#v184-camera-checklist) · [8 simulator screenshots](phase4/replay/v184-display-observations.md) · **Camera tests remain on hold.**

## V183 Client dispatch before driver release

Running the client before driver release reached diagnostic 0x52C with no published object. Continuing the manager then published 2. [Report](phase4/README.md#v183-client-dispatch-before-driver-release) · [Updated checklist](phase4/README.md#v183-camera-checklist) · [8 simulator screenshots](phase4/replay/v183-display-observations.md) · **Camera tests remain on hold.**

## V182 USB open before selector publication

The registered USB callback posted an open after the two cold closes while selector and mode were still zero. The timer call came later. [Report](phase4/README.md#v182-usb-open-before-selector-publication) · [Updated checklist](phase4/README.md#v182-camera-checklist) · [8 simulator screenshots](phase4/replay/v182-display-observations.md) · **Camera tests remain on hold.**

## V181 USB publication with an active driver

With the driver already active and status 2 retained, the manager published USB without posting command 24. Configuration value 3 skipped publication. [Report](phase4/README.md#v181-usb-publication-with-an-active-driver) · [Updated checklist](phase4/README.md#v181-camera-checklist) · [8 simulator screenshots](phase4/replay/v181-display-observations.md) · **Camera tests remain on hold.**

## V180 Setup preparation and timer ownership

Configuration value 3 skipped choice and retained the old timer slot. The other values reached the timer only after choice returned. [Report](phase4/README.md#v180-setup-preparation-and-timer-ownership) · [Updated checklist](phase4/README.md#v180-camera-checklist) · [8 simulator screenshots](phase4/replay/v180-display-observations.md) · **Camera tests remain on hold.**

## V179 Setup transition request and reversal

A transition result of 1 deferred preparation. With other results only a nonzero manager request ran the reverse transition. [Report](phase4/README.md#v179-setup-transition-request-and-reversal) · [Updated checklist](phase4/README.md#v179-camera-checklist) · [8 simulator screenshots](phase4/replay/v179-display-observations.md) · **Camera tests remain on hold.**

## V178 Deferred setup with an unset configuration

Four local conditions deferred setup when the setting was all ones. A zero setting bypassed them. [Report](phase4/README.md#v178-deferred-setup-with-an-unset-configuration) · [Updated checklist](phase4/README.md#v178-camera-checklist) · [8 simulator screenshots](phase4/replay/v178-display-observations.md) · **Camera tests remain on hold.**

## V177 Manager sample provider

The sampled word controlled the request. Only a sample of 1 and a transition reply of 1 deferred preparation. [Report](phase4/README.md#v177-manager-sample-provider) · [Updated checklist](phase4/README.md#v177-camera-checklist) · [8 simulator screenshots](phase4/replay/v177-display-observations.md) · **Camera tests remain on hold.**

## V176 Manager row conditions

Two odd settings bypassed the optional sample when the configuration word was zero. Other pairs ran the sample first. [Report](phase4/README.md#v176-manager-row-conditions) · [Updated checklist](phase4/README.md#v176-camera-checklist) · [8 simulator screenshots](phase4/replay/v176-display-observations.md) · **Camera tests remain on hold.**

## V175 Setup configuration filters

Bit 4 of the first configuration field or a second field equal to 4, 6, 7 or 8 returned early before preparation. [Report](phase4/README.md#v175-setup-configuration-filters) · [Updated checklist](phase4/README.md#v175-camera-checklist) · [8 simulator screenshots](phase4/replay/v175-display-observations.md) · **Camera tests remain on hold.**

## V174 Manager row selection

The active index selected one of three pairs of settings. An unset index logged twice and supplied two zeroes. [Report](phase4/README.md#v174-manager-row-selection) · [Updated checklist](phase4/README.md#v174-camera-checklist) · [8 simulator screenshots](phase4/replay/v174-display-observations.md) · **Camera tests remain on hold.**

## V173 Final startup sequence release

The worker requested queue deletion and sequence release with the USB selector and mode still zero. [Report](phase4/README.md#v173-final-startup-sequence-release) · [Updated checklist](phase4/README.md#v173-camera-checklist) · [8 simulator screenshots](phase4/replay/v173-display-observations.md) · **Camera tests remain on hold.**

## V172 Final startup worker dispatch

The sequencer advanced to index 6 before reaching the final handler services. Both optional paths left the selection words zero. [Report](phase4/README.md#v172-final-startup-worker-dispatch) · [Updated checklist](phase4/README.md#v172-camera-checklist) · [8 simulator screenshots](phase4/replay/v172-display-observations.md) · **Camera tests remain on hold.**

## V171 Final startup event order

Every permutation posted index 5 only after all three pending bits cleared. The selector stayed zero. [Report](phase4/README.md#v171-final-startup-event-order) · [Updated checklist](phase4/README.md#v171-camera-checklist) · [8 simulator screenshots](phase4/replay/v171-display-observations.md) · **Camera tests remain on hold.**

## V170 Stage five callback values

The callback cleared 0x200000 for 0 and 256. Value 255 left it pending. [Report](phase4/README.md#v170-stage-five-callback-values) · [Updated checklist](phase4/README.md#v170-camera-checklist) · [8 simulator screenshots](phase4/replay/v170-display-observations.md) · **Camera tests remain on hold.**

## V169 Stage four callback preparation

The selected handler reached callback setup after a service error and, conditionally, after an allocation report. [Report](phase4/README.md#v169-stage-four-callback-preparation) · [Updated checklist](phase4/README.md#v169-camera-checklist) · [8 simulator screenshots](phase4/replay/v169-display-observations.md) · **Camera tests remain on hold.**

## V168 Stage four dispatch after USB registration

Both completion orders selected the same handler with the next mask already installed. [Report](phase4/README.md#v168-stage-four-dispatch-after-usb-registration) · [Updated checklist](phase4/README.md#v168-camera-checklist) · [8 simulator screenshots](phase4/replay/v168-display-observations.md) · **Camera tests remain on hold.**

## V167 Stage completion after a rejected post

When the post returned 9 the pending mask stayed empty. Repeating either event returned 3 without another post. [Report](phase4/README.md#v167-stage-completion-after-a-rejected-post) · [Updated checklist](phase4/README.md#v167-camera-checklist) · [8 simulator screenshots](phase4/replay/v167-display-observations.md) · **Camera tests remain on hold.**

## V166 File and USB event ordering

Both orders posted stage 4 exactly once. A duplicate of either bit returned 3. [Report](phase4/README.md#v166-file-and-usb-event-ordering) · [Updated checklist](phase4/README.md#v166-camera-checklist) · [8 simulator screenshots](phase4/replay/v166-display-observations.md) · **Camera tests remain on hold.**

## V165 Repeated USB startup at stage four

A repeated event cleared only the USB bit. The stage posted when that bit was the last outstanding one. [Report](phase4/README.md#v165-repeated-usb-startup-at-stage-four) · [Updated checklist](phase4/README.md#v165-camera-checklist) · [8 simulator screenshots](phase4/replay/v165-display-observations.md) · **Camera tests remain on hold.**

## V164 USB status readback and selection gate

Status 2 could return while the selector and current mode remained zero. A zero gate published the alternate selection. [Report](phase4/README.md#v164-usb-status-readback-and-selection-gate) · [Updated checklist](phase4/README.md#v164-camera-checklist) · [8 simulator screenshots](phase4/replay/v164-display-observations.md) · **Camera tests remain on hold.**

## V163 Repeated startup with a retained selector

Re-entering startup after event publication posted the event again without changing the selector or repeating callback registration. [Report](phase4/README.md#v163-repeated-startup-with-a-retained-selector) · [Updated checklist](phase4/README.md#v163-camera-checklist) · [8 simulator screenshots](phase4/replay/v163-display-observations.md) · **Camera tests remain on hold.**

## V162 Startup event after cold USB registration

The caller posted event 0x4000 with the selector still zero on both success and error paths. [Report](phase4/README.md#v162-startup-event-after-cold-usb-registration) · [Updated checklist](phase4/README.md#v162-camera-checklist) · [8 simulator screenshots](phase4/replay/v162-display-observations.md) · **Camera tests remain on hold.**

## V161 Cold USB callback order

Both initial callbacks ran with all four selector fields zero. The first ran before USB replaced its default handler. [Report](phase4/README.md#v161-cold-usb-callback-order) · [Updated checklist](phase4/README.md#v161-camera-checklist) · [8 simulator screenshots](phase4/replay/v161-display-observations.md) · **Camera tests remain on hold.**

## V160 USB client stop before setup resumes

With selector 2 supplied, the posted client requests reached stop while setup was suspended. Two wakes and four scheduler checks produced no independent continuation. [Report](phase4/README.md#v160-usb-client-stop-before-setup-resumes) · [Updated checklist](phase4/README.md#v160-camera-checklist) · [8 simulator screenshots](phase4/replay/v160-display-observations.md) · **Camera tests remain on hold.**

## V159 USB reactivation before setup resumes

Re-enabling took the pending stop signal. The next active call skipped the wait, and the suspended setup caller still required explicit resume in this replay. [Report](phase4/README.md#v159-usb-reactivation-before-setup-resumes) · [Updated checklist](phase4/README.md#v159-camera-checklist) · [8 simulator screenshots](phase4/replay/v159-display-observations.md) · **Camera tests remain on hold.**

## V158 USB stop with the setup caller suspended

Enable and stop completed with the selector still zero. Wake requests and four scheduler checks left the setup caller suspended. [Report](phase4/README.md#v158-usb-stop-with-the-setup-caller-suspended) · [Updated checklist](phase4/README.md#v158-camera-checklist) · [8 simulator screenshots](phase4/replay/v158-display-observations.md) · **Camera tests remain on hold.**

## V157 USB alternate selection after a stop report

With a returning stop diagnostic, both post outcomes allowed cleanup and alternate selection. Dispatching a delayed accepted stop preserved the new selection. [Report](phase4/README.md#v157-usb-alternate-selection-after-a-stop-report) · [Updated checklist](phase4/README.md#v157-camera-checklist) · [8 simulator screenshots](phase4/replay/v157-display-observations.md) · **Camera tests remain on hold.**

## V156 USB client state at the stop diagnostic

The stop diagnostic saw USB selected and the client still published with driver activity already clear. Both post outcomes reached the same boundary. [Report](phase4/README.md#v156-usb-client-state-at-the-stop-diagnostic) · [Updated checklist](phase4/README.md#v156-camera-checklist) · [8 simulator screenshots](phase4/replay/v156-display-observations.md) · **Camera tests remain on hold.**

## V155 USB stop rejection and repeat calls

Stop cleared activity before the send. A rejection freed the message and still reached the wait. A repeat stop skipped the post in all four comparisons. [Report](phase4/README.md#v155-usb-stop-rejection-and-repeat-calls) · [Updated checklist](phase4/README.md#v155-camera-checklist) · [8 simulator screenshots](phase4/replay/v155-display-observations.md) · **Camera tests remain on hold.**

## V154 USB stop worker before the client wait

The command 23 signal returned zero with one completion already pending. The count stayed at one. The next take emptied it. [Report](phase4/README.md#v154-usb-stop-worker-before-the-client-wait) · [Updated checklist](phase4/README.md#v154-camera-checklist) · [8 simulator screenshots](phase4/replay/v154-display-observations.md) · **Camera tests remain on hold.**

## V153 USB client stop from the posted close

The client consumed packet five and took the command 27 signal with command 23 still queued. The stop worker left a new signal. [Report](phase4/README.md#v153-usb-client-stop-from-the-posted-close) · [Updated checklist](phase4/README.md#v153-camera-checklist) · [8 simulator screenshots](phase4/replay/v153-display-observations.md) · **Camera tests remain on hold.**

## V152 USB worker completion after stop returns

Command 23 ran once, set the stop marker and signalled the same completion the caller had just taken. [Report](phase4/README.md#v152-usb-worker-completion-after-stop-returns) · [Updated checklist](phase4/README.md#v152-camera-checklist) · [8 simulator screenshots](phase4/replay/v152-display-observations.md) · **Camera tests remain on hold.**

## V151 USB stop and the pending command 27 signal

A direct stop posted command 23, cleared active state and consumed the existing command 27 signal. Repeating stop added no work. [Report](phase4/README.md#v151-usb-stop-and-the-pending-command-27-signal) · [Updated checklist](phase4/README.md#v151-camera-checklist) · [8 simulator screenshots](phase4/replay/v151-display-observations.md) · **Camera tests remain on hold.**

## V150 USB close before delayed reuse

When reuse was requested, close retained the object. Only service output 1 kept the reuse request for the next open. [Report](phase4/README.md#v150-usb-close-before-delayed-reuse) · [Updated checklist](phase4/README.md#v150-camera-checklist) · [8 simulator screenshots](phase4/replay/v150-display-observations.md) · **Camera tests remain on hold.**

## V149 USB delayed client reuse

Only client field 40 equal to 1 took the 200 ms sleep and reused the current object. Both other inputs replaced it. [Report](phase4/README.md#v149-usb-delayed-client-reuse) · [Updated checklist](phase4/README.md#v149-camera-checklist) · [8 simulator screenshots](phase4/replay/v149-display-observations.md) · **Camera tests remain on hold.**

## V148 USB registration after a completed stop

The next open used a new client, installed both rows and issued command 22 after either preceding close sequence. [Report](phase4/README.md#v148-usb-registration-after-a-completed-stop) · [Updated checklist](phase4/README.md#v148-camera-checklist) · [8 simulator screenshots](phase4/replay/v148-display-observations.md) · **Camera tests remain on hold.**

## V147 USB callback ownership across command 23

The command 23 worker completed before client cleanup. Neither registered row changed during that worker turn. [Report](phase4/README.md#v147-usb-callback-ownership-across-command-23) · [Updated checklist](phase4/README.md#v147-camera-checklist) · [8 simulator screenshots](phase4/replay/v147-display-observations.md) · **Camera tests remain on hold.**

## V146 USB callback rows during ordinary close

The ordinary close restored the completion callback and row 1. Row 2 remained unchanged at the observed return. [Report](phase4/README.md#v146-usb-callback-rows-during-ordinary-close) · [Updated checklist](phase4/README.md#v146-camera-checklist) · [8 simulator screenshots](phase4/replay/v146-display-observations.md) · **Camera tests remain on hold.**

## V145 USB callback delivery after replacement

Both installed rows sent message 5 with the supplied argument. Clearing the owner gate suppressed delivery. [Report](phase4/README.md#v145-usb-callback-delivery-after-replacement) · [Updated checklist](phase4/README.md#v145-camera-checklist) · [8 simulator screenshots](phase4/replay/v145-display-observations.md) · **Camera tests remain on hold.**

## V144 USB driver registration on duplicate open

Both callback rows were replaced on the second open. The client objects held the same driver pointer. [Report](phase4/README.md#v144-usb-driver-registration-on-duplicate-open) · [Updated checklist](phase4/README.md#v144-camera-checklist) · [8 simulator screenshots](phase4/replay/v144-display-observations.md) · **Camera tests remain on hold.**

## V143 USB close helper and published client

The close helper accepted a marked earlier object when explicitly given that pointer. It restored shared callbacks while the published client pointer stayed unchanged. [Report](phase4/README.md#v143-usb-close-helper-and-published-client) · [Updated checklist](phase4/README.md#v143-camera-checklist) · [8 simulator screenshots](phase4/replay/v143-display-observations.md) · **Camera tests remain on hold.**

## V142 Duplicate USB client close selection

The ordinary close retired the currently published object and its services. After two opens the first object retained its marker and original service fields. [Report](phase4/README.md#v142-duplicate-usb-client-close-selection) · [Updated checklist](phase4/README.md#v142-camera-checklist) · [8 simulator screenshots](phase4/replay/v142-display-observations.md) · **Camera tests remain on hold.**

## V141 Duplicate USB open service ownership

The second open published a different object and four new service handles. Both objects reported the same driver. [Report](phase4/README.md#v141-duplicate-usb-open-service-ownership) · [Updated checklist](phase4/README.md#v141-camera-checklist) · [8 simulator screenshots](phase4/replay/v141-display-observations.md) · **Camera tests remain on hold.**

## V140 Alternate USB repeated delivery

A second pending bit survived the simulated mask interval and produced another message 11 when the interrupt ran again. Withdrawing it prevented the repeat. [Report](phase4/README.md#v140-alternate-usb-repeated-delivery) · [Updated checklist](phase4/README.md#v140-camera-checklist) · [8 simulator screenshots](phase4/replay/v140-display-observations.md) · **Camera tests remain on hold.**

## V139 Alternate USB re-enable after dispatch

The worker restored eligibility for bit 28 after its callback. Bit 16 selected one of two register pairs. [Report](phase4/README.md#v139-alternate-usb-re-enable-after-dispatch) · [Updated checklist](phase4/README.md#v139-camera-checklist) · [8 simulator screenshots](phase4/replay/v139-display-observations.md) · **Camera tests remain on hold.**

## V138 Alternate USB state machine delivery

The copied dispatcher reached the alternate event handler through the fifth table. Both controls returned the body to the pool. [Report](phase4/README.md#v138-alternate-usb-state-machine-delivery) · [Updated checklist](phase4/README.md#v138-camera-checklist) · [8 simulator screenshots](phase4/replay/v138-display-observations.md) · **Camera tests remain on hold.**

## V137 Alternate USB worker delivery

The worker copied the envelope fields before freeing it. With the channel active it dispatched the body and returned it to the packet pool. [Report](phase4/README.md#v137-alternate-usb-worker-delivery) · [Updated checklist](phase4/README.md#v137-camera-checklist) · [8 simulator screenshots](phase4/replay/v137-display-observations.md) · **Camera tests remain on hold.**

## V136 Alternate USB interrupt masking

The interrupt handler acknowledged unmasked bit 28 and set its inhibit bit before posting event 2. A masked bit stayed pending in the replay. [Report](phase4/README.md#v136-alternate-usb-interrupt-masking) · [Updated checklist](phase4/README.md#v136-camera-checklist) · [8 simulator screenshots](phase4/replay/v136-display-observations.md) · **Camera tests remain on hold.**

## V135 Alternate USB interrupt event selection

The top byte of the pending word selects events 0 through 3. Bit 28 produces group 4 event 2 before the client notifications. [Report](phase4/README.md#v135-alternate-usb-interrupt-event-selection) · [Updated checklist](phase4/README.md#v135-camera-checklist) · [8 simulator screenshots](phase4/replay/v135-display-observations.md) · **Camera tests remain on hold.**

## V134 Alternate USB queue ownership

A rejected send released the 16-byte wrapper. The separate 28-byte record remained with the caller at the return boundary. [Report](phase4/README.md#v134-alternate-usb-queue-ownership) · [Updated checklist](phase4/README.md#v134-camera-checklist) · [8 simulator screenshots](phase4/replay/v134-display-observations.md) · **Camera tests remain on hold.**

## V133 Alternate USB packet routing

Group 4 used the larger channel. The worker selected the fifth handle from the record and released that record after dispatch. [Report](phase4/README.md#v133-alternate-usb-packet-routing) · [Updated checklist](phase4/README.md#v133-camera-checklist) · [8 simulator screenshots](phase4/replay/v133-display-observations.md) · **Camera tests remain on hold.**

## V132 Alternate USB table registration

The fifth table registers five events and one state. The packet pool appears only after all five tables accept their initial selection. [Report](phase4/README.md#v132-alternate-usb-table-registration) · [Updated checklist](phase4/README.md#v132-camera-checklist) · [8 simulator screenshots](phase4/replay/v132-display-observations.md) · **Camera tests remain on hold.**

## V131 Alternate USB state edges

Two entries set and clear the alternate state. Only a change invokes the registered listener. [Report](phase4/README.md#v131-alternate-usb-state-edges) · [Updated checklist](phase4/README.md#v131-camera-checklist) · [8 simulator screenshots](phase4/replay/v131-display-observations.md) · **Camera tests remain on hold.**

## V130 USB selector and independent recovery

The selected client completed enable while the original setup caller stayed suspended. Only the explicit resume control produced the additional open. [Report](phase4/README.md#v130-usb-selector-and-independent-recovery) · [Updated checklist](phase4/README.md#v130-camera-checklist) · [8 simulator screenshots](phase4/replay/v130-display-observations.md) · **Camera tests remain on hold.**

## V129 USB enable and wake while setup stays suspended

The isolated enable completed and both tasks recorded a wake. The original sender stayed suspended until the explicit resume control. [Report](phase4/README.md#v129-usb-enable-and-wake-while-setup-stays-suspended) · [Updated checklist](phase4/README.md#v129-camera-checklist) · [8 simulator screenshots](phase4/replay/v129-display-observations.md) · **Camera tests remain on hold.**

## V128 USB command 27 takes the enable signal

The duplicate open made no additional wait. Message 10 then led to a command 27 wait that consumed the pending enable signal before 27 ran. [Report](phase4/README.md#v128-usb-command-27-takes-the-enable-signal) · [Updated checklist](phase4/README.md#v128-camera-checklist) · [8 simulator screenshots](phase4/replay/v128-display-observations.md) · **Camera tests remain on hold.**

## V127 USB notice with a pending enable signal

Command 21 forwarded message 10 behind a duplicate open while the command 22 signal stayed pending. [Report](phase4/README.md#v127-usb-notice-with-a-pending-enable-signal) · [Updated checklist](phase4/README.md#v127-camera-checklist) · [8 simulator screenshots](phase4/replay/v127-display-observations.md) · **Camera tests remain on hold.**

## V126 USB command 22 completion after setup reuse

After enable took the late setup signal the worker processed 22 and left a new signal on the same semaphore. [Report](phase4/README.md#v126-usb-command-22-completion-after-setup-reuse) · [Updated checklist](phase4/README.md#v126-camera-checklist) · [8 simulator screenshots](phase4/replay/v126-display-observations.md) · **Camera tests remain on hold.**

## V125 USB selector round trip and second enable

The client reached selector 2 again through a posted close and open. It issued a new command 22 because stopping USB had cleared its active word. [Report](phase4/README.md#v125-usb-selector-round-trip-and-second-enable) · [Updated checklist](phase4/README.md#v125-camera-checklist) · [8 simulator screenshots](phase4/replay/v125-display-observations.md) · **Camera tests remain on hold.**

## V124 USB return request from command 26

Status 2 caused the alternate state callback to queue close 3. Status 1 led to command 27 and kept the alternate client. [Report](phase4/README.md#v124-usb-return-request-from-command-26) · [Updated checklist](phase4/README.md#v124-camera-checklist) · [8 simulator screenshots](phase4/replay/v124-display-observations.md) · **Camera tests remain on hold.**

## V123 USB alternate callback and message selection

The alternate open installed the type 1 callback. Invoking it with the carried count of 1 posted client message 11. [Report](phase4/README.md#v123-usb-alternate-callback-and-message-selection) · [Updated checklist](phase4/README.md#v123-camera-checklist) · [8 simulator screenshots](phase4/replay/v123-display-observations.md) · **Camera tests remain on hold.**

## V122 USB alternate driver open source

Alternate initialization set its state to 1 and invoked the registered client callback. It posted an open in both first and repeated initialization. [Report](phase4/README.md#v122-usb-alternate-driver-open-source) · [Updated checklist](phase4/README.md#v122-camera-checklist) · [8 simulator screenshots](phase4/replay/v122-display-observations.md) · **Camera tests remain on hold.**

## V121 USB stop on the switch to selector 1

An active driver posted command 23 before the client changed the selector from 2 to 1. The inactive comparison skipped that wait. [Report](phase4/README.md#v121-usb-stop-on-the-switch-to-selector-1) · [Updated checklist](phase4/README.md#v121-camera-checklist) · [8 simulator screenshots](phase4/replay/v121-display-observations.md) · **Camera tests remain on hold.**

## V120 USB scan reply through command 27

The reply that reached the enabled client led to command 27 and a new close packet with target 1 at both pin levels. [Report](phase4/README.md#v120-usb-scan-reply-through-command-27) · [Updated checklist](phase4/README.md#v120-camera-checklist) · [8 simulator screenshots](phase4/replay/v120-display-observations.md) · **Camera tests remain on hold.**

## V119 USB reply timing at the enable return

Only a reply still present after the client returned from enable reached its queue as message 10. [Report](phase4/README.md#v119-usb-reply-timing-at-the-enable-return) · [Updated checklist](phase4/README.md#v119-camera-checklist) · [8 simulator screenshots](phase4/replay/v119-display-observations.md) · **Camera tests remain on hold.**

## V118 USB notice order during command 22

The final reply bit caused a command 21 post before interrupt registration. A failed notice send still allowed the enable completion. [Report](phase4/README.md#v118-usb-notice-order-during-command-22) · [Updated checklist](phase4/README.md#v118-camera-checklist) · [8 simulator screenshots](phase4/replay/v118-display-observations.md) · **Camera tests remain on hold.**

## V117 USB command 22 worker and completion

Command 22 read register 24 twice. With the final bit clear the worker called the registration service and gave the driver signal even on a nonzero registration result. [Report](phase4/README.md#v117-usb-command-22-worker-and-completion) · [Updated checklist](phase4/README.md#v117-camera-checklist) · [8 simulator screenshots](phase4/replay/v117-display-observations.md) · **Camera tests remain on hold.**

## V116 USB enable after a failed post or wait

Enable marked the driver active before posting 22. A second call skipped the post in all four service outcomes. [Report](phase4/README.md#v116-usb-enable-after-a-failed-post-or-wait) · [Updated checklist](phase4/README.md#v116-camera-checklist) · [8 simulator screenshots](phase4/replay/v116-display-observations.md) · **Camera tests remain on hold.**

## V115 USB driver retention across client reopen

The reconstructed client skipped command 22 when the driver stayed active. Clearing the active word before the same reopen added a post and wait. [Report](phase4/README.md#v115-usb-driver-retention-across-client-reopen) · [Updated checklist](phase4/README.md#v115-camera-checklist) · [8 simulator screenshots](phase4/replay/v115-display-observations.md) · **Camera tests remain on hold.**

## V114 USB callback teardown before reopen

All three closes restored the default callbacks before releasing the object. The queued reopen reached construction after both old buffers had been overwritten. [Report](phase4/README.md#v114-usb-callback-teardown-before-reopen) · [Updated checklist](phase4/README.md#v114-camera-checklist) · [8 simulator screenshots](phase4/replay/v114-display-observations.md) · **Camera tests remain on hold.**

## V113 USB client close and direct selector update

A marked client closing with a pending switch to driver 2 wrote selector 2 and posted another open. The current mode remained zero. [Report](phase4/README.md#v113-usb-client-close-and-direct-selector-update) · [Updated checklist](phase4/README.md#v113-camera-checklist) · [8 simulator screenshots](phase4/replay/v113-display-observations.md) · **Camera tests remain on hold.**

## V112 USB selector publication and cleanup

Both setup wrappers selected 2 only after reading status 2 with the gate enabled. Manager cleanup cleared the mode and retained that selection. [Report](phase4/README.md#v112-usb-selector-publication-and-cleanup) · [Updated checklist](phase4/README.md#v112-camera-checklist) · [8 simulator screenshots](phase4/replay/v112-display-observations.md) · **Camera tests remain on hold.**

## V111 USB selector and mode releases

The release paths cleared the published mode but retained the selector. A separate setter wrote the selector alone. [Report](phase4/README.md#v111-usb-selector-and-mode-releases) · [Updated checklist](phase4/README.md#v111-camera-checklist) · [8 simulator screenshots](phase4/replay/v111-display-observations.md) · **Camera tests remain on hold.**

## V110 USB completion reuse and startup recovery

Cold startup did not reproduce signal reuse. With delayed registration, command 22 took the pending signal only after explicit resume. In separate controls, commands 26 and 27 each left another signal without waking the original caller. [Report](phase4/README.md#v110-usb-completion-reuse-and-startup-recovery) · [Updated checklist](phase4/README.md#v110-camera-checklist) · [8 simulator screenshots](phase4/replay/v110-display-observations.md) · **Camera tests remain on hold.**

## V109 USB state delivery across a suspended caller

With both callbacks installed before timeout, the two initial close packets were the only client posts until explicit resume. The late completion stayed pending. [Report](phase4/README.md#v109-usb-state-delivery-across-a-suspended-caller) · [Updated checklist](phase4/README.md#v109-camera-checklist) · [8 simulator screenshots](phase4/replay/v109-display-observations.md) · **Camera tests remain on hold.**

## V108 USB command 27 and the client close request

Command 27 signaled on either input level. A successful client wait led to message 3 even when the worker ran later. The setup status stayed at 2. [Report](phase4/README.md#v108-usb-command-27-and-the-client-close-request) · [Updated checklist](phase4/README.md#v108-camera-checklist) · [8 simulator screenshots](phase4/replay/v108-display-observations.md) · **Camera tests remain on hold.**

## V107 USB command 26 and client status timing

When command 26 ran first, the client saw status 1 and sent command 27. When the wait returned early, the client used the previous status 2 and kept that decision after the update. [Report](phase4/README.md#v107-usb-command-26-and-client-status-timing) · [Updated checklist](phase4/README.md#v107-camera-checklist) · [8 simulator screenshots](phase4/replay/v107-display-observations.md) · **Camera tests remain on hold.**

## V106 Cold USB registration from initialized data

Both driver states started at zero and remained zero through registration. The two immediate callbacks produced close packets. Neither opened the client. [Report](phase4/README.md#v106-cold-usb-registration-from-initialized-data) · [Updated checklist](phase4/README.md#v106-camera-checklist) · [8 simulator screenshots](phase4/replay/v106-display-observations.md) · **Camera tests remain on hold.**

## V105 USB setup status and the open callback

The late status write left both initial packets unchanged. Only the returning caller posted an open for status 2. Status 1 sent driver command 27 instead. [Report](phase4/README.md#v105-usb-setup-status-and-the-open-callback) · [Updated checklist](phase4/README.md#v105-camera-checklist) · [8 simulator screenshots](phase4/replay/v105-display-observations.md) · **Camera tests remain on hold.**

## V104 Initial USB client packets from both drivers

Startup registered the same callback with two drivers. Both called it immediately. Two zero states produced two close packets and no open request. [Report](phase4/README.md#v104-initial-usb-client-packets-from-both-drivers) · [Updated checklist](phase4/README.md#v104-camera-checklist) · [8 simulator screenshots](phase4/replay/v104-display-observations.md) · **Camera tests remain on hold.**

## V103 USB enable wait before commands 26 and 27

The first enable posted command 22 and waited on the setup handle. An already active driver skipped this earlier wait. [Report](phase4/README.md#v103-usb-enable-wait-before-commands-26-and-27) · [Updated checklist](phase4/README.md#v103-camera-checklist) · [8 simulator screenshots](phase4/replay/v103-display-observations.md) · **Camera tests remain on hold.**

## V102 USB client object publication

Message 2 built and published a marked client object. Both later message types reached dispatch after the enable call returned. [Report](phase4/README.md#v102-usb-client-object-publication) · [Updated checklist](phase4/README.md#v102-camera-checklist) · [8 simulator screenshots](phase4/replay/v102-display-observations.md) · **Camera tests remain on hold.**

## V101 USB client startup object check

Client messages 10 and 11 were ignored without a matching object. Message 2 reached the open sequence with no object present. [Report](phase4/README.md#v101-usb-client-startup-object-check) · [Updated checklist](phase4/README.md#v101-camera-checklist) · [8 simulator screenshots](phase4/replay/v101-display-observations.md) · **Camera tests remain on hold.**

## V100 Late USB completion and client waits

Two client waits took the late setup signal with their own commands still queued. The original setup caller stayed suspended until explicit resume. [Report](phase4/README.md#v100-late-usb-completion-and-client-waits) · [Updated checklist](phase4/README.md#v100-camera-checklist) · [8 simulator screenshots](phase4/replay/v100-display-observations.md) · **Camera tests remain on hold.**

## V99 USB client messages after a reply

With selector 2, reply 1 incremented a counter and sent client message 10. A failed post used a second service with the same buffer. Reply 13 reset the counter. [Report](phase4/README.md#v99-usb-client-messages-after-a-reply) · [Updated checklist](phase4/README.md#v99-camera-checklist) · [8 simulator screenshots](phase4/replay/v99-display-observations.md) · **Camera tests remain on hold.**

## V98 USB callback registration and cleanup

Registration installed two reply handlers. Reply 13 cleared two client words even with an inactive owner. Cleanup restored both default handlers. [Report](phase4/README.md#v98-usb-callback-registration-and-cleanup) · [Updated checklist](phase4/README.md#v98-camera-checklist) · [8 simulator screenshots](phase4/replay/v98-display-observations.md) · **Camera tests remain on hold.**

## V97 USB reply routing and local updates

Two reply types selected callbacks, one stored a combined word and two sent driver messages. No direct route in the tested table sent driver command 2. [Report](phase4/README.md#v97-usb-reply-routing-and-local-updates) · [Updated checklist](phase4/README.md#v97-camera-checklist) · [8 simulator screenshots](phase4/replay/v97-display-observations.md) · **Camera tests remain on hold.**

## V96 notification reply timing after a missed flag

After 10,001 misses the notification handler read the reply words if the registered input stayed high. A low input at the recheck stopped that read. [Report](phase4/README.md#v96-notification-reply-timing-after-a-missed-flag) · [Updated checklist](phase4/README.md#v96-camera-checklist) · [8 simulator screenshots](phase4/replay/v96-display-observations.md) · **Camera tests remain on hold.**

## V95 late controller interrupts and flag delivery

An interrupt before the return-port load could still change the reported flag after the wait failed. A later error could leave the controller error word set. [Report](phase4/README.md#v95-late-controller-interrupts-and-flag-delivery) · [Updated checklist](phase4/README.md#v95-camera-checklist) · [8 simulator screenshots](phase4/replay/v95-display-observations.md) · **Camera tests remain on hold.**

## V94 USB return port sample timing

The flag poll saw the value present at the controller load. A change before the callback but after that load did not change the result. [Report](phase4/README.md#v94-usb-return-port-sample-timing) · [Updated checklist](phase4/README.md#v94-camera-checklist) · [8 simulator screenshots](phase4/replay/v94-display-observations.md) · **Camera tests remain on hold.**

## V93 USB status samples at the retry limits

Dropping both inputs after the ready read did not cancel a valid reply. A retried reply had ten times the initial poll limit and no final diagnostic sample. [Report](phase4/README.md#v93-usb-status-samples-at-the-retry-limits) · [Updated checklist](phase4/README.md#v93-camera-checklist) · [8 simulator screenshots](phase4/replay/v93-display-observations.md) · **Camera tests remain on hold.**

## V92 USB input registration and startup event

Startup signaled mask 0x4000 on first and repeat calls. The USB ready and reply checks still depended on separate register reads. [Report](phase4/README.md#v92-usb-input-registration-and-startup-event) · [Updated checklist](phase4/README.md#v92-camera-checklist) · [8 simulator screenshots](phase4/replay/v92-display-observations.md) · **Camera tests remain on hold.**

## V91 immediate USB caller dispatch

Dispatching the caller at 15 seconds produced the timeout report before the driver signaled. Completion at 20,040 ms left an unused token and the caller stayed suspended. [Report](phase4/README.md#v91-immediate-usb-caller-dispatch) · [Updated checklist](phase4/README.md#v91-camera-checklist) · [8 simulator screenshots](phase4/replay/v91-display-observations.md) · **Camera tests remain on hold.**

## V90 USB setup deadlines and independent wake checks

The setup timer expired during the second channel wait in replay. A late completion and separate task wakes left the caller suspended. Startup also selected different inputs for channel readiness and final status. [Report](phase4/README.md#v90-usb-setup-deadlines-and-independent-wake-checks) · [Updated checklist](phase4/README.md#v90-camera-checklist) · [8 simulator screenshots](phase4/replay/v90-display-observations.md) · **Camera tests remain on hold.**

## V89 USB setup sleep totals across two channel waits

Two exhausted channel waits requested 20,040 ms of sleep in one setup. This exceeds the outer 15-second wait even with no assigned cost for the ten million register reads. [Report](phase4/README.md#v89-usb-setup-sleep-totals-across-two-channel-waits) · [Updated checklist](phase4/README.md#v89-camera-checklist) · [8 simulator screenshots](phase4/replay/v89-display-observations.md) · **Camera tests remain on hold.**

## V88 USB flag samples and controller history

With the simulated return port held unchanged across missed interrupts, both USB flag checks could pass on an earlier register 13 value. The hardware source of either flag remains open. [Report](phase4/README.md#v88-usb-flag-samples-and-controller-history) · [Updated checklist](phase4/README.md#v88-camera-checklist) · [8 simulator screenshots](phase4/replay/v88-display-observations.md) · **Camera tests remain on hold.**

## V87 USB block queues and callback waits

Both setup block wrappers used the same queue and event bit. The receive wait requested 60,000 ms and the transmit wait passed zero. Neither callback signaled the manager directly. [Report](phase4/README.md#v87-usb-block-queues-and-callback-waits) · [Updated checklist](phase4/README.md#v87-camera-checklist) · [8 simulator screenshots](phase4/replay/v87-display-observations.md) · **Camera tests remain on hold.**

## V86 USB setup transfer results and final status

The full setup replay requested 295 block services and 335 register accesses. A valid final status still signaled completion after any one of three controlled transfer stops. [Report](phase4/README.md#v86-usb-setup-transfer-results-and-final-status) · [Updated checklist](phase4/README.md#v86-camera-checklist) · [8 simulator screenshots](phase4/replay/v86-display-observations.md) · **Camera tests remain on hold.**

## V85 USB receive limits and reply stride

Both receive checks accepted a match on read 9,999 and returned failure on read 10,000. Register 14 supplied the receive stride. [Report](phase4/README.md#v85-usb-receive-limits-and-reply-stride) · [Updated checklist](phase4/README.md#v85-camera-checklist) · [8 simulator screenshots](phase4/replay/v85-display-observations.md) · **Camera tests remain on hold.**

## V84 USB transmit readiness and block waits

Transmit uses two different polling rules. The first rejected a match on read 10,000. The next still accepted a match on read 10,006. [Report](phase4/README.md#v84-usb-transmit-readiness-and-block-waits) · [Updated checklist](phase4/README.md#v84-camera-checklist) · [8 simulator screenshots](phase4/replay/v84-display-observations.md) · **Camera tests remain on hold.**

## V83 USB setup wait batches

One setup wait can request 500 sleeps of 20 ms before returning failure. The full replay counted five million register reads and 10 seconds of requested sleep. [Report](phase4/README.md#v83-usb-setup-wait-batches) · [Updated checklist](phase4/README.md#v83-camera-checklist) · [8 simulator screenshots](phase4/replay/v83-display-observations.md) · **Camera tests remain on hold.**

## V82 diagnostic wake and USB recovery

The diagnostic worker processed four records and returned to its queue after both normal and early wakes. The USB setup caller stayed suspended in all 12 worker runs. [Report](phase4/README.md#v82-diagnostic-wake-and-usb-recovery) · [Updated checklist](phase4/README.md#v82-camera-checklist) · [8 simulator screenshots](phase4/replay/v82-display-observations.md) · **Camera tests remain on hold.**

## V81 diagnostic processing after the sleep request

After the sleep service returned, the diagnostic worker merged records from two buffers and went back to receive another message. The tested path issued no USB resume. [Report](phase4/README.md#v81-diagnostic-processing-after-the-sleep-request) · [Updated checklist](phase4/README.md#v81-camera-checklist) · [8 simulator screenshots](phase4/replay/v81-display-observations.md) · **Camera tests remain on hold.**

## V80 USB scan and interrupt timing

The startup scan rereads the reply flag before posting message 21. An interrupt can post the same message during a status request. The worker checks the flag again when it handles the message. [Report](phase4/README.md#v80-usb-scan-and-interrupt-timing) · [Updated checklist](phase4/README.md#v80-camera-checklist) · [8 simulator screenshots](phase4/replay/v80-display-observations.md) · **Camera tests remain on hold.**

## V79 USB flag readers and writebacks

Eight command paths read bit 0x4000 before writing it back. The reply paths read 0x2000 separately. None of the tested writes established what first raised either flag. [Report](phase4/README.md#v79-usb-flag-readers-and-writebacks) · [Updated checklist](phase4/README.md#v79-camera-checklist) · [8 simulator screenshots](phase4/replay/v79-display-observations.md) · **Camera tests remain on hold.**

## V78 diagnostic queue progress and camera readiness

Freeing a diagnostic queue slot let the report finish. The USB caller then suspended. Draining the report and advancing the scheduler did not release setup. [Report](phase4/README.md#v78-diagnostic-queue-progress-and-camera-readiness) · [Updated checklist](phase4/README.md#v78-camera-checklist) · [8 simulator screenshots](phase4/replay/v78-display-observations.md) · **Camera tests remain on hold.**

## V77 USB deadlines during successful transfers

A pending USB setup timed out in replay while every controller transfer succeeded. At exactly 15 seconds, the order of completion and timer service determined the outcome. [Report](phase4/README.md#v77-usb-deadlines-during-successful-transfers) · [Updated checklist](phase4/README.md#v77-camera-checklist) · [8 simulator screenshots](phase4/replay/v77-display-observations.md) · **Camera tests remain on hold.**

## V76 USB transfers through the controller worker

The controller waits one second per transfer. A missing interrupt still led to a callback in replay. Retaining the previous halfword forced a second status attempt. [Report](phase4/README.md#v76-usb-transfers-through-the-controller-worker) · [Updated checklist](phase4/README.md#v76-camera-checklist) · [8 simulator screenshots](phase4/replay/v76-display-observations.md) · **Camera tests remain on hold.**

## V75 nested USB register waits

A successful USB sample needs at least 12 separate register waits. One rejected status followed by a valid reply needs 24. Each wait has its own five-second limit. [Report](phase4/README.md#v75-nested-usb-register-waits) · [Updated checklist](phase4/README.md#v75-camera-checklist) · [8 simulator screenshots](phase4/replay/v75-display-observations.md) · **Camera tests remain on hold.**

## V74 channel delivery during a USB wait

Four channel messages could queue while the USB sender held the manager lock. A timely USB completion let the manager drain them. After suspension, the same messages and a late completion left the sender stopped until explicit resume. [Report](phase4/README.md#v74-channel-delivery-during-a-usb-wait) · [Updated checklist](phase4/README.md#v74-camera-checklist) · [8 simulator screenshots](phase4/replay/v74-display-observations.md) · **Camera tests remain on hold.**

## V73 Ceres request and completion timing

The direct channel change belongs to a Ceres job completion. Submitting the job leaves it pending. With a matching record, explicit completion sends two pairs of manager messages around a sleep request. [Report](phase4/README.md#v73-ceres-request-and-completion-timing) · [Updated checklist](phase4/README.md#v73-camera-checklist) · [8 simulator screenshots](phase4/replay/v73-display-observations.md) · **Camera tests remain on hold.**

## V72 queued property delivery and acknowledgment

The active property key gates acknowledgment. Both paths pass the last stored handle when the key matches. Path 5 updates channel state and path 6 calls the first registered owner. [Report](phase4/README.md#v72-queued-property-delivery-and-acknowledgment) · [Updated checklist](phase4/README.md#v72-camera-checklist) · [8 simulator screenshots](phase4/replay/v72-display-observations.md) · **Camera tests remain on hold.**

## V71 channel record ownership and initial delivery

Registration immediately delivers current values to the first matching slot. Repeating the same mask leaves the old callback and context in place. Removing the first match transfers the next notification to the next matching slot. [Report](phase4/README.md#v71-channel-record-ownership-and-initial-delivery) · [Updated checklist](phase4/README.md#v71-camera-checklist) · [8 simulator screenshots](phase4/replay/v71-display-observations.md) · **Camera tests remain on hold.**

## V70 property producers and independent resumption

Two property lists overlap. A separate helper requests a one-second pause between channel changes. In the replay, timer checks and a DMA wake left the USB sender suspended. [Report](phase4/README.md#v70-property-producers-and-independent-resumption) · [Updated checklist](phase4/README.md#v70-camera-checklist) · [8 simulator screenshots](phase4/replay/v70-display-observations.md) · **Camera tests remain on hold.**

## V69 USB completion reuse and mode selection

The next USB selection could use a completion left by cleanup. With the same new reply of 1, the sender selected mode 2 when it ran first and mode 1 when the worker ran first. [Report](phase4/README.md#v69-usb-completion-reuse-and-mode-selection) · [Updated checklist](phase4/README.md#v69-camera-checklist) · [8 simulator screenshots](phase4/replay/v69-display-observations.md) · **Camera tests remain on hold.**

## V68 callback gates and output state

A callback saved zero while its output stayed at one. Clearing the first gate left the next identical delivery silent. A fresh saved value allowed the change through. [Report](phase4/README.md#v68-callback-gates-and-output-state) · [Updated checklist](phase4/README.md#v68-camera-checklist) · [8 simulator screenshots](phase4/replay/v68-display-observations.md) · **Camera tests remain on hold.**

## V67 selector registration and reply matching

All three group lists include the selector reply. In the replay a status-zero reply completed the wait even when its low word described the opposite operation. [Report](phase4/README.md#v67-selector-registration-and-reply-matching) · [Updated checklist](phase4/README.md#v67-camera-checklist) · [8 simulator screenshots](phase4/replay/v67-display-observations.md) · **Camera tests remain on hold.**

## V66 callback decisions and late completions

The [V66 replay](phase4/README.md#v66-callback-decisions-and-late-completions) followed manager properties through the USB worker and the registered timer callback. A retry released the selector count. The combined sampling case kept one DMA activity outstanding. The timeout diagnostic suspended the sender. A late completion did not wake it.

[Updated checklist](phase4/README.md#v66-camera-checklist) · [8 simulator screenshots](phase4/replay/v66-display-observations.md) · **Camera tests remain on hold.**

## V65 USB completion and recovery

The [V65 replay](phase4/README.md#v65-usb-completion-and-recovery) connected the USB sender and worker. Running the timer first at the same deadline left one completion pending at a diagnostic. A separate timer registered after mode selection can cause a message to repeat. Independent recovery remains open.

[Updated checklist](phase4/README.md#v65-camera-checklist) · [8 simulator screenshots](phase4/replay/v65-display-observations.md) · **Camera tests remain on hold.**

## V64 grouped reports and USB driver signals

The [V64 replay](phase4/README.md#v64-grouped-reports-and-usb-driver-signals) followed all 26 fields of the grouped report. The receiver accepted group 4 input before any power request. With supplied completions, the comparator accepted unchanged matching bytes. USB mode selection can suppress a new idle timer when activity reaches zero. Clearing the flag alone left the timer unarmed.

[Updated checklist](phase4/README.md#v64-camera-checklist) · [8 simulator screenshots](phase4/replay/v64-display-observations.md) · **Camera tests remain on hold.**

## V63 drive reports and resumed sampling

The [V63 replay](phase4/README.md#v63-drive-reports-and-resumed-sampling) followed grouped and direct drive reports through the stock queues. Both could trigger a power request. Only the flagged direct drive update opened an acknowledgment count. After an explicit resume, FileMgr completed 17 remaining requests and the worker finished a second sweep. Automatic recovery remains unverified.

[Updated checklist](phase4/README.md#v63-camera-checklist) · [8 simulator screenshots](phase4/replay/v63-display-observations.md) · **Camera tests remain on hold.**

## V62 property queues and FileMgr resumption

The [V62 replay](phase4/README.md#v62-property-queues-and-filemgr-resumption) followed a shared drive property through the DryOS queues and into a serial transmit slot. The final acknowledgment ran before FileMgr unlocked. After a separate request timeout, an idle callback left FileMgr suspended. Supplying a resume explicitly let it post the next request. No automatic resume was observed.

[Updated checklist](phase4/README.md#v62-camera-checklist) · [8 simulator screenshots](phase4/replay/v62-display-observations.md) · **Camera tests remain on hold.**

## V61 property delivery and DMA worker waits

[V61](phase4/README.md#v61-property-delivery-and-dma-worker-waits) followed matching registrations through property delivery. Both drive callbacks acknowledged with the latest token. After a queued request timed out, its eventual completion left FileMgr suspended. The newer DMA worker continued after either a controller reply or timeout. The original worker stayed on its first event through ordinary FileMgr progress in the replay.

[Updated checklist](phase4/README.md#v61-camera-checklist) · [8 simulator screenshots](phase4/replay/v61-display-observations.md) · **Camera tests remain on hold.**

## V60 duplicate workers and controller timing

[V60](phase4/README.md#v60-duplicate-workers-and-controller-timing) executed two DMA task creations, interrupt installation and callback registration in the same replay. The firmware's readiness sleep changed whether FileMgr repeated setup. Direct callers could wait together, while a queued request waited behind sampling. A later drive callback left the existing activity count unchanged.

[Updated checklist](phase4/README.md#v60-camera-checklist) · [8 simulator screenshots](phase4/replay/v60-display-observations.md) · **Camera tests remain on hold.**

## V59 concurrent sampling and sector consumers

[V59](phase4/README.md#v59-concurrent-sampling-and-sector-consumers) reproduced two startup posts to the same sampling event in a timed replay. One sweep finished with one activity count outstanding. The result depended on the supplied controller timing. Separate checks followed the drive enable word, DMA cache operations and the bytes used by two sector consumers.

[Updated checklist](phase4/README.md#v59-camera-checklist) · [8 simulator screenshots](phase4/replay/v59-display-observations.md) · **Camera tests remain on hold.**

## V58 sampling, drive reuse and idle recovery

[V58](phase4/README.md#v58-sampling-drive-reuse-and-idle-recovery) found two initializer calls and one sampling request per ordered start. After a startup timeout the second call could enter setup while the first worker was paused. Releasing a slot preserved the drive object. A later setup cleared its read failure. After idle, work continued through five readiness misses. A successful sector count alone could not establish which bytes changed.

[Updated checklist](phase4/README.md#v58-camera-checklist) · [8 simulator screenshots](phase4/replay/v58-display-observations.md) · **Camera tests remain on hold.**

## V57 sector recovery and read completion

[V57](phase4/README.md#v57-sector-recovery-and-read-completion) followed drive recovery through reset and identification. Setup cleared the failure word even on a later error. The first drive’s one- and two-sector checks could complete the FileMgr wait with an error. An outstanding activity count survived an additional short request. Hardware timing and independent recovery remain open.

[Updated checklist](phase4/README.md#v57-camera-checklist) · [8 simulator screenshots](phase4/replay/v57-display-observations.md) · **Camera tests remain on hold.**

## V56 sector retries and repeated sampling

[V56](phase4/README.md#v56-sector-retries-and-repeated-sampling) followed a final sample error into the mode 4 caller and its retry. The caller preserved partial counts when retries ran out. A repeat callback during sampling left one activity count outstanding. The startup data copy cleared the alignment marker, while local device reinitialization retained it. Real arrival times and hardware recovery remain open.

[Updated checklist](phase4/README.md#v56-camera-checklist) · [8 simulator screenshots](phase4/replay/v56-display-observations.md) · **Camera tests remain on hold.**

## V55 error clearing and request scheduling

[V55](phase4/README.md#v55-error-clearing-and-request-scheduling) followed a simulated sample error through a short request into a row transfer. The row transfer cleared the flag and returned 1. A separate test showed that an earlier alignment success enables diagnostics on a later sweep, even when that sweep fails. The arrival times of real requests remain open.

[Updated checklist](phase4/README.md#v55-camera-checklist) · [8 simulator screenshots](phase4/replay/v55-display-observations.md) · **Camera tests remain on hold.**

## V54 sample selection and queued work

[V54](phase4/README.md#v54-sample-selection-and-queued-work) traced 512 samples and the alignment checks. In the scheduler replay, short requests waited for bit 32 to clear. An error flag persisted through the next sample even when its interrupt reported a normal status. Real device timing and the eventual flag clear remain open.

[Updated checklist](phase4/README.md#v54-camera-checklist) · [8 simulator screenshots](phase4/replay/v54-display-observations.md) · **Camera tests remain on hold.**

## V53 startup timing and drive replies

[V53](phase4/README.md#v53-startup-timing-and-drive-replies) followed the device and transfer tasks on the startup clock. In 48 of 128 timing cases, startup reached cleanup with device work pending. A separate replay showed the same menu after successful and error replies from drive 2. The simulated delays and replies leave physical timing and media health open.

[Updated checklist](phase4/README.md#v53-camera-checklist) · [8 simulator screenshots](phase4/replay/v53-display-observations.md) · **Camera tests remain on hold.**

## V52 transfer timing and drive readiness

[V52](phase4/README.md#v52-transfer-timing-and-drive-readiness) followed all 19 queued device requests. A simulated 100 ms poll delay let startup finish while the transfer task and the device worker were both still waiting. Local serial transmission finished in one diagnostic replay. Peer receipt and actual device timing remain unknown.

[Updated checklist](phase4/README.md#v52-camera-checklist) · [8 simulator screenshots](phase4/replay/v52-display-observations.md) · **Camera tests remain on hold.**

## V51 device waits and diagnostic delivery

[V51](phase4/README.md#v51-device-waits-and-diagnostic-delivery) followed a five-second device wait alongside the one-second startup deadline. Startup reached cleanup while the worker was waiting. In a separate late-return test the worker suspended and the simulated menu appeared even with an abort request queued. Device timing and peer behavior remain open.

[Updated checklist](phase4/README.md#v51-camera-checklist) · [8 simulator screenshots](phase4/replay/v51-display-observations.md) · **Camera tests remain on hold.**

## V50 worker deadline and FileMgr delivery

[V50](phase4/README.md#v50-worker-deadline-and-filemgr-delivery) reached a diagnostic when the device worker returned after semaphore deletion. Repeated kind-13 messages brought the measured peak to 59 of 2,000 slots. The last property owner registered in stage three and left the completion mask unchanged.

[Updated checklist](phase4/README.md#v50-camera-checklist) · [8 simulator screenshots](phase4/replay/v50-display-observations.md) · **Camera tests remain on hold.**

## V49 startup requests and completion

[V49](phase4/README.md#v49-startup-requests-and-completion) traced the serial request and the `0x4807` listener. The device task woke startup even when its initialization flag stayed clear. The expanded burst peaked at 32 of 2,000 slots. The later FileMgr completion and shutdown callbacks did not release the earlier `0x80` wait.

[Updated checklist](phase4/README.md#v49-camera-checklist) · [8 simulator screenshots](phase4/replay/v49-display-observations.md) · **Camera tests remain on hold.**

## V48 incoming properties and dual drives

[V48](phase4/README.md#v48-incoming-properties-and-dual-drives) traced synthetic IPC and serial inputs into FileMgr. Both enabled, present drives had to reply. The second drive could release the startup wait with an error. A full queue blocked the count retry until one dequeue. The ordinary replay had 17 of 2,000 slots occupied.

[Updated checklist](phase4/README.md#v48-camera-checklist) · [8 simulator screenshots](phase4/replay/v48-display-observations.md) · **Camera tests remain on hold.**

## V47 property selection and drive startup

[V47](phase4/README.md#v47-property-selection-and-drive-startup) followed the selector to one record in the captured image, traced the two key 2 callbacks and replayed drive presence before FileMgr registration. The device table selects types 3 and 1 in that order. Only a supplied dispatch hold across both sends left the count pending in the scheduling comparison.

[Updated checklist](phase4/README.md#v47-camera-checklist) · [8 simulator screenshots](phase4/replay/v47-display-observations.md) · **Camera tests remain on hold.**

## V46 worker startup and property delivery

[V46](phase4/README.md#v46-worker-startup-and-property-delivery) followed both task launches, earlier traffic, stored defaults and corrected delivery. The ordinary replay drained its earlier traffic before registration. Preparation could still overtake a requeued count in the controlled schedules. Both drive success and error released `0x2000` with different status values.

[Updated checklist](phase4/README.md#v46-camera-checklist) · [6 simulator screenshots](phase4/replay/v46-display-observations.md) · **Camera tests remain on hold.**

## V45 task queues and FileMgr readiness

[V45](phase4/README.md#v45-task-queues-and-filemgr-readiness) replayed four registrations and 24 file messages. The waiting property worker ran before preparation in all 32 priority tests. Only a valid count with the original callback still installed in state zero cleared `0x80`. A drive event released `0x2000`. Natural late delivery remains unconfirmed.

[Updated checklist](phase4/README.md#v45-camera-checklist) · [12 simulator screenshots](phase4/replay/v45-display-observations.md) · **Camera tests remain on hold.**

## V44 file and property workers

[V44](phase4/README.md#v44-file-and-property-workers) followed the FileMgr property callback and repeated subscriptions. In replay, the order of the property and prepare messages determined whether bit `0x80` cleared. ShootCapture and ShootBlack supplied separate parts of `0xc00` once stage two ran. A forced duplicate selected stage one again and left both bits pending.

[Updated checklist](phase4/README.md#v44-camera-checklist) · [8 simulator screenshots](phase4/replay/v44-display-observations.md) · **Camera tests remain on hold.**

## V43 resource calculation and callback ownership

[V43](phase4/README.md#v43-resource-calculation-and-callback-ownership) traced the burst and available-shot counts through property submission. A deferred resource callback ran once after storage became ready. A forced second stage-one dispatch kept the file callbacks but changed the pending mask. The original completion arguments could no longer advance startup.

[Updated checklist](phase4/README.md#v43-camera-checklist) · [20 simulator screenshots](phase4/replay/v43-display-observations.md) · **Camera tests remain on hold.**

## V42 notification triggers and timing

[V42](phase4/README.md#v42-notification-triggers-and-timing) compared ring completion and queued free-slot changes. Neither generated `0x201c` on the tested primary path. A separately invoked routine reported differences between observed counts. The primary could accept an early message even after the full simulated transfer. Natural peer timing and retries remain unknown.

[Updated checklist](phase4/README.md#v42-camera-checklist) · [24 simulator screenshots](phase4/replay/v42-display-observations.md) · **Camera tests remain on hold.**

## V41 resource notifications

[V41](phase4/README.md#v41-resource-notifications) checked two possible sources of `0x201c`. Primary startup skips both. One sent on a change in free slots when called separately. The receiver could route a message before the ring request if its last word arrived after registration. The real peer trigger, timing and retry policy remain unknown.

[Updated checklist](phase4/README.md#v41-camera-checklist) · [16 simulator screenshots](phase4/replay/v41-display-observations.md) · **Camera tests remain on hold.**

## V40 startup request and peer timing

[V40](phase4/README.md#v40-startup-request-and-peer-timing) followed the outgoing ring request through the IPC task. The receive interrupt could queue event 29 before local event 28 when supplied a complete message. Transfer completion alone left the resource callback waiting. Natural peer timing and retries remain unknown.

[Updated checklist](phase4/README.md#v40-camera-checklist) · [16 simulator screenshots](phase4/replay/v40-display-observations.md) · **Camera tests remain on hold.**

## V39 resource events and worker wake-up

[V39](phase4/README.md#v39-resource-events-and-worker-wake-up) traced the first local event, a registered peer response, both side queues and the worker’s blocked receive. A peer message that arrived before readiness needed another input. The file service installed the tested second-side sender only after stage one. Automatic recovery remains unverified.

Run `make prism-v39-test ROM="$ROM"` with the existing V33 package. [Updated checklist](phase4/README.md#v39-camera-checklist) · [16 screenshots](phase4/replay/v39-display-observations.md). **Camera tests remain on hold.** [V8b](#v8b-delayed-worker) remains the latest hardware milestone.

## V38 resource worker and timer scheduling

[V38](phase4/README.md#v38-resource-worker-and-timer-scheduling) traced 160 starts through the resource worker and its 110 ms timer. Repeats could queue more work. Each start delivered stage one once. In 20 suspended starts, ordinary timer interrupts left startup suspended. Independent hardware reset remains unverified.

Run `make prism-v38-test ROM="$ROM"` with the existing V33 package. [Updated checklist](phase4/README.md#v38-camera-checklist) · [10 screenshots](phase4/replay/v38-display-observations.md). **Camera tests remain on hold.** [V8b](#v8b-delayed-worker) remains the latest hardware milestone.

## V37 offline notification and recovery tests

[V37](phase4/README.md#v37-alternate-notifications-and-recovery) interrupted the second startup client with a serial completion. All 160 schedules delivered stage one once. Independent reboot and exception controls did not restore the suspended sequencer. The hardware watchdog remains unverified.

Run `make prism-v37-test ROM="$ROM"` with the existing V33 package. [Updated checklist](phase4/README.md#v37-camera-checklist) · [10 screenshots](phase4/replay/v37-display-observations.md). **Camera tests remain on hold.** [V8b](#v8b-delayed-worker) remains the latest hardware milestone.

## V36 offline serial and recovery tests

[V36](phase4/README.md#v36-serial-notifications-and-recovery) followed 144 notification pairs through the registered serial interrupts. Every start delivered stage one once. Explicit activation failed to restore startup in 20 failure cases.

Run `make prism-v36-test ROM="$ROM"` against the existing V33 package. [Updated checklist](phase4/README.md#v36-camera-checklist) · [12 screenshots](phase4/replay/v36-display-observations.md). **Camera tests remain on hold.** [V8b](#v8b-delayed-worker) remains the latest hardware milestone.

## V35 offline queue and task tests

[V35](phase4/README.md#v35-startup-queue-and-task-suspension) traced the ten-word startup queue. Buffered starts used at most one slot. Two overlapping notices produced a duplicate stage in 16 forced schedules. The real notification order remains unknown. All 20 nested assertions suspended the sequencer in replay.

Run `make prism-v35-test ROM="$ROM"` against the preserved V33 package. [Camera checklist](phase4/README.md#v35-camera-checklist) · [14 screenshots](phase4/replay/v35-display-observations.md). **Camera testing remains on hold.** [V8b](#v8b-delayed-worker) remains the latest hardware milestone.

## V34 offline startup tests

[Startup ownership and recovery](phase4/README.md#v34-startup-ownership-and-recovery) uses the pinned V33 application. All 40 nested-pool starts and 40 default-only controls tracked the six-key subscriber. A rejected stage post did not retry in the tested sequence. Earlier failures entered a second assertion. The [ten simulator captures](phase4/replay/v34-display-observations.md) cover successful starts only.

Run `make prism-v34-test ROM="$ROM"` with the existing V33 package. This host-only target does not build a new image. **Camera tests remain on hold.** [V8b](#v8b-delayed-worker) is the last hardware milestone.

## V9 staged application

[Offline LCD packet replay](phase4/README.md#offline-lcd-packet-replay) checks six menu screens and close through the stock sender. The fixture is separate from V9.

**December 22, 2026 · Offline only.** V9 links the ordinary application. Its [staged entry](phase4/v9.c) checks the actual registry, current task, stack, available slots and heap. It leaves the Canon dispatch hook, controls, files and display alone. Full application startup and menu navigation run only in a separate emulator rehearsal. There is no runtime switch to enable them.

[Build, verification and evidence limits](phase4/README.md#v9-staged-application) · Complete package `build/prism-v9/5DS-114-v9-application.bin` · 225,120 bytes. Keep this build off cards pending separate hardware review. The peer wait and earlier V7b incident remain unresolved.

## V8b delayed worker

**December 22, 2026 · Power-on marker passed.** Both readbacks matched, including the final name after remount. The recorded power-on marker comprised 10, 10, 28, 28 and 10 lit frames separated by four eight-frame gaps. The initial insertion window showed no marker. Worker return remains unverified. The two V8a recordings left gaps unresolved on the shared lamp. V8b moves the same five pulses later. The [worker](phase4/v8a.c) still sleeps 500 ms before checking that the creator published a valid result. Only after claiming the signal does it yield for another 4,500 ms. No polling or extra delay in Canon init. No lamp writes by the worker during the wait.

The first pulse is requested five seconds after worker entry. The requested on-times are 150, 150, 450, 450 and 150 ms with four 150 ms gaps. The last pulse ends at about 6.95 s from worker entry. Canon can still interfere with the lamp and an insertion wake may end earlier. Treat a partial or absent marker as inconclusive. No repeat or automatic power-on test.

Use the [offline prerequisites](phase4/README.md#reproduce) from the platform directory. The V8b target uses the same [worker rules](phase4/v8a.mk), [validator](phase4/verify_v8a.py) and [replay](phase4/test_v8a.py) as V8a. Only the V8b worker object receives `PRISM_V8B`.

```sh
export PRISM_V8B_OUT="$PWD/build/prism-v8b"
make prism-v8b
make prism-v8b-validate
make prism-v8b-test
```

On a separate Unicorn host run `python3 -B phase4/test_v8a.py "$PRISM_V8B_OUT" "$ROM" --v8b`. The complete file is `build/prism-v8b/5DS-114-v8b-task.bin`, 5,472 bytes, SHA-256 `d04dd16cc3051d3cb4d40fb0e914ef899b3bee60c38750c55d5a5ee3a8e57632`. The smaller `v8b.bin` is the internal core. V8a and V8b packages have equal lengths. Check the file on the SD under its final name after remounting in the reader. Keep the V7b incident, unbounded peer wait and recovery limits under review.

## V8a single-worker candidate

**Inconclusive on camera, December 22, 2026.** Neither recording shows all five separate pulses. Do not repeat V8a. V8a asks whether a separate Magic Lantern task can run after Canon initialization. The [worker](phase4/v8a.c) controls only the shared lamp. The standard loader still performs its own startup, peer signaling and error handling. This experiment excludes display submission, GUI interception, file operations, modules, property changes and the ordinary ML task batch.

| Pulse | 1 | 2 | 3 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pattern | short | short | **LONG** | **LONG** | short |
| Requested time on | 150 ms | 150 ms | 450 ms | 450 ms | 150 ms |
| Approximate frames at 60 fps | 9 | 9 | 27 | 27 | 9 |

The worker requests a 500 ms sleep on entry and 150 ms of darkness between pulses. The group spans about 1.95 seconds from first light to final clearance if scheduling matches the requests. The opening loader light is separate. There is no V7k marker or three-flash tail. Canon shares the lamp, so actual timing and visibility can vary.

The post-init hook makes at most one request. It checks task capacity and requires an even, nonzero task ID before arming the marker. The worker checks its argument, yields and claims the marker once. If task creation is still outstanding when the worker wakes, the marker is suppressed. Silence cannot identify a unique failure. A complete pattern supports worker execution through its final pulse. It cannot prove that DryOS reclaimed its stack.

### Reproduce V8a offline

Use the [Phase 4 toolchain](phase4/README.md#reproduce) and the local ROM1. From this platform directory choose a fresh output path for each build.

```sh
export PRISM_V8A_OUT="$PWD/build/prism-v8a"
make prism-v8a
make prism-v8a-validate
make prism-v8a-test
```

For a split host run `python3 -B phase4/test_v8a.py "$PRISM_V8A_OUT" "$ROM"` on the Unicorn host. The [validator](phase4/verify_v8a.py) checks both linked images, eight firmware imports and the only task record. The [replay](phase4/test_v8a.py) checks the loader, constructor, worker writes, returns and negative controls. Service results, task scheduling, cache synchronization and the lamp are simulated. Review the actual device and recovery limits separately.

The complete `5DS-114-v8a-task.bin` is 5,472 bytes, SHA-256 `7a8686fda9b3057f5bfed26decb09dc147a14a1741b65f6d5b9a58c5cdcbe143`. The internal `v8a.bin` is a 1,664-byte component. Rebuilding or verifying a file does not establish camera safety. The V7b incident, real peer readiness, shared lamp behavior and live stack availability remain unresolved. There is no general installation or release approval.

## Phase 4 offline builds

**December 20, 2026.** The [cold-start replay](phase4/README.md#cold-starts-and-remaining-checks) completed six independent runs, five rejected starts and 90 balanced task exits. [Display handoff](phase4/README.md#display-ownership) still lacks a verified layer release. [Dual DIGIC replay](phase4/README.md#dual-digic-dependency) found that the ordinary loader waits indefinitely if readiness never arrives. These are offline results. No Phase 4 image has been cleared for a camera.

**The [ordinary application](phase4/README.md#application-compile-and-link-status) now links and packages for EOS 5DS firmware 1.1.4.** The [linked worker tests](phase4/README.md#ordinary-application-checks) exercise startup, memory, card selection, font loading and failure handling offline. All 21 initialization callbacks ran with simulated services. The [task replay](phase4/README.md#task-synchronization) ran all 15 task bodies through idle waits and simulated shutdown, with separate stacks and shared queues. The [display replay](phase4/README.md#display-ownership) rendered an ML notification into a private 960 × 540 frame. The [property replay](phase4/README.md#property-delivery-during-redraw) checked 12 display updates during conversion, including retry and cancellation. The [menu replay and screenshots](phase4/README.md#menu-frames) show entry, navigation and dismissal during active conversion. Physical display submission stays disabled. The 5DS audio meter returns zero pending hardware verification. The ordinary 5DS port reads two menu settings and counts module candidates. File writes and external module execution are disabled. Scheduling, live memory headroom and card behavior remain unverified. Keep the ordinary application and the smaller task build off cards. The latest camera result is the [V8b worker marker](#v8b-delayed-worker).

The first custom 5DS.114 target links the ML startup code, one task and an initialization callback with the built-in ML font. The task samples the active GUI mode and draws into a 224 × 48 one-bit buffer in private RAM. [Build and validation](phase4/README.md) cover synthetic task dispatch and the expected pixels. This build has no camera test result. Keep it off cards.

The [file and memory tests](phase4/README.md#file-and-memory-tests) cover 22 interfaces. The [GUI and dialog tests](phase4/README.md#gui-and-dialog-tests) cover the event queue, controller dispatch and Live View failure handling offline. [Read-only property tests](phase4/README.md#properties-and-custom-functions) cover registration, cleanup and three camera settings. [Clock and timer checks](phase4/README.md#clock-and-timers) exercise calendar reads, cancellation, wraparound and missed deadlines. [Task dispatch tests](phase4/README.md#task-dispatch) exercise the ML hook with a synthetic task. [Debug output tests](phase4/README.md#debug-output) check assertion text and flush failures. [Card tests](phase4/README.md#card-and-partition-access) replay partition reads offline. The optional raw bootblock writer is excluded. The [engine reader](phase4/README.md#engine-mirror) uses cached values only. ENGIO writes stay disabled. Physical buttons, display behavior and other unreviewed stubs still need validation. The V7 records below describe the earlier diagnostic builds.

## V6 build on the development Mac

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

The companion Prism research repository owns research/5ds/notes/loader-2026-12-10.md (ROM map, fallback analysis and test ledger), research/5ds/artifacts/SHA256SUMS, and research/5ds/ghidra/PrismRelocCheck.java. All three V6 images embed the same 1,344-byte inner payload as V5. V6c emits its marker in the caller. The linked code then loads the destination into R3 and issues `BLX r3`. The marker alone establishes neither execution of that call nor arrival at the destination. V7a moves the second signal into the linked inner payload.

## V7a inner entry

From this fork’s root on `port/5ds-114-inner-v7`, use the same tools and the matching Prism `research/5ds-inner-v7` relocation script. These targets operate offline. The normal platform build and V6 targets do not enable the inner marker.

```sh
gmake -C platform/5DS.114 prism-v7a
gmake -C platform/5DS.114 prism-v7a-validate prism-v7a-test
```

The first target stages a clean source tree. Repeat it to require byte-identical binaries, ELFs and maps. Override `PRISM_V7_OUT` consistently to use a fresh destination. The only complete package is `build/prism-v7a/prism-v7a-entry.bin` (5,344 bytes, SHA-256 `a46dec190ef51d156889e2e0f1b39f32dd424698287fe6a049d9d97fcb572f73`). The 1,536-byte core alone is unsuitable for SD boot. See Prism’s loader ledger for the owner test procedure and limits.

Stage 4 retains the short outer pulse and omits all V6 success patterns. The loader may illuminate the LED during copy. At ARM `_start` the inner probe forces four dark ticks, emits **two long flashes** (three on, one off, repeated), then restores the on state. The final transition is outside the pair. The register and values come from this platform’s `consts.h` and match the V5/V6 disassembly. The probe saves R0–R3 in a balanced 16-byte frame within the preceding cache routine’s 24-byte stack footprint. It restores NZCVQ before the original non-linking branch. No calls, BSS or DryOS services are required by the probe.

The validator checks the package, linked transfer, marker words, ARM continuation and moved BSS. Ghidra starts at the final load with a preloaded core, uses synthetic RAM, skips device barriers and shortens delays. It checks six LED writes, register and flag restoration, and four relocated branches through the first inner cache call. Six V7a regressions cover the marker and continuation, transfer literal and BLX, Thumb entry, replacement core, checksum and XOR-neutral changes. Physical cache behavior and later startup checkpoints remain separate questions.

On December 11, 2026, the V7a pair was visible at card insertion with the power switch off and again at switch-on with the SD installed. Canon sensor cleaning and menu access followed. Readback matched the reviewed package. Prism’s hardware ledger records the videos and measurements. The next checkpoint is entry into `copy_and_restart()`.

Keep the versioned filename on the host. Copy the package to the verified SD, check it there, rename it on the card to `AUTOEXEC.BIN`, then verify the final file. Alternative names and casing remain untested.

The diagnostic implementation, validation and notes were developed with AI assistance for this fork. Upstream has specific disclosure and authorship restrictions for contributions. [Contribution guide](../../CONTRIBUTING.md) · [LLM policy](../../LLM_POLICY.md)

## V7b restart entry

**Hardware hold.** The owner reported a sustained red lamp and failure to start with the test SD inserted. Preserve existing evidence. Do not deploy this package or repeat the run. The commands below are for offline review only.

Use WSL on Windows with LF source files, GNU make, Bash, host GCC, Python 3, Arm GNU 13.3.Rel1 for Linux x86-64 targeting arm-none-eabi, Ghidra 12.2 and a supported JDK. Run from the ML root with the matching Prism branch beside it. Set `PRISM_TREE` explicitly for other layouts. Use Linux tool paths without spaces. Keep private inputs and the hardware archive outside disposable outputs. The following assumes the Arm tools and Ghidra support directory are on the WSL PATH.

```bash
export ARM_BINPATH="$(dirname "$(command -v arm-none-eabi-gcc)")"
export GHIDRA_HEADLESS="$(command -v analyzeHeadless)"
export PRISM_TREE="$(realpath ../prism)"
export ROM="$PRISM_TREE/research/5ds/roms/1.1.4/ROM1.BIN"
python3 -B platform/5DS.114/diagnostics/test_validate.py V7bTests
make -C platform/5DS.114 prism-v7b
make -C platform/5DS.114 prism-v7b
make -C platform/5DS.114 prism-v7b-validate
make -C platform/5DS.114 prism-v7b-test
```

Each build stages fresh sources and checks an uninstrumented core against the V5/V6 payload digest. Stage 5 recompiles only the boot object for the core. The packaging step uses stage 4. Repeating the build compares both ELFs, maps, binaries and the manifest. Use `PRISM_V7B_OUT` for a new output directory. The normal build does not include the probe. Run V6 and V7a validation and tests with their separate output paths, and run Prism’s suite with `PRISM_HEADLESS` set. Compare archived package hashes independently.

The short outer pulse is unchanged. The first inner ARM instruction must branch without link directly to `copy_and_restart`. The probe uses a balanced 16-byte R0–R3 frame, preserves NZCVQ and has no calls. Its four dark ticks precede short–long–short, with one dark tick after each flash and a final return to LED on. The total is 12 ticks, as in V7a. A tick is 0x00800000 loop iterations. The [owner-approved lamp crops](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/v7b-lamp.png) show 6, 16 and 7 lit frames with four dark frames after each. The lamp then stays visible for the remaining 24.8 s. This supports destination entry only. The SD file lacks an independent readback.

The reviewed Windows build used Docker Desktop on WSL2 with Ubuntu 26.04, JDK 25 and the tools above. Match the updated Prism relocation script with this validator. The script receives both BSS bounds separately from the relocation base. Ghidra follows the final loader transfer and inner branch with synthetic RAM, shortened waits and skipped barriers. It checks all eight LED states, register restoration, the BSS sentinel, 128 ordered zero stores and four relocated branch destinations through the first inner cache call.

The only complete V7b candidate is `build/prism-v7b/prism-v7b-restart.bin`, 5,408 bytes, SHA-256 `da96cf316f48988b971dc5845fdca56690c0b6a44797f7b27024a220d7596bf7`. The core alone is unsuitable for card use. The ARM branch at `0x001CC400` enters the marker at `0x001CC6DC`. Fall-through is at `0x001CC7C8`, first BSS store at `0x001CC85C`, BSS start at `0x001CCA40` and relocation base at `0x001CCA44`. The first word holds `ml_reserved_mem`. The reservation ends at `0x001CCC40`.

Seven synthetic tests cover layout, instruction mutations, continuation, sequence, competing probes and digest handling. Seven bundle tests cover linked code, entry state, payload corruption, checksum, XOR-neutral changes, receipt corruption and a coordinated loader/receipt edit. The validator pins both SHA-256 values independently of the generated manifest. V7a has an independently verified SD readback. The V7b pattern can establish function entry only. Keep physical testing owner-controlled.

## V7c BSS completion

**Hardware observation.** The [Prism evidence](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7c-hardware-evidence) shows two long–short–short groups and a responsive Canon menu. The owner reports normal shutdown. The V7c SD file still lacks an independent readback. The V7b startup incident remains open. V7c tests whether control reaches the end of the zeroing loop before the first ROM copy. It has no recovery mechanism and does not address a later startup failure.

Use the [V7b build environment](#v7b-restart-entry) and the matching V7c version of Prism's `PrismRelocCheck.java`. From the ML root run

```sh
make -C platform/5DS.114 prism-v7c
make -C platform/5DS.114 prism-v7c
make -C platform/5DS.114 prism-v7c-validate prism-v7c-test
```

The second build checks all seven files in `build/prism-v7c/` for equality. Set `PRISM_V7C_OUT` for an independent directory. The 5,408-byte package is `prism-v7c-bss-end.bin` with SHA-256 `d77971446a1b073e50034843d9c74f321dc6e472fc7989c4da71f8f402806f6e`. The inner core is 1,600 bytes. The targets check the uninstrumented payload first, use stage 6 for the boot object and retain stage 4 for the outer loader.

The inner group is **long–short–short**, preceded by four dark ticks and followed by a return to LED on. Each flash has one dark tick after it. The total remains 12 ticks. This replaces the V7b group. A complete group on the verified image would support loop exit. A partial or missing group would leave the cause unresolved. The signal cannot independently verify physical RAM contents, subsequent relocation or normal startup.

The linked ARM code branches from `0x001CC400` to `0x001CC6DC`. While the cursor is below the end, it branches to the store at `0x001CC85C` and returns to the comparison at `0x001CC6E8`. Loop exit falls through to the marker at `0x001CC6F0`. The ROM copy setup resumes at `0x001CC7DC`. Ghidra checks all 128 ordered zero stores and the zeroed region before the marker, snapshots the post-loop registers and flags, checks their restoration, then verifies all four branch edits. Six synthetic tests and eight bundle tests cover the loop, competing markers, instruction mutations, package and manifest checks.

## V7d startup copies

**Hardware observation.** The [Prism recording analysis](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7d-hardware-evidence) shows two short–short–long groups followed by Canon sensor cleaning and SET UP4. The owner confirmed normal shutdown without battery removal. Independent SD readback remains open. Stage 7 signals after the two `blob_memcpy` loops and before the first branch edit. A complete **short–short–long** group supports reaching this boundary. The LED pattern alone cannot establish memory contents or later execution. A missing group does not identify the cause. The V7b incident remains open.

Use the V7b environment with the matching V7d Prism Ghidra script. From the ML root run

```sh
make -C platform/5DS.114 prism-v7d
make -C platform/5DS.114 prism-v7d
make -C platform/5DS.114 prism-v7d-validate prism-v7d-test
```

The opt-in target checks the reference payload first, recompiles the boot object at stage 7 and uses stage 4 for packaging. The second build compares seven files. Set `PRISM_V7D_OUT` to use a fresh directory. The complete package is `build/prism-v7d/prism-v7d-romcopy.bin`, 5,408 bytes, SHA-256 `e83522e91d1731a104df5772c457d1bda8e06e26362704490132b1789f5059b4`. The core alone is incomplete.

After four dark ticks the probe emits two short flashes and one long flash, each followed by one dark tick. The final LED-on store is outside the group. Ghidra compares the full BSS with both original ROM regions in place before PUSH and after POP. The marker starts at `0x001CC728` and ends at `0x001CC814`. All four branch edits follow the marker. Six synthetic tests and eight bundle tests cover loop bodies, bounds, competing markers, delay literals, register handling, patch continuation, package consistency and digests.

## V7e branch patching

**Successful hardware observation.** The [V7e recording analysis](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7e-hardware-evidence) shows two long–short–long groups, responsive Canon menus on 1.1.4 and apparent normal shutdown. The owner confirmed a pass. No separate SD readback record was supplied. On the reviewed image, stage 8 marks return from the fourth existing patch call before inner cache synchronization. The V7b hang remains unexplained.

Use the same environment as V7d with the matching Prism `research/5ds/ghidra/PrismRelocCheck.java`. Run from the ML root.

```sh
make -C platform/5DS.114 prism-v7e
make -C platform/5DS.114 prism-v7e
make -C platform/5DS.114 prism-v7e-validate prism-v7e-test
```

The build reproduces the uninstrumented core, selects stage 8 for the boot object and packages with stage 4. A repeated build compares seven outputs. Set `PRISM_V7E_OUT` for a separate output directory. The complete 5,408-byte package is `build/prism-v7e/prism-v7e-patches.bin`, SHA-256 `03c91ea54702522ae67c56e2d3e9f58e29d9733e45ee1ecffc841823ccfe6e76`. The 1,600-byte core is incomplete.

**Long–short–long.** The opening indication is separate. Two dark ticks precede the group, one dark tick follows each pulse, and a separate LED-on store follows the last gap. The total delay stays at 12 ticks. The marker starts at `0x001CC75C`, immediately after the fourth BL, and ends at `0x001CC848`. The inner cache call is at `0x001CC850`. A complete marker on the verified package would support reaching this point. It cannot prove the contents of RAM or subsequent startup.

Six synthetic tests and eight package tests cover the two loops, four calls, literals, signal, continuation, competing markers, executable identity and file integrity. Ghidra checks both original copies at the first patch, each edit in sequence and preservation of the patched image across the probe. The host verifies the final four branch destinations and the rest of the copied bytes.

## V7f cache return

**Successful insertion observation.** The [recording analysis](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7f-hardware-evidence) shows one short–long–long group and lamp clearance. The owner did not test power-on, shutdown or SD readback on V7f. Stage 9 checks whether the inner `sync_caches()` call returns before the branch to relocated startup. Use the V7e environment with the matching Prism `research/5ds/ghidra/PrismRelocCheck.java`. From the ML root run

```sh
make -C platform/5DS.114 prism-v7f
make -C platform/5DS.114 prism-v7f
make -C platform/5DS.114 prism-v7f-validate prism-v7f-test
```

The output directory defaults to `build/prism-v7f/` under this platform. Set `PRISM_V7F_OUT` consistently for an alternate directory. The complete file is `prism-v7f-syncend.bin`, 5,408 bytes, SHA-256 `74dd0009a4a320fb82a9f7e890950c4b7c1ca9a5c457808fd2fe2ed70de32d49`. The 1,600-byte core alone is incomplete.

**Short–long–long.** The opening indication is separate. Two dark ticks precede the group. Each flash has one dark tick after it. A separate LED-on store follows. V7f keeps the V7e memory layout, patch sites, total programmed delay and stage 4 outer loader. The cache call at `0x001CC760` returns to the marker at `0x001CC764`. The marker ends at `0x001CC850` before ADD R4 and BLX R4. The signal cannot establish physical cache coherency, entry at the relocated destination or ML initialization.

Ghidra uses synthetic cache geometry and checks maintenance instruction order, the saved return PC, stack pointer, R4, all four edits and preservation across the marker. It models no physical cache or interrupt timing. The 14 tests cover the linked placement, marker bytes, entry state, branch sequence, transfer and package integrity. V7b remains unresolved.

## V7g relocated startup

**V7g passed.** The [insertion recording](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7g-hardware-evidence) shows long–long–short and lamp clearance. The owner separately confirmed normal power-on, shutdown and successful SD readback. Stage 10 places one **long–long–short** marker at entry to the ARM pre-cstart wrapper. Its existing caller is in the relocated Thumb startup block. The earlier cache-return site now carries only a symbol for validation. The separate outer indication, two dark ticks before the group, one dark tick after each pulse and final return to red follow the V7f convention.

From the ML root, use the V7f toolchain and matching Prism `research/5ds/ghidra/PrismRelocCheck.java`.

```sh
make -C platform/5DS.114 prism-v7g
make -C platform/5DS.114 prism-v7g
make -C platform/5DS.114 prism-v7g-validate prism-v7g-test
```

The default platform output is `build/prism-v7g/`. Override `PRISM_V7G_OUT` for a fresh destination. The complete package is `prism-v7g-startup.bin`, 5,408 bytes, SHA-256 `7f0a324416e420bb63887303845344dee05d5b08313578e80e3a6e2e3b9faf4d`. The core alone is incomplete.

The relocation base moved four bytes earlier to `0x001CCA40`. The total memory reservation is unchanged. Validation checks the four adjusted targets, cache return, Thumb entry at `0x001CCA4C`, BLX to the marker at `0x001CC604` and the tail call to stock Thumb code. The probe avoids the new stack and restores R2 and flags. The stock path overwrites R0, R1 and R3 before consuming their previous values. The two long pulses each lasted 31 frames and the short pulse lasted 11 frames at roughly 60 fps. The marker alone cannot confirm return from the stock routine or task creation. The earlier V7b hang remains unresolved.

## V7h task creation wrapper

**V7h passed.** The [recording analysis](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7h-hardware-evidence) shows three short flashes followed by one long flash and eventual lamp clearance. The owner confirmed power-on and shooting, with the usual diagnostic startup delay. Shutdown and SD readback remain unverified. Stage 11 uses the existing BLX from relocated cstart into `my_create_init_task()`. The marker precedes the descriptor checks. Its only scratch registers are R3 and R12. The following two loads and compare replace these and NZCV. All three arguments, the stack and return address are preserved. The V7g diagnostic is absent. The four branch edits and total memory reservation retain the V7g layout.

Use the V7g environment and the matching Prism `research/5ds/ghidra/PrismRelocCheck.java`. From the ML root run

```sh
make -C platform/5DS.114 prism-v7h
make -C platform/5DS.114 prism-v7h
make -C platform/5DS.114 prism-v7h-validate prism-v7h-test
```

The full package is `build/prism-v7h/prism-v7h-creator.bin` under this platform, 5,408 bytes, SHA-256 `f39333e1064b3a235c918bced03b1d048d47d78625607e25bc4d4c738f60847f`. Use `PRISM_V7H_OUT` for a separate output directory. The 1,600-byte core alone is incomplete.

**Short–short–short–long.** Two dark ticks precede four pulses. A dark tick follows each pulse. The opening indication and later return to red are separate. The 12-tick marker starts at `0x001CC534` and ends at `0x001CC620`. Validation checks the descriptor, guard instructions, task pointer and handoff to `0xFE3F3FC8` offline. The observed marker supports wrapper entry. Task creation, ML initialization and recovery remain unverified.

## V7i initialization task entry

**V7i passed at insertion.** The [recording analysis](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7i-hardware-evidence) shows four pulses of 6, 6, 16 and 6 frames at about 60 fps. A single dark frame separates the marker from later light. The lamp cleared at 7.820 s. Power-on, shooting, shutdown and SD readback remain unverified. Stage 12 places a single marker at the first statement of `my_init_task()` in `src/boot.h`. Only the staged 5DS.114 diagnostic supplies `ML_DIAG_INIT_ENTRY`. The linked prologue saves all four arguments before the marker uses R3, R12 and flags. No extra stack space is used by the marker. The creator keeps the existing memory checks and `0x840` reservation.

Use the V7g environment with the matching Prism `research/5ds/ghidra/PrismRelocCheck.java`. From the ML root run

```sh
make -C platform/5DS.114 prism-v7i
make -C platform/5DS.114 prism-v7i
make -C platform/5DS.114 prism-v7i-validate prism-v7i-test
```

The full package is `build/prism-v7i/prism-v7i-taskrun.bin` under this platform, 5,408 bytes, SHA-256 `443e3432606f3a23eed5347de7d1283d2b71b7e1b2dcf38c356bd800d82e3dc4`. Use `PRISM_V7I_OUT` for a separate output directory. The 1,600-byte core is incomplete.

**Short–short–long–short.** Two dark units precede the group, with one dark unit between pulses. Each unit uses half V7h’s short loop count. The last pulse ends dark. Later activity, including possible equal post-hook pulses, is separate. The marker runs at `0x001CC62C` before the usage store and pre-hook. Validation injects a synthetic task launch after checking the handoff to Canon’s creator. It follows the saved arguments to stock Thumb entry. The observed sequence supports entry into `my_init_task()`. V7i alone cannot establish pre-hook entry, stock return, post-hook entry or full ML initialization.

## V7j pre-init hook

**V7j passed at insertion.** The [recording analysis](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7j-hardware-evidence) shows four pulses of 6, 16, 6 and 6 frames at about 60 fps. Six dark frames separate the marker from later light. The lamp cleared at 6.437 s. Power-on, shooting, shutdown and SD readback remain unverified. Stage 13 rebuilds `boot_hooks.o` in the private diagnostic tree. The only marker runs in `diagnostics/boot_hooks.c` after the pre-init stage store and before the original lamp-off store and return. The task entry marker is absent. The reservation remains `0x840` bytes.

Use the V7g environment with the matching Prism `research/5ds/ghidra/PrismRelocCheck.java`. From the ML root run

```sh
make -C platform/5DS.114 prism-v7j
make -C platform/5DS.114 prism-v7j
make -C platform/5DS.114 prism-v7j-validate prism-v7j-test
```

The complete package is `build/prism-v7j/prism-v7j-preinit.bin` under this platform, 5,408 bytes, SHA-256 `e50590ed32048798002e20294cd3296b0c6e65007f174d7b8df8533e04208b95`. Use `PRISM_V7J_OUT` for a separate output directory. The 1,600-byte core is incomplete.

**Short–long–short–short.** The long pulse is second. A one-unit dark wait after the last pulse helps separate the marker from later light. V7j uses V7i’s short wait unit. The marker spans `[0x001CC89C, 0x001CC97C)` and adds no stack operations. Validation follows a synthetic task dispatch through the hook and verifies the four arguments at stock Thumb entry. The observed marker supports reaching the pre-init stage. This V7j marker precedes hook return and stock initialization. See [V7k](#v7k-post-init-hook) for the later checkpoint.

## V7k post-init hook

**V7k passed at insertion on December 19, 2026.** The [recording analysis](https://github.com/teezyyoxo/prism/blob/research/5ds-inner-v7/research/5ds/notes/loader-2026-12-10.md#v7k-hardware-evidence) shows 16, 6, 6 and 6 lit frames at about 60 fps. The long pulse moved from second in V7j to first in V7k. The marker spans 4.552–5.335 s. Four dark frames separate the marker from later activity. The lamp cleared at 7.087 s.

**Owner report.** The owner confirmed normal startup, shooting, Canon menu access, reviewing captured photos with the Play button, and shutdown. The owner also saw the startup lights at power-on, as with earlier diagnostic images. The recording covers insertion only. The power-on pulse sequence was not measured. SD readback remains unverified.

Stage 14 puts the marker in `diagnostics/boot_hooks.c` after `boot_post_init_task()` stores its stage word and before the existing sleep loop. The pre-hook returns to its original stage store and lamp-off behavior. The reservation stays at `0x840` bytes.

Use the V7g environment with the matching Prism `research/5ds/ghidra/PrismRelocCheck.java`. From the ML root run

```sh
make -C platform/5DS.114 prism-v7k
make -C platform/5DS.114 prism-v7k
make -C platform/5DS.114 prism-v7k-validate prism-v7k-test
```

The complete package is `build/prism-v7k/prism-v7k-postinit.bin` under this platform, 5,408 bytes, SHA-256 `c5e14de3da10950815aa1e34dc5fd4d1296fa6854176380673ca55442a152aaa`. Use `PRISM_V7K_OUT` for a separate output directory. The 1,600-byte core is incomplete.

**Long–short–short–short.** The first pulse is long. The marker at `[0x001CC8CC, 0x001CC9AC)` keeps V7j’s wait lengths and final dark interval. Three equal flashes may follow. They come from the original loop, which requests six 250 ms sleeps. The shared card lamp can obscure the sequence.

The validator checks entry to Canon initialization with all four arguments and supplies a simulated return. It checks the post-hook stage, marker, sleep calls, completion stage and task return with the original result. The observed marker supports entry to the post-hook after the stock call returned. The recording shows 86 consecutive lit frames after the gap, then a final one-frame flash after 14 dark frames. This does not resolve three separate sleep-based pulses. Hook completion, the final task return and full ML initialization remain unverified on hardware.

This closes the planned V7 observations. At V7k the full application stopped at undefined `PLAY_MODE`. The [Phase 4 build](#phase-4-offline-task-core) addresses that compiler error. The unresolved V7b startup failure remains a reliability concern.
