# SPDX-License-Identifier: GPL-2.0-or-later
"""V1191–1200. Route the second reply through both sides of client installation."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE

import test_startup_usb_gate_wait as gate
import test_startup_usb_independent_return as early
import test_startup_usb_priority_close as client
import test_startup_usb_registered_irq as irq
from test_services import Replay
from test_startup_usb_manager_return import CLIENT_TOP
from test_startup_usb_registration_order import CALLBACKS, DEFAULTS, RECORD, asleep, slots
from test_usb_replay import bundle, run, v, verify_v33

ROUTE, DEFAULT, INSTALLED = 0xfe49d0f2, DEFAULTS[2]-1, CALLBACKS[2]-1
TRACE = (irq.LOG, (49, 1), 0)


def watch(r, events):
    def enter(cpu, pc, *_):
        events.append(pc)

    def clear(cpu, access, addr, size, value, data):
        events.append((addr, size, value))

    for pc in (DEFAULT, INSTALLED, irq.recovery.RESUME):
        r.cpu.hook_add(UC_HOOK_CODE, enter, begin=pc, end=pc)
    for addr in (RECORD+60, RECORD+44):
        r.cpu.hook_add(UC_HOOK_MEM_WRITE, clear, begin=addr, end=addr+3)


def before(r, point, profile, cut):
    events = []

    def start(machine):
        machine.cpu.mem_map(CLIENT_TOP-4096, 4096)
        return asleep(machine, cut, CLIENT_TOP)

    def second(machine, kind):
        v.require(kind == 2 and slots(machine) == DEFAULTS, "pre-open default pair")
        watch(machine, events)
        machine.code.extend([(ROUTE, ROUTE+36), (DEFAULT, DEFAULT+2)])
        irq.reply(machine, 13)

    def routed(machine, pc, stop, *calls):
        if pc == irq.SELECT+1:
            calls = (TRACE, *calls)
        irq.until(machine, pc, stop, *calls)

    with patch.object(gate, "asleep", start), patch.object(early, "reply", second), \
            patch.object(early, "until", routed):
        result, ticks = early.trial(r, point, profile, "kind13")
    v.require(events == [DEFAULT, irq.recovery.RESUME] and ticks == 100, "default then control")
    return result


def after(r, point, profile, cut, credit):
    events = []
    with patch.object(client, "asleep", lambda m: asleep(m, cut, CLIENT_TOP)):
        frames = irq.parked(r, point, profile, int(profile == "late"), credit)
    v.require(slots(r) == CALLBACKS and r.load(RECORD+32), "installed pair")
    watch(r, events)
    irq.interrupt(r, frames, credit)
    irq.reply(r, 13)
    r.code.extend([(ROUTE, ROUTE+36), (INSTALLED, INSTALLED+18)])
    irq.until(r, irq.SELECT+1, irq.NEXT, TRACE, (0xfe3f3e0c, (50, 3), 0), irq.sample(29, 0))
    irq.until(r, irq.NEXT+1, irq.SWITCH)
    v.require(events == [INSTALLED, (RECORD+60, 4, 0), (RECORD+44, 4, 0)]
              and r.load(irq.CURRENT) == irq.IDLE and r.load(irq.DONE+8) == credit
              and r.load(irq.Q) == irq.CLIENT and r.load(irq.QUEUE) == irq.WORKER
              and not r.load(irq.DONE), "clears without wake or credit change")


if __name__ == "__main__":
    run("v1200", irq.exercise, [], "64 USB vector comparisons before routing kind 13")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for i, point in enumerate(irq.recovery.STAGES):
        for j, profile in enumerate(("ack", "late", "missing")):
            for cut in range(4):
                outcome = before(Replay(rom), point, profile, cut)
                print("PASS: default", point, profile, cut, outcome, "explicit only")
            for credit in (0, 1):
                # Balance all four start positions across the stage rows.
                cut = (i+j+credit) % 4
                after(Replay(rom), point, profile, cut, credit)
                print("PASS: installed", point, profile, cut, credit, "two clears no wake")
