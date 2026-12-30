# SPDX-License-Identifier: GPL-2.0-or-later
"""V98. Install, invoke and retire the two selector-2 reply callbacks."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_access_budget import BLOCK, DRIVER, LOG
from test_startup_usb_bus_worker import segment
from test_startup_usb_flag_owners import REPLY
from test_startup_usb_inflight import ENTER, NOTE, RECHECK, configure, reply
from test_startup_usb_setup_poll import TABLE
from test_startup_usb_setup_send import read
from test_usb_replay import run, v

OWNER, RECORD, TEMPLATE = 0x300f0, 0x9f98, 0xfe9f8318
OPEN, CLOSE = 0xfe5721c2, 0xfe571dfa
CALLBACKS = (0xfe57211b, 0, 0xfe572109, 0)
DEFAULTS = (0xfe49d85d, 0, 0xfe49d7ef, 0)


def slots(r):
    return tuple(r.load(DRIVER+i) for i in (72, 76, 80, 84))


def install(r):
    configure(r)
    for page in (0x9000, 0x30000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([(OPEN, 0xfe5721e4), (CLOSE, 0xfe571e4c), (0xfe310d94, 0xfe310dc8),
                   (0xfe310dfc, 0xfe310e30), (0xfe49d7cc, 0xfe49d7fe),
                   (0xfe49d83a, 0xfe49d86c), (0xfe49d0f2, RECHECK), (0xfe572108, OPEN)])
    r.store(TABLE, 2)
    r.store(OWNER, 0)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP | 1)

    def copy(dest, src, length):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, length)))
        return dest

    segment(r, OPEN+1, 0xfe5721e4, [(0xfe3f4508, (84,), BLOCK),
                                    (0xfe3f44e8, (BLOCK, TEMPLATE, 84), copy)])
    v.require(slots(r) == CALLBACKS and r.load(BLOCK+80) != 0, "both owners installed")


def deliver(r, kind, tail):
    Replay.call(r, RECHECK+1, (), None, ENTER, read(24, REPLY), *reply((kind, 0, 0, 0)), *tail)


def exercise(r):
    install(r)
    for entry in (0xfe310dfd, 0xfe310d95):
        Replay.call(r, entry, (0, 99), 3, (LOG, (0, 6), 0))
        v.require(slots(r) == CALLBACKS, "null rejected")
    r.store(RECORD+60, 7)
    r.store(RECORD+44, 9)
    deliver(r, 1, [])
    v.require(r.load(RECORD+60) == 7 and r.load(RECORD+44) == 9, "inactive owner")
    deliver(r, 13, [ENTER, (NOTE, (50, 3), 0)])
    v.require(not r.load(RECORD+60) and not r.load(RECORD+44), "type 13 clears")
    Replay.call(r, CLOSE+1, (0,), 7)
    v.require(slots(r) == CALLBACKS, "no object")
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.cpu.reg_write(REGS[0], BLOCK)
    segment(r, CLOSE+1, 0xfe571e1c, [])
    v.require(slots(r) == DEFAULTS and not r.load(BLOCK+80), "defaults restored")
    r.store(RECORD+60, 7)
    deliver(r, 1, [])
    deliver(r, 13, [ENTER])
    v.require(r.load(RECORD+60) == 7 and r.load(DRIVER+28) == 7, "default callbacks")


if __name__ == "__main__":
    run("v98", exercise, [], "64 callback lifecycles and 256 routed replies")
