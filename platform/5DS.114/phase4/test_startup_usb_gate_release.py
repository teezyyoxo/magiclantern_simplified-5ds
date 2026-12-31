# SPDX-License-Identifier: GPL-2.0-or-later
"""V249. Route the deadline-first return into the registered diagnostic."""
from test_startup_report import ERROR_KEY, HANDLER, LOG, PM_TASK, STAGE
from test_startup_usb_gate_replay import (CURRENT, DONE, LOCK, MANAGER, REPORT, WORKER,
                                          late, segment, state)
from test_startup_usb_gate_queue import CLIENT, Q, QUEUE, SWITCH
from test_startup_usb_priority_ties import IDLE, READY
from test_startup_usb_gate_timer import REGS, STACK, STOP, UC_ARM_REG_LR, UC_ARM_REG_SP
from test_usb_replay import run, v

PACKET = 0x105400
FLAG = 0x4548
PROPERTY = PACKET+64


def idle_call(r, entry, *args):
    # Keep the blocked driver's stack intact.
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, args):
        r.cpu.reg_write(reg, arg)
    segment(r, entry, STOP, [])


def suspend(r):
    client, worker = late(r)
    manager = r.cpu.context_save()
    r.store(IDLE+8, 31)
    r.store(IDLE+48, IDLE)
    idle_call(r, READY, 0, IDLE, 0, 0)
    r.code.extend([(0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa), *HANDLER])
    r.store(0x5c78, 0)
    r.store(FLAG, 0)
    r.store(0x511c, PROPERTY)
    r.store(PROPERTY+4, PM_TASK)
    r.code.extend([(0xfe465a94, 0xfe465ab8), (0xfe465b5a, 0xfe465b5e)])
    r.cpu.ctl_remove_cache(0xfe0efa0c, 0xfe0efa14)
    segment(r, 0xfe0efa07, 0xfe0efa0c, [])
    v.require(r.load(0x5c78) == 0xfe0eef6b, "handler registration")
    r.cpu.context_restore(manager)
    r.store(0x467c, MANAGER)
    r.store(0x46b0, 1)
    r.store(MANAGER+64, 1)

    def name(task, dest):
        r.store(dest, r.load(0xfe741e48))
        return 0

    def copy(dest, src, size):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, size)))
        return dest

    calls = [(0xfe3f4438, (2, None), name), (0xfe465788, (), 0), *[(LOG, (139, 6), 0)]*3,
             (0xfe3f4510, (16,), PACKET), (0xfe3f4528, (PACKET+12, None, 4), copy),
             (STAGE, (PM_TASK, PROPERTY, 6, PACKET, 16), 0), (0xfe52ba7a, (None,), 0),
             (0xfe595676, (None, None), 0), (LOG, (139, 6), 0),
             (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0)]
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls)]
    segment(r, REPORT+1, SWITCH, calls)
    v.require(r.load(CURRENT) == IDLE and r.cpu.mem_read(MANAGER+73, 1)[0] == 2
              and r.load(FLAG) == 1 and [r.load(PACKET+i) for i in range(0, 16, 4)]
              == [1, ERROR_KEY, 4, 29], "manager suspended")
    v.require(r.load(QUEUE) == WORKER and r.load(Q) == CLIENT and r.load(DONE+8) == 1
              and r.load(LOCK+8) == 1 and state(r) == (0, 0, 0, 0), "late signal retained")
    return client, worker, r.cpu.context_save()


def exercise(r):
    suspend(r)


if __name__ == "__main__":
    run("v249", exercise, [], "64 registered diagnostics suspending the manager with both USB tasks waiting")
