# SPDX-License-Identifier: GPL-2.0-or-later
"""V263. Locate the packet decision reached by reply kind 1 after enable."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP

from test_startup_usb_gate_review import CLIENT, CURRENT, Q, WORKER
from test_startup_usb_handoff_decode import DRIVER, RECORD
from test_startup_usb_handoff_dispatch import DONE, SELECT, read, until
from test_startup_usb_handoff_post import LOG
from test_usb_replay import run, v

PACK = 0xfe571e4c
CALLBACK = 0xfe57211a
SWITCH_BRANCH = 0x8000085a


def choose(r):
    frames = []

    def capture(cpu, *_):
        if r.load(CURRENT) == WORKER and r.load(Q) == CLIENT and r.load(RECORD+36) == 1:
            frames.append(cpu.context_save())

    hook = r.cpu.hook_add(UC_HOOK_CODE, capture, begin=SWITCH_BRANCH, end=SWITCH_BRANCH)
    try:
        read(r, 1)
    finally:
        r.cpu.hook_del(hook)
    v.require(r.load(DRIVER+72) == CALLBACK+1 and len(frames) == 1, "first callback")
    r.code.extend([(CALLBACK, 0xfe5721c2), (0xfe2dcfc8, 0xfe2dcfd4), (0xfe31161e, 0xfe311624)])
    r.store(RECORD+60, 0)
    until(r, SELECT+1, PACK, (LOG, (50, 3), 0))
    sp = r.cpu.reg_read(UC_ARM_REG_SP)
    v.require(r.load(sp+16) == 10 and r.load(RECORD+60) == 1 and r.load(DONE+8) == 1,
              "packet 10 selected")
    return frames[0]


def exercise(r):
    choose(r)


if __name__ == "__main__":
    run("v263", exercise, [], "64 first callback entries selecting a client packet from the published mode")
