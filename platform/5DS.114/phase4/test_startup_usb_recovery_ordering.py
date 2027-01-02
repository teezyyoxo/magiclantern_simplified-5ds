# SPDX-License-Identifier: GPL-2.0-or-later
"""V1241–1250. Track provider stores and paired notices with the manager suspended."""
from functools import partial
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP

import test_startup_usb_independent_return as early
import test_startup_usb_registered_irq as irq
from test_services import Replay, STACK, STOP
from test_startup_usb_callback_recovery import CLIENT_TOP, ROUTE, TRACE, asleep
from test_startup_usb_callback_setup import OWNER
from test_startup_usb_first_state import ALT, DEFAULTS, DRIVER, TABLE, gate, slots, watch
from test_startup_usb_flag_timing import SECOND
from test_startup_usb_paired_replies import busy
from test_startup_usb_resume_sources import CALLBACKS
from test_usb_replay import bundle, run, v, verify_v33

TARGET = {1: DEFAULTS[0]-1, 13: DEFAULTS[2]-1}


def paired(r, frames, kinds):
    v.require(not r.load(irq.ENTRY) and not r.load(0x44d8) and slots(r) == DEFAULTS,
              "no prior enable")
    previous = r.code[:]
    r.code.extend([*irq.BOARD, *early.SUBMIT, (irq.POST, irq.POST+4),
                   (ROUTE, ROUTE+36), *((p, p+2) for p in TARGET.values())])
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in (irq.FREE, irq.ALLOC))]
    irq.until(r, 0xfe0f77f5, 0xfe0f7806)
    Replay.call(r, irq.INSTALL, (0, irq.USB_IRQ, irq.ISR+1, 0), 0)
    v.require(r.load(irq.LINE+16) == irq.USB_IRQ, "controlled enable")
    entered = []
    for pc in (*TARGET.values(), CALLBACKS[0]-1, CALLBACKS[2]-1, irq.recovery.RESUME):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: entered.append(pc), begin=pc, end=pc)
    irq.interrupt(r, frames, 1)
    for i, kind in enumerate(kinds):
        if i:
            irq.until(r, irq.NEXT+1, irq.RECHECK, (irq.FREE, (SECOND,), 0))
        if kind:
            irq.reply(r, kind)
            log = [TRACE] if kind == 13 else []
            irq.until(r, irq.SELECT+1, irq.NEXT, *log, irq.sample(29, 0))
        else:
            irq.until(r, irq.RECHECK+1, irq.NEXT, irq.sample(24, 0), irq.sample(29, 0))
        v.require(entered == [TARGET[k] for k in kinds[:i+1] if k]
                  and r.load(irq.Q) == irq.CLIENT and r.load(irq.DONE+8) == 1,
                  "default handlers only")
        if not i:
            busy(r, 1)
    irq.until(r, irq.NEXT+1, irq.SWITCH)
    v.require(r.load(irq.CURRENT) == irq.IDLE and r.load(irq.QUEUE) == irq.WORKER,
              "both notices drained")
    irq.until(r, irq.SWITCH+1, STOP)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK-12288, "idle restored")
    irq.recovery.check_usb(r)
    r.code = previous


def trial(r, point, profile, cut, kinds, repeat):
    events, checkpoints = [], []

    def start(machine):
        r.cpu.mem_map(CLIENT_TOP-4096, 4096)
        saved = asleep(machine, cut, CLIENT_TOP)
        watch(r, events)
        return saved

    def test(machine, frames, mode):
        checkpoints.append((r.load(DRIVER), r.load(DRIVER+28), r.load(ALT), r.load(TABLE)))
        if repeat:
            saved = machine.cpu.context_save()
            before = machine.code[:]
            machine.code.append((0xfe5729c2, 0xfe572a1a))
            v.require(machine.load(OWNER) == 1, "client already registered")
            Replay.call(machine, 0xfe5729c3, (), 1)
            machine.cpu.context_restore(saved)
            machine.code = before
            irq.recovery.check_usb(machine)
        paired(machine, frames, kinds)

    two_posts = partial(irq.recovery.trial, driver_posts=2)
    with patch.object(gate, "asleep", start), patch.object(early, "controlled_irq", test), \
            patch.object(irq.recovery, "trial", two_posts):
        result, ticks = early.trial(r, point, profile, "pair")
    v.require(events == [(0xfe49c8be, DRIVER, 1), (0xfe49c8c0, DRIVER+28, 2)]
              and checkpoints == [(1, 2, 0, 0)] and ticks == 100 and slots(r) == DEFAULTS
              and r.load(DRIVER) == 1 and not r.load(ALT) and not r.load(TABLE),
              "active provider without an open through explicit selection")
    return result


if __name__ == "__main__":
    run("v1250", irq.exercise, [], "64 vector comparisons before paired recovery")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for i, point in enumerate(irq.recovery.STAGES):
        for j, profile in enumerate(("ack", "late", "missing")):
            for k, kinds in enumerate(((1, 13), (13, 1))):
                for repeat in (False, True):
                    cut = (i+j+2*k+int(repeat)) % 4
                    result = trial(Replay(rom), point, profile, cut, kinds, repeat)
                    print("PASS: suspended", point, profile, cut, *kinds, repeat, result, "explicit only")
