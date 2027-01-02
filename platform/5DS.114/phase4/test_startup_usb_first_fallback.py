# SPDX-License-Identifier: GPL-2.0-or-later
"""V1211–1220. Run command 27 and follow the alternate provider's first open."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK, STOP
from test_startup_stage_fifth_recovery import queue
from test_startup_usb_gate_queue import BLOCK, HANDLE
from test_startup_usb_initial_delivery import CALLBACKS, DECODE, FRESH, SAVED, constructor
from test_startup_usb_first_state import (ALT, CALLBACK, DEFAULTS, DEST, DRIVER, LOG, RESULT,
                                          TABLE, gate, sample, slots, start, until, wake, watch,
                                          worker)
from test_startup_usb_gate_timer import PROGRAM, SWITCH, origin
from test_startup_usb_handoff_decode import DECODED
from test_startup_usb_natural_start import BEGIN27, READY, sample as read, writes
from test_startup_usb_priority_change import decode
from test_startup_usb_priority_post import NOTIFY, timer
from test_startup_usb_gate_ready import REARM
from test_usb_replay import bundle, run, v, verify_v33

FIRST = 0xfe310ec2
SIGNAL = 0xfe324212


def dispatch(r, cut, words):
    client, manager = start(r, cut)
    sample(r, words)
    pending = wake(r, manager)
    v.require(r.load(DRIVER+28) == 1 and not r.load(DRIVER), "alternate requested")
    until(r, RESULT+1, SWITCH, gate.post(r, 27)[0], origin(r), (PROGRAM, (15, 0), 0))
    v.require(r.load(worker.OUT) == 27 and r.load(worker.CURRENT) == worker.WORKER
              and r.load(worker.DONE) == worker.MANAGER and r.load(worker.Q) == worker.CLIENT,
              "27 delivered with both consumers waiting")
    waiting = r.cpu.context_save()
    r.cpu.context_restore(pending)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODED)
    r.code.append((BEGIN27, 0xfe49c6fa))
    until(r, DECODED+1, BEGIN27, (worker.FREE, (worker.OUT,), 0))
    return client, waiting


def complete(r, waiting, misses):
    if misses < 0:
        r.store(worker.PIN, 0)
        calls = []
    else:
        calls = [read(24, 0)]*misses+[read(24, READY), *writes()]
    until(r, BEGIN27+1, SWITCH, *calls)
    v.require(r.load(worker.CURRENT) == worker.MANAGER and r.load(worker.QUEUE) == worker.WORKER
              and not r.load(worker.DONE+8) and r.load(worker.Q) == worker.CLIENT, "27 complete")
    r.cpu.context_restore(waiting)
    r.code.extend([(FIRST, 0xfe310efa), (0xfe3244e8, 0xfe324536), (SIGNAL, 0xfe324248)])
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), FIRST, (REARM, (0, 0), 0))
    v.require(gate.state(r) == (1, 1, 2, 0) and not r.load(ALT)
              and not r.load(DRIVER), "selector one before provider")


def activate(r):
    batch = gate.open_post(r)
    until(r, FIRST+1, SIGNAL, (LOG, (49, 22), 0), (0xfe4c3f74, (0,), 0),
          (0xfe4c3fc4, (), 0), (LOG, (49, 1), 0))
    v.require(r.load(ALT) == 1 and r.load(TABLE) == 1 and r.load(worker.Q) == worker.CLIENT,
              "alternate state before callback")
    until(r, SIGNAL+1, STOP, (0xfe496ec2, (64, 1), 0), *batch[:4], batch[-1],
          NOTIFY, timer(76))
    gate.order(r, gate.MANAGER, gate.CLIENT)
    v.require(gate.state(r) == (1, 1, 2, 1) and r.load(DEST) == 2 and not r.load(DRIVER)
              and slots(r) == DEFAULTS, "alternate open")


def trial(r, cut, misses):
    client, waiting = dispatch(r, cut, (1,) if misses <= 0 else (0, 3, 1))
    events = []
    watch(r, events)
    complete(r, waiting, misses)
    activate(r)
    v.require(events == [(0xfe324504, ALT, 1), (CALLBACK-1, 1, 1)], "alternate only")
    # Park the manager without disturbing the driver receive queue.
    slot = worker.Q+44
    queue(r, slot, 4, 0x105500)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (HANDLE+2, 0x105600, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, BLOCK, SWITCH)
    v.require(r.load(slot) == worker.MANAGER and r.load(worker.QUEUE) == worker.WORKER,
              "manager and worker parked")
    decode(r, client)
    r.code.extend([(0xfe32417e, 0xfe3241ac), (0xfe4d315a, 0xfe4d3176),
                   (0xfe323f48, 0xfe323f4e)])
    until(r, DECODE+1, SAVED, *constructor(r)[:4])
    v.require(tuple(r.load(p) for p in (ALT+32, ALT+36, 0xa858, 0xa85c)) == CALLBACKS
              and slots(r) == DEFAULTS and r.load(FRESH+64) == 64, "only alternate installed")
    return r.load(TABLE), r.load(FRESH+64)


if __name__ == "__main__":
    run("v1220", worker.exercise, [], "64 driver wake comparisons before alternate selection")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for cut in range(4):
        for misses in (-1, 0, 1, 4, 31):
            print("PASS: alternate", cut, misses, *trial(Replay(rom), cut, misses))
