# SPDX-License-Identifier: GPL-2.0-or-later
"""V281. Bring up the original client with the on-time setup result."""
from test_startup_usb_gate_ready import (CLIENT, CURRENT, DONE, HEAD, MANAGER, QUEUE, REGS,
                                         SWITCH, WORKER, order, park, ready, resume, signal)
from test_startup_usb_gate_review import (BLOCK, DECODE, FLAG, HANDLE, Q, RECORD, STACK, STOP,
                                          UC_ARM_REG_LR, UC_ARM_REG_SP, decode, state)
from test_startup_usb_gate_route import publish
from test_startup_usb_handoff_decode import until
from test_usb_replay import run, v

MANAGER_Q = Q+44


def open_client(r, client):
    r.store(0x46bc, 3)
    r.cpu.mem_write(MANAGER_Q, bytes(44))
    for offset, value in ((16, 1200), (20, 0x112000), (36, 0x10000)):
        r.store(MANAGER_Q+offset, value)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (HANDLE+2, 0x105600, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, BLOCK, SWITCH)
    v.require(r.load(MANAGER_Q) == MANAGER and r.load(QUEUE) == WORKER, "both blocked")
    decode(r, client)
    order(r, CLIENT)
    v.require(r.load(CURRENT) == CLIENT and not r.load(HEAD) and not r.load(DONE+8)
              and not r.load(FLAG) and state(r) == (2, 2, 2, 0), "no extra credit")


def timely(r):
    client, manager = ready(r)
    signal(r)
    worker = park(r)
    resume(r, manager)
    publish(r)
    open_client(r, client)
    return worker


def exercise(r):
    timely(r)


if __name__ == "__main__":
    run("v281", exercise, [], "64 on-time cold opens with no diagnostic or external resume")
