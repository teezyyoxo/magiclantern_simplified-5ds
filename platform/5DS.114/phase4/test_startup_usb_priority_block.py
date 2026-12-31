# SPDX-License-Identifier: GPL-2.0-or-later
"""V206. Block a client at the head of the priority 25 list on its own queue."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_gui_kernel import BLOCK, HANDLE
from test_post import POST, mask
from test_services import REGS, STACK, STOP
from test_startup_queue import NATIVE
from test_startup_usb_client_gate import segment
from test_startup_usb_priority_ties import (CLIENT, CURRENT, DRIVER, MANAGER, SWITCH,
                                            Replay, append, init, order, row)
from test_usb_replay import run, v

Q, BUFFER, OUT = 0x10102c, 0x105000, 0x105100


def queues(r):
    init(r, CLIENT)
    r.code.extend(NATIVE)
    r.cpu.mem_write(Q, bytes(44))
    r.cpu.mem_write(BUFFER, bytes(512))
    for addr, value in ((0x46bc, 2), (0x5d50, Q-44), (Q+16, 16),
                        (Q+20, BUFFER), (Q+36, 0x10000)):
        r.store(addr, value)
    mask(r, False)


def wait(r, driver=False):
    queues(r)
    append(r, CLIENT)
    append(r, MANAGER)
    if driver:
        append(r, DRIVER)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    for reg, arg in zip(REGS, (HANDLE, OUT, 0)):
        r.cpu.reg_write(reg, arg)
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    segment(r, BLOCK, SWITCH, [])
    v.require(r.load(CURRENT) == MANAGER and r.load(Q) == r.load(Q+4) == CLIENT
              and r.load(Q+12) == 1 and r.load(Q+16) == 16 and not r.load(OUT)
              and r.cpu.mem_read(CLIENT+73, 1) == bytes([1]), "client blocked")
    order(r, MANAGER, *([DRIVER] if driver else []))
    return r.cpu.context_save()


def exercise(r):
    wait(r)
    wait(r, True)


if __name__ == "__main__":
    run("v206", exercise, [], "128 blocked client receives with equal priority manager selection")
