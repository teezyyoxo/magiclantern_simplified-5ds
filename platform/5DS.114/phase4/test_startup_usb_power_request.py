# SPDX-License-Identifier: GPL-2.0-or-later
"""V501–510. Deliver the power worker's change through the waiting property task."""
from pathlib import Path
import sys

from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_abort_review import (ABORT, ALLOC, CHANGE, CHANNEL, COPY, CURRENT, ENVELOPE,
                                           LOG, MANAGER, POWER_TASK, PROPERTY, QUEUE, STATE, STAGES,
                                           SWITCH, UC_ARM_REG_LR, UC_ARM_REG_SP, advance, arm, copy,
                                           final_stage, prepare, start, suspended, trigger, unchanged,
                                           until, words)
from test_startup_usb_abort_input import ANSWER, EMPTY_KEY, PM_ENTRY, RX, SIGNAL
from test_startup_usb_abort_dispatch import GATE, TX_TABLE
from test_startup_usb_report_owner import CAPACITY, DROP, FREE, MAIL, RETURN, THREAD
from test_usb_replay import bundle, run, v, verify_v33

KEY, INDEX, RECORD, OWNER = 0x80020001, 0x115000, 0x115100, 0x115200
MODES = ("open", "closed", "inhibited", "absent")
FRAME = bytes((1, 6, 6, 5, 4, 1, 0, 0, 0))


def install(r):
    saved = r.cpu.context_save()
    r.code.extend([(0xfe2df954, 0xfe2df99c), (0xfe2ddb94, 0xfe2ddbb4)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-53248)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for i in range(2):
        dst = RECORD+36*i
        if i:
            until(r, 0xfe2df997, 0xfe2df976)
        steps = [(0xfe464784, (1, 132), INDEX)] if not i else []
        until(r, 0xfe2df955 if not i else 0xfe2df977, 0xfe2df996, *steps,
              (ALLOC, (36,), dst), (COPY, (dst+4, 0xfe9fc430+16*i, 4), copy(r)),
              (ALLOC, (24,), OWNER+24*i))
    v.require(r.load(0xa34c) == INDEX and r.load(INDEX+4) == r.load(RECORD+60) == OWNER+24
              and r.load(RECORD+36) == KEY and words(r, OWNER+36, 2) == (0xfe2ddb95, 0xfe9fc434),
              "group four power owner")
    r.cpu.context_restore(saved)


def pending(r, stage, mode="open", tracked=True):
    _, saved, alarm = prepare(r, stage)
    if mode != "absent":
        install(r)
    worker = start(r, saved, alarm, 0, tracked)
    r.seq = r.load(0x4910)
    frame = arm(r, alarm)
    v.require(r.load(TX_TABLE+4*r.load(RX+12)) == ANSWER and not r.load(SIGNAL),
              "outgoing slot after incoming power request")
    return worker, frame, alarm


def request(r, stage, mode="open"):
    worker, frame, alarm = pending(r, stage, mode)
    trigger(r, False, 128)
    frame = advance(r, frame, 15004, alarm)
    trigger(r, True, 0x8000)
    final_stage(r, frame, 15413, alarm)
    v.require(r.load(CURRENT) == POWER_TASK and not r.load(MAIL)
              and r.load(MAIL+16) == CAPACITY and r.load(STATE) == 2,
              "power still running after direct handoff")
    return worker


def pause(r):
    # Isolate delivery by explicitly parking the power task on its empty queue.
    # Its real continuation at FE0F3124 is outside this scheduling control.
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-53248)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (CHANNEL, INDEX+192, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, 0xfe3f4498, SWITCH)
    v.require(r.load(CURRENT) == THREAD and r.load(QUEUE) == POWER_TASK, "property task selected")


def dispatch(r, worker, mode="open", tracked=True):
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), PM_ENTRY-1, (DROP, (ENVELOPE,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (PROPERTY, 6, CHANGE, 16),
              "power change handoff")
    slot = r.load(RX+12)
    r.store(GATE, int(mode != "closed"))
    r.store(GATE-4, int(mode == "inhibited"))
    steps = []
    if mode == "absent":
        steps.append((LOG, (None, 3, None, KEY, 0xb08), 0))
    elif mode != "inhibited":
        steps.append((COPY, (None, None, 2), copy(r)))
        if mode == "open":
            steps.append((COPY, (ANSWER+5, None, 5), copy(r)))
    until(r, PM_ENTRY, RETURN, *steps, (FREE, (CHANGE,), 0))
    sent = mode == "open"
    record = r.load(r.load(0x4914)+36)-28
    v.require(bytes(r.cpu.mem_read(ANSWER+2, 9)) == (FRAME if sent else bytes(9))
              and r.load(RX+12) == (slot+sent) % 50 and r.load(SIGNAL) == 0xc0003*sent
              and r.load(PROPERTY+28) == (ABORT if tracked else EMPTY_KEY)
              and r.load(record+12) == int(tracked) and suspended(r, MANAGER),
              "transmit separate from tracked input")
    return r.cpu.context_save()


def trial(r, stage, mode):
    worker = request(r, stage, mode)
    pause(r)
    dispatch(r, worker, mode)
    until(r, RETURN+1, SWITCH)
    unchanged(r)


def exercise(r):
    trial(r, "header", "open")


def sweep(rom):
    for stage in STAGES:
        for mode in MODES:
            r = Replay(rom)
            trial(r, stage, mode)
            print("PASS: change", stage, mode, "next slot", r.load(RX+12), "power still tracked")


if __name__ == "__main__":
    run("v510", exercise, [], "64 group four power requests with the original abort still tracked")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
