# SPDX-License-Identifier: GPL-2.0-or-later
"""V1341–1350. Deliver a processor completion during USB sampling or from idle."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE

import test_startup_usb_reset_observation as checked
from test_services import Replay
from test_startup_usb_ack_samples import READ, Transfers
from test_startup_usb_reset_observation import irq, power, recovery
from test_usb_replay import bundle, run, v, verify_v33

INSTALLER = 0xfe571a90
EVENT = 0xfe4df1ea


def trial(r, point, profile, order, position):
    original = Transfers.access
    explicit = irq.recovery.control
    seen, boundary = [], []
    for pc in (INSTALLER, EVENT, power.HANDLER, irq.recovery.RESUME):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: seen.append(pc), begin=pc, end=pc)

    def interrupt(at):
        task = irq.WORKER if order else irq.IDLE
        v.require(r.load(irq.CURRENT) == task and not seen and not boundary, "interruption point")
        power.stalled(r, 0)
        saved = r.cpu.context_save()
        power.vector(r)
        v.require(r.load(irq.CURRENT) == task and seen == [power.HANDLER],
                  "processor returned to same task")
        r.cpu.context_restore(saved)
        power.stalled(r)
        irq.recovery.check_usb(r)
        boundary.append(at)

    def access(bus, pc, stop, op, reg, value, result, *prior):
        original(bus, pc, stop, op, reg, value, result, *prior)
        slot = len(bus.trace)
        if slot == position:
            v.require(reg == 24 and ((op == READ and result == irq.REPLY) if slot % 8 == 1
                      else (op == irq.WRITE and value == irq.REPLY)), "sample or acknowledgement")
            interrupt(slot)

    def control(machine, active):
        if not order:
            v.require(not r.load(irq.ENTRY), "no supplied USB vector")
            interrupt(0)
            clock = irq.recovery.CLOCK
            now = 1000*r.load(clock)+r.load(clock+4)//1000000
            for tick in range(1, 11):
                irq.recovery.pulse(r, now+10*tick)
                power.stalled(r)
                irq.recovery.check_usb(r)
                v.require(r.load(irq.CURRENT) == irq.IDLE and not r.load(irq.ENTRY)
                          and r.load(irq.QUEUE) == irq.WORKER, "idle after processor return")
        power.stalled(r)
        irq.recovery.check_usb(r)
        v.require(seen == [power.HANDLER] and boundary == [position], "only late completion")
        explicit(machine, active)

    with patch.object(Transfers, "access", access), patch.object(irq.recovery, "control", control):
        result, ticks, _ = checked.trial(r, point, profile, tuple(irq.recovery.STAGES).index(point), order)
    v.require(seen == [power.HANDLER, irq.recovery.RESUME], "explicit selection last")
    return result, ticks if order else ticks+10


if __name__ == "__main__":
    run("v1350", irq.exercise, [], "64 vector controls before independent interrupt timing")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in irq.recovery.STAGES:
        for profile in ("late", "missing"):
            for order in ((1, 13), (13, 1), ()):
                for position in ((1, 7, 9, 15) if order else (0,)):
                    result = trial(Replay(rom), point, profile, order, position)
                    print("PASS: interrupt", point, profile, *order, position, *result)
