# SPDX-License-Identifier: GPL-2.0-or-later
"""V491–500. Compare power sequencing with recovery of the suspended USB manager."""
from pathlib import Path
import sys

from test_clock import make_ring
from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_abort_receive import PROFILES, inbound
from test_startup_usb_abort_schedule import (ABORT, CHANNEL, LOG, MASK, MEDIA, PROPERTY, QUEUE,
                                             SEQUENCE, STAGES, TIMEOUT, TIMER, UC_ARM_REG_LR,
                                             UC_ARM_REG_SP, prepare, serial, start, unchanged, until)
from test_startup_usb_bulk_cancel import ACTIVE, FREE, NODE, TICK, TIMER as BASE
from test_startup_usb_bulk_recovery import (CURRENT, DMA, DONE, HEAD, IDLE, LINE, MANAGER, PRIVATE,
                                            RX_LIMIT, WORKER, finish, recover, service, suspended)
from test_startup_usb_report_queue import (ALLOC, COPY, NEW, READY, SWITCH, copy, idle_call, words)
from test_startup_usb_report_wake import schedule
from test_usb_replay import bundle, run, v, verify_v33

POWER_TASK, RING, CHANGE, ENVELOPE = 0x114000, 0x114100, 0x114200, 0x114300
STATE = SEQUENCE+28
ENTRY = 0xfe0fce89
SEND = 0xfe3f4490
LABEL = (LOG, (0, 2), 0)
TAKEN = (LOG, (0, 3), 0)
IGNORED = (LOG, (0, 22), 0)


def call(r, fn, args, *steps):
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-45056)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, args):
        r.cpu.reg_write(reg, arg)
    until(r, fn, STOP, *steps)
    return r.cpu.reg_read(REGS[0])


def arm(r, alarm):
    # Replay the exact timer request from the power subscriber on a separate
    # relative timer list and supply the queue storage and task creation result.
    r.code.extend([(0xfe46d806, 0xfe46d946), (0xfe46d97e, 0xfe46da40),
                   (0xfe324faa, 0xfe325014), (TIMEOUT-1, 0xfe0f2aa6),
                   (0xfe0fcff6, 0xfe0fd098), (ENTRY-1, 0xfe0fcf2c),
                   (0xfe0f30f6, 0xfe0f31a8), (SEND, SEND+4)])
    r.cpu.mem_write(BASE, bytes(0x94))
    r.store(BASE+4, 37)
    make_ring(r, FREE, NODE, NODE+64)
    make_ring(r, ACTIVE)
    v.require(call(r, TIMER+1, (400, TIMEOUT, TIMEOUT, 0)) == 74
              and r.load(ACTIVE+4) == NODE and words(r, NODE+20, 2) == (410, TIMEOUT),
              "power timer interval")
    r.store(0x46bc, 6)
    r.cpu.mem_write(QUEUE, bytes(44))
    r.store(QUEUE+16, 10)
    r.store(QUEUE+20, RING)
    r.store(QUEUE+36, 0x10000)
    r.cpu.mem_write(POWER_TASK, bytes(128))
    r.store(POWER_TASK+8, 17)
    r.store(POWER_TASK+48, POWER_TASK)
    r.cpu.mem_write(POWER_TASK+60, bytes([128, 1]))
    r.store(CURRENT+4, 1)
    idle_call(r, READY, 0, POWER_TASK, 0, 0)
    r.store(CURRENT+4, 0)
    service(r, 15003, POWER_TASK, alarm)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-49152)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], SEQUENCE)
    until(r, ENTRY, SWITCH)
    v.require(r.load(CURRENT) == IDLE and r.load(QUEUE) == POWER_TASK
              and r.load(SEQUENCE+12) == CHANNEL and r.load(STATE+4) == 128, "power task parked")
    return r.cpu.context_save()


def trigger(r, timer, mask, active=True):
    r.store(CURRENT+4, 1)
    steps = [LABEL, TAKEN if active else IGNORED]
    if timer:
        call(r, TICK, (409000000,))
        v.require(r.load(ACTIVE+4) == NODE, "timer still pending")
        call(r, TICK, (1000000,), *steps, (0xfe3f3e0c, (140, 22, None, mask), 0))
        v.require(r.load(ACTIVE+4) == ACTIVE, "timer consumed")
    else:
        v.require(call(r, MEDIA, (mask,), *steps) == (0 if active else 3), "media result")
    r.store(CURRENT+4, 0)
    unchanged(r)


def advance(r, frame, at, alarm):
    service(r, at, POWER_TASK, alarm)
    r.cpu.context_restore(frame)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SWITCH, (LOG, (0, 5, None, None, 0), 0),
          (LOG, (140, 3, None, 128), 0), (0xfe12b30c, (MEDIA, 0x8000, 1), 0))
    v.require(words(r, STATE, 2) == (1, 0x8000) and r.load(MASK) == 0x8000
              and r.load(QUEUE) == POWER_TASK, "second power stage")
    unchanged(r)
    return r.cpu.context_save()


def final_stage(r, frame, at, alarm):
    service(r, at, POWER_TASK, alarm)
    r.cpu.context_restore(frame)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), 0xfe0f3124, (LOG, (0, 5, None, None, 1), 0),
          (LOG, (140, 3, None, 0x8000), 0), (ALLOC, (16,), CHANGE),
          (COPY, (CHANGE+12, None, 4), copy(r)), (NEW, (16,), ENVELOPE))
    v.require(words(r, CHANGE) == (1, 0x80020001, 4, 0)
              and words(r, ENVELOPE) == (PROPERTY, 6, CHANGE, 16)
              and r.load(PROPERTY+28) == ABORT and suspended(r, MANAGER)
              and r.load(PRIVATE) == WORKER and not r.load(DONE+8),
              "power property sent while setup remains suspended")


def power(r, stage, order):
    _, worker, alarm = prepare(r, stage)
    start(r, worker, alarm, 0, True)
    # Supply the actual sequence pointer to the menu fixture’s callback observer.
    r.seq = SEQUENCE
    frame = arm(r, alarm)
    timer_first = order in ("timer", "second")
    trigger(r, timer_first, 128)
    v.require(words(r, STATE, 2) == (0, 0) and not r.load(QUEUE), "stage zero wake")
    if order == "same":
        trigger(r, True, 128, False)
        v.require(words(r, STATE, 2) == (0, 0) and r.load(QUEUE+16) == 10, "no duplicate")
    at = 15004 if order == "media" else 15412
    frame = advance(r, frame, at, alarm)
    if timer_first:
        trigger(r, False, 128, False)
    if order in ("timer", "same"):
        service(r, 16000, IDLE, alarm)
        unchanged(r)
        v.require(words(r, STATE, 2) == (1, 0x8000) and r.load(QUEUE) == POWER_TASK,
                  "independent second completion still needed")
        return
    trigger(r, order == "media", 0x8000)
    final_stage(r, frame, 15413, alarm)


def integrated(r, stage, name):
    # The property worker starts before the manager deadline, while the
    # fourteenth controller wait still has its own later deadline.
    def expire(replay, frames, due):
        previous = replay.code[:]
        _, worker = schedule(replay, frames, due, 20)
        serial(replay, "complete")
        inbound(replay, worker, name, due, 79)
        v.require(replay.load(LINE) == DMA and replay.load(HEAD) == DMA+40
                  and suspended(replay, MANAGER), "candidate left both deadlines distinct")
        replay.code = previous
        return RX_LIMIT if stage == "receive" else None

    frames, now, outer = recover(r, stage, [None]*14+[17], on_timeout=expire)
    v.require(now == (15161 if stage == "receive" else 15163)
              and outer == (RX_LIMIT if stage == "receive" else None), "late USB callback")
    # V400 checks suspension through 300 seconds, then explicitly selects
    # the manager for a positive control. Stop before restoring its frame.
    finish(r, frames, now, True)
    v.require(r.load(CURRENT) == MANAGER and r.load(DONE+8) == 1, "explicit selection only")


def exercise(r):
    power(r, "header", "media")
    if hasattr(r, "callbacks"):
        v.require(r.callbacks[-1][:2] == (MEDIA-1, 128), "observed media callback mask")


def sweep(rom):
    for stage in STAGES:
        for order in ("media", "timer", "same", "second"):
            r = Replay(rom)
            power(r, stage, order)
            print("PASS: power", stage, order, "stage", r.load(STATE), "USB suspended")
        for name in PROFILES:
            integrated(Replay(rom), stage, name)
            print("PASS: restart", stage, name, "selected only by explicit resume")


if __name__ == "__main__":
    run("v500", exercise, [], "64 power timers advancing the second stage with USB still suspended")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
