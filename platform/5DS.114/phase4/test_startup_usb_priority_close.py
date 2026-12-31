# SPDX-License-Identifier: GPL-2.0-or-later
"""V210. Run the two cold closes through the client ring and block the client."""
from test_startup_usb_client_gate import CLIENT as ENTRY, DECODE, LOOP, OWNER, RECORD, TRACE, copy
from test_startup_usb_priority_block import (BLOCK, BUFFER, CLIENT, CURRENT, HANDLE, MANAGER,
                                             POST, Q, Replay, STACK, SWITCH, UC_ARM_REG_SP,
                                             append, order, queues, segment)
from test_startup_usb_source_return import PACKET, setup_call, state
from test_usb_replay import run, v


def queued(r):
    setup_call(r)
    code = r.code.copy()
    queues(r)
    r.code.extend(code)
    r.store(OWNER+4, HANDLE)
    append(r, CLIENT)
    append(r, MANAGER)
    r.cpu.ctl_remove_cache(BLOCK, BLOCK+8)
    for address in (PACKET, PACKET+64):
        Replay.call(r, POST, (HANDLE, address), 0)
    v.require(r.load(Q+16) == 0x20010 and r.load(BUFFER) == PACKET
              and r.load(BUFFER+4) == PACKET+64, "two close pointers")
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    segment(r, ENTRY+1, LOOP, [])


def release(r, address):
    def free(pool, value):
        r.cpu.mem_write(value, bytes([0xa5])*36)
        return 0
    return [(0xfe3f44e8, (None, address, 36), copy(r)),
            (0xfe3261ce, (82, address), free), TRACE]


def asleep(r):
    queued(r)
    for i, address in enumerate((PACKET, PACKET+64)):
        segment(r, LOOP+1, DECODE, [TRACE, *release(r, address)])
        v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 3
                  and r.load(Q+16) == 16+((1-i)<<16), "close copied")
        segment(r, DECODE+1, LOOP, [])
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    segment(r, LOOP+1, SWITCH, [TRACE])
    v.require(r.load(CURRENT) == MANAGER and r.load(Q) == CLIENT and not r.load(RECORD+32)
              and state(r) == (0, 0, 0, 0), "manager selected")
    order(r, MANAGER)
    return r.cpu.context_save()


def exercise(r):
    asleep(r)


if __name__ == "__main__":
    run("v210", exercise, [], "64 clients draining two cold closes and blocking on the third receive")
