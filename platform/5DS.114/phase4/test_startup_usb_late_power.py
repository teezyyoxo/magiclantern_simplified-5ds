# SPDX-License-Identifier: GPL-2.0-or-later
"""V1300. Deliver a late processor completion after both reply handlers return."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE

import test_startup_reboot_sources as sources
import test_startup_usb_reset_observation as checked
from test_services import Replay
from test_startup_usb_reset_observation import irq, power, recovery
from test_usb_replay import bundle, v, verify_v33


def trial(r, point, profile, cut, kinds, after):
    original = recovery.paired
    resume = irq.recovery.control
    visits = []

    def completion(machine):
        power.stalled(machine, 0)
        machine.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: visits.append(pc),
                             begin=power.HANDLER, end=power.HANDLER)
        power.vector(machine)
        power.stalled(machine)
        irq.recovery.check_usb(machine)

    def deliver(machine, frames, order):
        original(machine, frames, order)
        if not after:
            completion(machine)

    def final(machine, active):
        if after:
            completion(machine)
        v.require(visits == [power.HANDLER], "processor completion")
        power.stalled(machine)
        irq.recovery.check_usb(machine)
        resume(machine, active)

    with patch.object(recovery, "paired", deliver), patch.object(irq.recovery, "control", final):
        result, ticks, _ = checked.trial(r, point, profile, cut, kinds)
    v.require(ticks == 100, "clock window")
    return result


def compare(rom, case, result=0):
    r = sources.fresh(rom)
    visits = checked.observe(r)
    if case in sources.CASES:
        sources.version(r, case)
        count = 1 if case in ("busy", "unchanged", "setter-error") else 2
        expected = [sources.CALLBACK-1]*count
        if case == "repeated":
            expected.append(sources.CALLBACK-1)
        if case in ("exact", "superset", "repeated"):
            expected.extend([0xfe6a15ce, power.REBOOT, power.SET])
        if case == "repeated":
            expected.append(sources.CALLBACK-1)
    else:
        sources.direct(r, case, result)
        expected = [0xfe14143a if case == "named" else 0xfe3d86c0, power.SET]
    v.require(visits == expected, "version or direct request")
    return visits.count(power.SET)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected V33 directory and ROM1 path")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for case in sources.CASES:
        print("PASS: source", case, compare(rom, case))
    for case in ("named", "table"):
        for status in (0, 9):
            print("PASS: direct", case, status, compare(rom, case, status))
    for i, point in enumerate(irq.recovery.STAGES):
        for j, profile in enumerate(("late", "missing")):
            for order in ((1, 13), (13, 1)):
                cut = (i+j+int(order[0] == 13)*2) % 4
                for after in (False, True):
                    outcome = trial(Replay(rom), point, profile, cut, order, after)
                    print("PASS: completion", point, profile, cut, *order, 100*after, outcome)
