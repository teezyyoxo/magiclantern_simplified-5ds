# SPDX-License-Identifier: GPL-2.0-or-later
"""V1291–1300. Watch the suspended USB manager across DMA replies and clock ticks."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE

import test_startup_reboot_dialog as dialog
import test_startup_reboot_timing as power
import test_startup_usb_recovery_ordering as recovery
from test_services import REGS, Replay
from test_startup_reset import EXCEPTION
from test_startup_usb_ack_samples import Transfers
from test_startup_usb_recovery_ordering import early, irq
from test_usb_replay import bundle, run, v, verify_v33


def observe(r):
    visits = []

    def record(cpu, pc, *_):
        if pc != power.SET or cpu.reg_read(REGS[0]) == power.KEY:
            visits.append(pc)

    # Check the key on entry, before the replay service writes its return value.
    r.cpu.hook_del(r.step_hook)
    for pc in (*power.SITES, *power.DIALOGS, power.SET, power.REBOOT, EXCEPTION,
               power.ASSERT, power.DECISION, irq.recovery.RESUME):
        r.cpu.hook_add(UC_HOOK_CODE, record, begin=pc, end=pc)
    r.step_hook = r.cpu.hook_add(UC_HOOK_CODE, r.step)
    return visits


def trial(r, point, profile, cut, kinds):
    visits = observe(r)
    bus = None
    original = irq.until

    def reply(machine, kind):
        nonlocal bus
        if bus is None:
            machine.code.append((irq.HANDLE, 0xfe49d236))
            machine.store(irq.PIN, 1 << 16)
            bus = Transfers(machine)
        bus.reply(kind)

    def advance(machine, pc, stop, *calls):
        if bus is not None and pc == irq.SELECT+1 and stop == irq.NEXT:
            v.require(calls[-1] == irq.sample(29, 0), "expected tail read")
            bus.tail(pc, *calls[:-1])
        else:
            original(machine, pc, stop, *calls)

    if kinds:
        with patch.object(irq, "reply", reply), patch.object(irq, "until", advance):
            result = recovery.trial(r, point, profile, cut, kinds, True)
        v.require(len(bus.trace) == bus.bus.interrupts == 16, "paired transfers")
        ticks = 100
    else:
        result, ticks = early.trial(r, point, profile, "quiet")
    expected = [power.DECISION]
    if profile != "ack":
        expected.extend([power.DECISION, power.ASSERT, power.DECISION])
    v.require(visits == expected+[irq.recovery.RESUME], "diagnostic then explicit resume only")
    return result, ticks, len(expected)


def check_dialog(rom, app, event, result):
    r = dialog.fresh(rom)
    visits = observe(r)
    dialog.trial(r, app, event, result)
    start, callback = dialog.APPS[app][:2]
    expected = [start-1, callback-1]
    if event == 6:
        site = 0xfe72ef8a if app == "flash" else 0xfe737ec0
        expected.extend([site, power.REBOOT, power.SET])
    v.require(visits == expected, "reboot request observation")
    return len(visits)


if __name__ == "__main__":
    run("v1300", irq.exercise, [], "64 vector comparisons before the wake and reset tests")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for app in ("flash", "lens"):
        for event, result in ((6, 0), (6, 9), (0x804, 0), (0x805, 0)):
            print("PASS: observer", app, event, result, check_dialog(rom, app, event, result))
    for i, point in enumerate(irq.recovery.STAGES):
        for j, profile in enumerate(("ack", "late", "missing")):
            for k, kinds in enumerate(((), (1, 13), (13, 1))):
                cut = (i+j+2*k) % 4 if kinds else -1
                result = trial(Replay(rom), point, profile, cut, kinds)
                print("PASS: wake", point, profile, cut, *kinds, *result, "explicit only")
