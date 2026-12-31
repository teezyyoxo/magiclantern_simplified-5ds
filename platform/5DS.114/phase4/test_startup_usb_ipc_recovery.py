# SPDX-License-Identifier: GPL-2.0-or-later
"""V591–600. Keep the processor wait live across USB release and test the reboot request."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R5
import test_startup_usb_bulk_recovery as bulk
from test_services import STACK, STOP
from test_startup_reset import REBOOT
from test_startup_usb_power_recovery import (CURRENT, LOG, MANAGER, POWER_TASK, REGS, RX,
                                              SEQUENCE, STAGES, SWITCH, Replay, UC_ARM_REG_LR,
                                              arm, call, check_usb, drain, enqueue, final_stage,
                                              forward, install, interrupt, owners, route, schedule,
                                              send, serial, service, start, suspended, tail, until)
from test_startup_usb_power_release import BUSY, END, GO, IN, LEVEL, MREQ, OUT, SIO3, START, port
from test_startup_usb_power_request import (ALLOC, CAPACITY, COPY, DROP, FREE, GATE, INDEX, MAIL,
                                            PM_ENTRY, PROPERTY, RETURN, SIGNAL, THREAD, TX_TABLE,
                                            UC_ARM_REG_SP, copy, words)
from test_startup_usb_power_inline import NEW
from test_startup_usb_ipc_wait import (BEFORE, FINISH, AFTER, ACK, OWNER, complete, expire, resume,
                                       semaphore, transmit)
from test_startup_usb_ipc_assert import ASSERT, DECISION, FLAG, HANDLER as DIAGNOSTIC
from test_startup_usb_ipc_late import stalled
from test_usb_replay import bundle, run, v, verify_v33

DUE = 45005
KEY, ROW = 0x80010003, 0xfe9fc5a4
RECORD, HANDLER, PACKET, SLOT, BUFFER = (0x115900+i*128 for i in range(5))
PROFILES = ("success", "silent", "late", "reboot", "closed")


def reboot_owner(r):
    saved = r.cpu.context_save()
    r.code.extend([(0xfe2df99c, 0xfe2df9bc), (0xfe2de286, 0xfe2de29e), (REBOOT, REBOOT+28)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-57344)
    r.cpu.reg_write(UC_ARM_REG_R5, 0xa33c)
    until(r, 0xfe2df99d, 0xfe2df9bc, (ALLOC, (36,), RECORD),
          (COPY, (RECORD+4, ROW+12, 4), copy(r)), (ALLOC, (24,), HANDLER))
    v.require(words(r, ROW) == (4, 7, KEY, 0) and r.load(RECORD) == KEY
              and r.load(INDEX+96) == r.load(RECORD+24) == HANDLER
              and words(r, HANDLER+12, 2) == (0xfe2de287, ROW), "registered reboot route")
    r.cpu.context_restore(saved)


def overlap(r, frames, due, saved):
    _, worker = schedule(r, frames, due, 20)
    serial(r, "complete")
    owners(r)
    install(r)
    reboot_owner(r)
    receiver = start(r, worker, due, 0, True)
    r.seq = SEQUENCE
    frame = enqueue(r, arm(r, due), due, "gui")
    forward(r)
    route(r)
    final_stage(r, frame, 15005, due)
    tail(r, "normal")
    entry = transmit(r, 0)
    until(r, BEFORE+1, SWITCH, bulk.origin(r, 15005))
    v.require(r.load(CURRENT) == THREAD and r.load(semaphore(r, ACK)) == POWER_TASK
              and words(r, POWER_TASK+52, 2) == bulk.stamp(DUE)
              and r.load(bulk.HEAD) == bulk.DMA+40, "controller scheduled before processor")
    power = r.cpu.context_save()
    drain(r, receiver)
    worker = r.cpu.context_save()
    send(r)
    saved.extend((entry, power, worker, r.code, r.load(0x46bc)))


def release_usb(r, frames, now):
    # Repeat V550's accepted receive path with a real pending processor
    # deadline. It must survive each cancellation and rearm in the USB worker.
    _, _, worker, calls = frames
    inbound = calls[0][0] == bulk.IN
    v.require(r.load(r.load(bulk.BLOCK+24)) == 1 and not r.load(bulk.PRIVATE)
              and suspended(r, MANAGER) and r.load(bulk.HELD), "late USB callback")
    bulk.park_dma(r)
    r.cpu.context_restore(worker)
    pc = 0xfe3def80 if inbound else 0xfe3df0a4
    # The pending processor timer is earlier than the receive timeout.
    # Removing the later receive timer leaves the programmed head intact.
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), pc)
    v.require(not r.cpu.reg_read(REGS[0]) and r.load(bulk.HEAD) == POWER_TASK+40,
              "only processor deadline remains")
    after = 0xfe49cbdc if inbound else 0xfe49c9ee
    until(r, pc+1, after, (bulk.DELETE, (bulk.TOKEN,), 0))
    v.require(r.cpu.reg_read(REGS[0]) == 1, "USB transfer caller failure")
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in (bulk.BULK, bulk.IN))]
    if inbound:
        _, args, supply = calls[0]
        supply(*args)
    i = next(j for j, (p, _, _) in enumerate(calls) if p == bulk.SLEEP)
    bulk.advance(r, after+1, SWITCH, [*calls[1:i], bulk.origin(r, now),
                                     (bulk.PROGRAM, bulk.stamp(now+20), 0)])
    saved = r.cpu.context_save()
    service(r, now+20, bulk.WORKER, DUE)
    r.cpu.context_restore(saved)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), bulk.SEND, *calls[i+1:-1])
    until(r, bulk.SEND+1, SWITCH)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(bulk.QUEUE) == bulk.WORKER
              and r.load(bulk.HEAD) == POWER_TASK+40 and r.load(bulk.HEAD+4) == POWER_TASK+40
              and r.load(bulk.DONE+8) == 1 and not r.load(bulk.HELD) and suspended(r, MANAGER),
              "only power worker timed")


def request_reboot(r, worker, opened):
    # Independent caller control on an isolated stack. Give the waiting
    # property task a turn only after the complete request has been posted.
    v.require(r.load(MAIL) == THREAD and r.load(RX+12) == 3, "reboot preconditions")
    # Supply two empty slots as in the earlier serial fixture. Both heap
    # configurations must begin with the same initialized queue storage.
    r.cpu.mem_write(BUFFER, bytes(64))
    r.store(TX_TABLE+12, BUFFER)
    r.store(TX_TABLE+16, BUFFER+32)
    r.store(GATE, int(opened))
    r.store(CURRENT+4, 1)
    call(r, REBOOT+1, (), (LOG, (131, 3), 0), (ALLOC, (16,), PACKET),
         (COPY, (PACKET+12, None, 4), copy(r)), (NEW, (16,), SLOT))
    r.store(CURRENT+4, 0)
    v.require(words(r, SLOT) == (PROPERTY, 6, PACKET, 16)
              and words(r, PACKET) == (1, KEY, 4, 0) and not r.load(MAIL)
              and r.load(MAIL+16) == CAPACITY, "independent request delivered")
    service(r, DUE+2, THREAD)
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), PM_ENTRY-1, (DROP, (SLOT,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == words(r, SLOT), "reboot dispatch")
    steps = [(COPY, (None, None, 1), copy(r))]
    if opened:
        steps.append((COPY, (BUFFER+5, None, 4), copy(r)))
    until(r, PM_ENTRY, RETURN, *steps, (FREE, (PACKET,), 0))
    until(r, RETURN+1, SWITCH)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(MAIL) == THREAD
              and r.load(RX+12) == 3+opened, "property worker returned")
    if not opened:
        v.require(not r.load(BUFFER) and r.load(SIGNAL) == 0xd0002, "closed route")
        return
    v.require(bytes(r.cpu.mem_read(BUFFER+2, 9)) == bytes((1, 6, 6, 4, 4, 7, 0, 0, 0)),
              "group four reboot frame")
    r.store(LEVEL, 0)
    r.store(GO, 0)
    r.store(IN, 0)
    writes = port(r, MREQ, START)
    for i, value in enumerate((0x0604, 0x0407, 0)):
        v.require(writes == [(OUT, value), (GO, 1)], "reboot output")
        r.store(GO, 0)
        writes = port(r, SIO3, *([END] if i == 2 else []))
        v.require(writes[0] == (BUSY, 0), "serial clock")
        writes = writes[1:]
    v.require(not writes and r.load(RX+16) == 4 and r.load(SIGNAL) == 0xd0002,
              "local reboot frame retired")


def suspend_task(r, entry):
    table = r.load(0x467c)
    r.store(0x467c, POWER_TASK)
    r.store(POWER_TASK+64, 1)
    until(r, entry, SWITCH)
    r.store(0x467c, table)
    v.require(suspended(r, POWER_TASK) and r.load(CURRENT) == bulk.IDLE, "sender parked")


def trial(r, stage, profile):
    saved = []

    def deadline(replay, frames, due):
        previous = replay.code[:]
        overlap(replay, frames, due, saved)
        replay.code = previous
        return DUE

    frames, now, outer = bulk.recover(r, stage, [None]*14+[17], on_timeout=deadline)
    v.require(outer == DUE and now == (15161 if stage == "receive" else 15163),
              "controller returned with processor pending")
    release_usb(r, frames, now)
    entry, power, worker, r.code, count = saved
    v.require(count == 8 and r.load(0x46bc) == 4, "restore additional queues")
    r.store(0x46bc, count)
    interrupt(r, 0x8000)
    service(r, 15412, bulk.IDLE, DUE)
    if profile == "success":
        complete(r, entry)
        service(r, 15413, POWER_TASK, DUE)
        resume(r, power, True)
        until(r, AFTER+1, STOP, *FINISH)
        check_usb(r)
        # As in V550 park the returned fixture task in lieu of its exit trampoline.
        suspend_task(r, 0xfe0ef02f)
        v.require(r.load(semaphore(r, OWNER)+8) == 1, "channel returned")
    else:
        service(r, DUE-1, bulk.IDLE, DUE)
        service(r, DUE, POWER_TASK)
        resume(r, power, False)
        expire(r)
        r.code.append((ASSERT, ASSERT+4))
        v.require(r.load(0x5c78) == DIAGNOSTIC+1 and r.load(FLAG) == 1, "original handler")
        until(r, ASSERT, DECISION)
        suspend_task(r, DECISION+1)
        stalled(r, 0)
        if profile != "silent":
            complete(r, entry)
            service(r, DUE+1, bulk.IDLE)
            stalled(r)
        if profile in ("reboot", "closed"):
            request_reboot(r, worker, profile == "reboot")
    for ms in (120000, 180000, 300000):
        service(r, ms, bulk.IDLE)
        check_usb(r)
        if profile != "success":
            stalled(r, int(profile != "silent"))


def exercise(r):
    trial(r, "header", "reboot")


def sweep(rom):
    for stage in STAGES:
        for profile in PROFILES:
            r = Replay(rom)
            trial(r, stage, profile)
            print("PASS: startup", stage, profile, "serial", r.load(RX+16),
                  "processor credit", r.load(semaphore(r, ACK)+8))


if __name__ == "__main__":
    run("v600", exercise, [], "64 paired suspensions with late interrupt and reboot request")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
