# SPDX-License-Identifier: GPL-2.0-or-later
"""V541–550. Combine the power and property paths with a late USB controller restart."""
from pathlib import Path
import sys

import test_startup_usb_bulk_recovery as bulk
from test_services import STOP
from test_startup_usb_abort_schedule import owners, serial, start
from test_startup_usb_abort_review import (CHANNEL, POWER_TASK, SEQUENCE, UC_ARM_REG_LR, arm, call,
                                           final_stage, service)
from test_startup_usb_power_gui import enqueue, forward, route
from test_startup_usb_power_inline import ACTIVE, LABEL, NODE, TAKEN, TICK, interrupt, post
from test_startup_usb_power_release import (CURRENT, EMPTY_KEY, IPC, LOG, MANAGER, PROPERTY, REGS,
                                            RX, STAGES, SWITCH, Replay, drain, pause, send,
                                            suspended, tail, until)
from test_startup_usb_power_request import FREE, install
from test_startup_usb_report_wake import schedule
from test_usb_replay import bundle, run, v, verify_v33

WAIT, GIVE, TRACE = 0x8000700c, 0x80007004, 0x8000702c
TX, BELL = 0xd0034014, 0xd40100a8
PROFILES = ("complete", "timeout", "pending", "missing")


def transmit(r):
    # Reuse the local register mapping already present for the controller.
    # Initialize the V13 channel fixture only inside the emulator.
    for page in (TX & ~4095, BELL & ~4095):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend((0x80000000+a, 0x80000000+b) for a, b in (
        (0x6360, 0x63ce), (0x66c8, 0x680a), (0x6252, 0x6310), (0x88ca, 0x8908),
        (0x864c, 0x8680), (0x68b0, 0x68f6)))
    for a, value in ((0xb058, 0x100), (0xb050, BELL), (TX+12, 16), (0xaf4c, 0x150),
                     (0xaf50, 0x152), (0xaf60, r.load(0x800040e8)), (0xaf8c, 0x100),
                     (0xaf78, 1)):
        r.store(a, value)
    r.code.extend([(IPC, IPC+4), (0x8000351e, 0x80003572), (0x80004270, 0x80004290)])
    until(r, IPC, WAIT, (TRACE, (0x40, 1), 0), (TRACE, (0x3f, 1), 0),
          (TRACE, (0x3e, 1, None, 0x180f), 0), (0x80006fdc, (0x3e,), 0))
    v.require(tuple(r.cpu.reg_read(i) for i in REGS[:2]) == (0x150, 30000), "channel wait")
    until(r, WAIT, 0x800062e6, (WAIT, (0x150, 30000), 0),
          (TRACE, (0x3e, 1, None, 0x0100180f), 0), (TRACE, (0x3e, 1, None, 0x0100180f), 0))
    until(r, 0x800062e7, WAIT)
    v.require(tuple(r.cpu.reg_read(i) for i in REGS[:2]) == (0x152, 30000)
              and r.load(TX) == 0x0100180f and r.load(BELL) == 0x100, "processor command")
    return r.cpu.context_save()


def during(r, frames, due, profile, saved):
    _, worker = schedule(r, frames, due, 20)
    serial(r, "complete")
    owners(r)
    install(r)
    receiver = start(r, worker, due, 0, True)
    r.seq = SEQUENCE
    frame = arm(r, due)
    frame = enqueue(r, frame, due, "gui")
    forward(r)
    route(r, profile != "missing")
    if profile == "missing":
        saved.append(frame)
        return
    final_stage(r, frame, 15005, due)
    tail(r, "normal")
    saved.append(transmit(r))
    pause(r)
    drain(r, receiver)
    send(r)


def release_usb(r, frames, now):
    # V400 accepted receive path, stopping before long idle checks so the
    # power alarm and the processor completion can be delivered separately.
    _, _, worker, calls = frames
    inbound = calls[0][0] == bulk.IN
    v.require(r.load(r.load(bulk.BLOCK+24)) == 1 and not r.load(bulk.PRIVATE)
              and suspended(r, MANAGER) and r.load(bulk.HELD), "late USB callback")
    bulk.park_dma(r)
    r.cpu.context_restore(worker)
    pc = 0xfe3def80 if inbound else 0xfe3df0a4
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), pc, *([(bulk.REARM, (0, 0), 0)] if inbound else []))
    v.require(not r.cpu.reg_read(REGS[0]) and not r.load(bulk.HEAD), "transfer wait returned")
    after = 0xfe49cbdc if inbound else 0xfe49c9ee
    until(r, pc+1, after, (bulk.DELETE, (bulk.TOKEN,), 0))
    v.require(r.cpu.reg_read(REGS[0]) == 1, "transfer caller failure")
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in (bulk.BULK, bulk.IN))]
    if inbound:
        # Supply accepted response bytes separately from the transfer failure.
        _, args, supply = calls[0]
        supply(*args)
    i = next(j for j, (p, _, _) in enumerate(calls) if p == bulk.SLEEP)
    bulk.advance(r, after+1, SWITCH, [*calls[1:i], bulk.origin(r, now),
                                     (bulk.PROGRAM, bulk.stamp(now+20), 0)])
    saved = r.cpu.context_save()
    service(r, now+20, bulk.WORKER)
    r.cpu.context_restore(saved)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), bulk.SEND, *calls[i+1:-1])
    until(r, bulk.SEND+1, SWITCH)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(bulk.QUEUE) == bulk.WORKER,
              "USB worker parked")
    check_usb(r)


def check_usb(r):
    v.require(suspended(r, MANAGER) and r.load(bulk.DONE+8) == 1 and not r.load(bulk.HELD)
              and r.load(bulk.Q) == bulk.CLIENT and r.load(bulk.LOCK+8) == 1
              and not r.load(bulk.HEAD) and bulk.state(r) == (0, 0, 0, 0), "USB remains closed")


def outcome(r, power, profile):
    if profile == "missing":
        # Neither GUI nor controller has completed the second stage.
        r.store(CURRENT+4, 1)
        call(r, TICK, (409000000,))
        v.require(r.load(ACTIVE+4) == NODE, "power timer pending")
        call(r, TICK, (1000000,), LABEL, TAKEN, (0xfe3f3e0c, (140, 22, None, 0x8000), 0))
        r.store(CURRENT+4, 0)
        service(r, 15412, POWER_TASK)
        r.cpu.context_restore(power)
        post(r, r.cpu.reg_read(UC_ARM_REG_LR))
        check_usb(r)
        return
    v.require(r.load(PROPERTY+28) == EMPTY_KEY and r.load(RX+16) == 3
              and r.load(TX) == 0x0100180f, "both serial messages retired")
    interrupt(r, 0x8000)
    service(r, 15412, bulk.IDLE)
    check_usb(r)
    if profile == "pending":
        return
    # Model the semaphore boundary. Use the parked task's isolated queue
    # to reschedule it and resume the saved frame at the semaphore service.
    success = profile == "complete"
    r.store(CURRENT+4, 1)
    if success:
        call(r, 0x8000864d, (), (TRACE, (0x3f, 1), 0), (TRACE, (0x3e, 1), 0),
             (GIVE, (0x152,), 0))
    v.require(call(r, 0xfe3f4490, (CHANNEL, 0, 0, 0)) == 0, "release controlled wait")
    r.store(CURRENT+4, 0)
    service(r, 15413 if success else 45005, POWER_TASK)
    r.cpu.context_restore(power)
    if success:
        until(r, WAIT, STOP, (WAIT, (0x152, 30000), 0), (GIVE, (0x150,), 0),
              (0x80006d06, (0x3e,), 0), (LOG, (0, 5), 0), (0xfe3f4468, (CHANNEL,), 0),
              (FREE, (SEQUENCE,), 0))
        check_usb(r)
        # The worker has returned. Park its test task explicitly to allow
        # idle observations without modeling the OS task exit trampoline.
        table = r.load(0x467c)
        r.store(0x467c, POWER_TASK)
        r.store(POWER_TASK+64, 1)
        until(r, 0xfe0ef02f, SWITCH)
        r.store(0x467c, table)
        v.require(suspended(r, POWER_TASK) and r.load(CURRENT) == bulk.IDLE,
                  "finished task removed from ready set")
        # V350 checks the manager at 120, 180 and 300 simulated seconds,
        # then explicitly resumes it as a positive control.
        bulk.compare(r, MANAGER)
        v.require(r.load(CURRENT) == MANAGER and r.load(bulk.DONE+8) == 1,
                  "explicit resume selects manager without consuming signal")
        return
    else:
        until(r, WAIT, 0x80007024, (WAIT, (0x152, 30000), 9), (TRACE, (0x3e, 6), 0))
        v.require(r.cpu.reg_read(REGS[2]) == 0x24c, "local IPC assertion")
    check_usb(r)


def trial(r, stage, profile):
    saved = []

    def expire(replay, frames, due):
        previous = replay.code[:]
        during(replay, frames, due, profile, saved)
        saved.extend((replay.code, replay.load(0x46bc)))
        replay.code = previous
        return bulk.RX_LIMIT if stage == "receive" else None

    frames, now, outer = bulk.recover(r, stage, [None]*14+[17], on_timeout=expire)
    v.require(now == (15161 if stage == "receive" else 15163)
              and outer == (bulk.RX_LIMIT if stage == "receive" else None), "late controller reply")
    release_usb(r, frames, now)
    power, r.code, count = saved
    # V400 reinstates its original queue table limit. Restore the expanded
    # count for the power, GUI and controller queues on return.
    v.require(count == 8 and r.load(0x46bc) == 4, "queue fixture sizes")
    r.store(0x46bc, count)
    outcome(r, power, profile)


def exercise(r):
    trial(r, "header", "complete")


def sweep(rom):
    for stage in STAGES:
        for profile in PROFILES:
            r = Replay(rom)
            trial(r, stage, profile)
            print("PASS: recovery", stage, profile, "USB suspended until explicit resume"
                  if profile == "complete" else "USB suspended at observation")


if __name__ == "__main__":
    run("v550", exercise, [], "64 completed processor transfers with USB suspended until explicit resume")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
