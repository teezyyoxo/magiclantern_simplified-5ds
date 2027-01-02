# SPDX-License-Identifier: GPL-2.0-or-later
"""V1141–1150. Separate a longer peer wait from an independent USB interrupt."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP

import test_startup_stage_usb_recovery as stage
from test_services import STACK, STOP, Replay
from test_startup_stage_peer_response import CALL, CTX, JOB
from test_startup_stage_usb_command import SUBMIT
from test_startup_usb_dispatch import DRIVER
from test_startup_usb_manager_return import save
from test_startup_usb_recovery_compare import semaphore, startup
from test_startup_usb_registered_irq import (ALLOC, BOARD, CURRENT, DONE, ENTRY, FREE, IDLE, INSTALL,
                                             ISR, LINE, NEXT, POST, QUEUE, RECHECK, SELECT, SWITCH,
                                             USB_IRQ, WORKER, exercise, interrupt, recovery, reply,
                                             sample, until)
from test_usb_replay import bundle, run, v, verify_v33


def controlled_irq(r, frames, mode):
    v.require(not r.load(ENTRY) and not r.load(0x44d8), "unconfigured USB fixture")
    previous = r.code[:]
    r.code.extend([*BOARD, *SUBMIT, (POST, POST+4)])
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in (FREE, ALLOC))]
    # Supply a prior install as a separate control. Do not run command 22.
    until(r, 0xfe0f77f5, 0xfe0f7806)
    Replay.call(r, INSTALL, (0, USB_IRQ, ISR+1, 0), 0)
    v.require(r.load(LINE+16) == USB_IRQ, "controlled line enable")
    v.require(r.load(DRIVER+72) == 0xfe49d85d, "default callback before enable")
    visits = []
    for pc in (0xfe49d85c, 0xfe57211a, recovery.RESUME):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: visits.append(pc), begin=pc, end=pc)
    r.code.append((0xfe49d85c, 0xfe49d85e))
    interrupt(r, frames, 1)
    if mode == "clear":
        until(r, RECHECK+1, NEXT, sample(24, 0), sample(29, 0))
    else:
        reply(r, 1 if mode == "kind1" else 2)
        until(r, SELECT+1, NEXT, sample(29, 0))
    v.require(visits == ([0xfe49d85c] if mode == "kind1" else []), "callback path")
    until(r, NEXT+1, SWITCH)
    v.require(r.load(CURRENT) == IDLE and r.load(QUEUE) == WORKER, "USB worker parked")
    until(r, SWITCH+1, STOP)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK-12288, "back to interrupted idle")
    recovery.check_usb(r)
    r.code = previous


def trial(r, point, profile, mode):
    extra = 3001 if (profile, mode) == ("missing", "quiet") else 0
    frames, events = {}, []
    release_usb, run_trial, control = stage.release_usb, recovery.trial, recovery.control

    def park(machine, *args):
        release_usb(machine, *args)
        context = machine.cpu.context_save()
        save(machine, WORKER, STACK-8192, frames)
        machine.cpu.context_restore(context)

    def begin(machine, *args):
        def tested_irq(machine):
            controlled_irq(machine, frames, mode)
        return run_trial(machine, *args, driver=tested_irq if mode != "quiet" else None)

    def observe(machine, active):
        now = 1000*machine.load(recovery.CLOCK)+machine.load(recovery.CLOCK+4)//1000000
        v.require(machine.load(ENTRY) == (0 if mode == "quiet" else ISR+1), "pre-control vector")
        sem = semaphore(machine, 2*machine.load(0x46b4))
        v.require(machine.load(CTX+28) == (JOB if profile == "missing" else 0)
                  and machine.load(DRIVER+72) == 0xfe49d85d, "callback and peer before control")
        if profile == "missing":
            recovery.blocked(machine, sem)
        for pc in (CALL-1, 0x80007f88, 0x800088ca, recovery.BUILDER, recovery.RESUME):
            machine.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: events.append(pc),
                                 begin=pc, end=pc)
        for tick in range(1, extra+1):
            recovery.pulse(machine, now+tick*10)
            recovery.check_usb(machine)
            recovery.blocked(machine, sem)
            v.require(machine.load(CURRENT) == IDLE and machine.load(QUEUE) == WORKER,
                      "idle and worker still waiting")
        v.require(not events and machine.load(DONE+8) == 1
                  and (machine.load(recovery.CLOCK), machine.load(recovery.CLOCK+4))
                  == recovery.bulk.stamp(now+10*extra), "no independent recovery")
        control(machine, active)

    with patch.object(stage, "release_usb", park), patch.object(recovery, "trial", begin), \
            patch.object(recovery, "control", observe):
        result = startup(r, point, profile, int(profile == "late"))
    v.require(events == [recovery.RESUME], "explicit control selected the manager")
    return result, extra+100


if __name__ == "__main__":
    run("v1150", exercise, [], "64 USB registration controls before the suspended manager checks")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for profile in ("ack", "late", "missing"):
            for mode in ("quiet", "clear", "kind2", "kind1"):
                result, ticks = trial(Replay(rom), point, profile, mode)
                print("PASS: independent", point, profile, mode, result, ticks, "explicit only")
