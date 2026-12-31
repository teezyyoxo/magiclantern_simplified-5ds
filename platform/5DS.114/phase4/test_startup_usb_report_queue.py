# SPDX-License-Identifier: GPL-2.0-or-later
"""V401–410. Post the USB diagnostic through the property task's DryOS queue."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP
from test_services import REGS, Replay, STACK, STOP
from test_startup_queue import NATIVE
from test_startup_traffic import START, PM_ENTRY
from test_startup_usb_bulk_recovery import STAGES, RX_LIMIT
from test_startup_usb_controller_bus import READY
from test_startup_usb_controller_poll import LIMIT, idle_call
from test_startup_usb_controller_recovery import (CURRENT, ERROR_KEY, FLAG, HANDLER, IDLE, LOG,
                                                  MANAGER, PACKET, PRIVATE, PROPERTY, REPORT,
                                                  STAGE, SWITCH, WORKER, service, stalled, suspended,
                                                  until)
from test_usb_replay import bundle, run, v, verify_v33

THREAD, TASK, SLOT, RING = 0x10c000, 0x10c200, 0x10c300, 0x10d000
MAIL, HANDLE, CAPACITY = 0x1010b0, 0x2000a, 512
ALLOC, COPY, NEW, DROP = 0xfe3f4510, 0xfe3f4528, 0x10ea, 0x1284


def copy(r):
    def move(dest, src, size):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, size)))
        return dest
    return move


def words(r, ptr, count=4):
    return tuple(r.load(ptr+4*i) for i in range(count))


def setup(r, count=0):
    r.code.extend([*START, *NATIVE, (STAGE, STAGE+4)])
    r.store(0x46bc, 5)
    r.cpu.mem_write(MAIL, bytes(44))
    for ptr, size in ((THREAD, 256), (TASK, 48), (SLOT, 64), (RING, 4*CAPACITY)):
        r.cpu.mem_write(ptr, bytes(size))
    r.store(MAIL+16, CAPACITY+(count << 16))
    r.store(MAIL+20, RING)
    r.store(MAIL+24, count % CAPACITY)
    r.store(MAIL+36, 0x10000)
    r.store(TASK, r.load(r.load(0x26f8)))
    r.store(TASK+8, 1)
    r.store(TASK+16, HANDLE)
    r.store(TASK+20, PM_ENTRY)
    r.store(THREAD+8, 20)
    r.store(THREAD+48, THREAD)
    r.cpu.mem_write(THREAD+60, bytes([128, 1]))


def report(r, count=0):
    v.require(r.load(CURRENT) == MANAGER and r.cpu.reg_read(REGS[2]) == 0x20c, "USB diagnostic")
    setup(r, count)
    caller = r.cpu.context_save()
    r.code.extend([(0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa), *HANDLER,
                   (0xfe465a94, 0xfe465ab8), (0xfe465b5a, 0xfe465b5e)])
    r.store(0x5c78, 0)
    r.store(FLAG, 0)
    r.store(0x511c, PROPERTY)
    r.store(PROPERTY+4, TASK)
    until(r, 0xfe0efa07, 0xfe0efa0c)
    v.require(r.load(0x5c78) == 0xfe0eef6b, "handler registration")
    r.cpu.context_restore(caller)
    r.store(0x467c, MANAGER)
    r.store(0x46b0, 1)
    r.store(MANAGER+64, 1)

    def name(task, dest):
        r.store(dest, r.load(0xfe741e48))
        return 0

    calls = [(0xfe3f4438, (2, None), name), (0xfe465788, (), 0), *[(LOG, (139, 6), 0)]*3,
             (ALLOC, (16,), PACKET), (COPY, (PACKET+12, None, 4), copy(r)),
             (NEW, (16,), SLOT)]
    tail = [(0xfe52ba7a, (None,), 0), (0xfe595676, (None, None), 0), (LOG, (139, 6), 0),
            (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0)]
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls+tail)]
    until(r, REPORT+1, 0x262e, *calls)
    if count == CAPACITY:
        v.require(r.cpu.reg_read(REGS[0]) == 13 and not r.load(RING), "full queue")
        until(r, 0x262f, REPORT, (DROP, (SLOT,), 0))
        v.require(r.cpu.reg_read(REGS[2]) == 0x38 and r.load(FLAG) == 1, "second diagnostic")
        until(r, REPORT+1, SWITCH)
    else:
        v.require(not r.cpu.reg_read(REGS[0]) and r.load(RING+4*count) == SLOT
                  and r.load(MAIL+24) == (count+1) % CAPACITY, "accepted envelope")
        until(r, 0x262f, SWITCH, *tail)
    v.require(r.load(MAIL+16) == CAPACITY+(min(count+1, CAPACITY) << 16), "queue count")
    v.require(suspended(r, MANAGER) and r.load(CURRENT) == IDLE and r.load(FLAG) == 1
              and words(r, PACKET) == (1, ERROR_KEY, 4, 29)
              and words(r, SLOT) == (PROPERTY, 6, PACKET, 16), "report contents")


def select(r, when, alarm):
    r.store(CURRENT+4, 1)
    idle_call(r, READY, 0, THREAD, 0, 0)
    r.store(CURRENT+4, 0)
    service(r, when, THREAD, alarm)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-24576)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], TASK)
    until(r, 0x24db, PM_ENTRY-1, (DROP, (SLOT,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == words(r, SLOT)
              and r.load(MAIL+16) == CAPACITY and r.load(CURRENT) == THREAD
              and suspended(r, MANAGER) and r.load(PRIVATE) == WORKER, "worker delivery")


def trial(r, stage, count=0):
    stalled(r, stage)
    report(r, count)
    if not count:
        select(r, LIMIT+1, RX_LIMIT if stage == "receive" else None)
    # Synthetic backlog is never dispatched.


def exercise(r):
    trial(r, "header")


def sweep(rom):
    for stage in STAGES:
        for count in (0, CAPACITY-1, CAPACITY):
            trial(Replay(rom), stage, count)
            print("PASS: property queue", stage, count,
                  "second report" if count == CAPACITY else "buffered" if count else "delivered")


if __name__ == "__main__":
    run("v410", exercise, [], "64 suspended USB managers with native property queue delivery")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
