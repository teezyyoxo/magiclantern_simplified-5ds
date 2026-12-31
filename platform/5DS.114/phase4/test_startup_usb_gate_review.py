# SPDX-License-Identifier: GPL-2.0-or-later
"""V250. Compare idle timer service and a controlled resume through the next command."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R7

from test_startup_clocked import HEAD
from test_startup_resume_control import CONTROL, RESUME
from test_startup_usb_client_gate import TRACE
from test_startup_usb_gate_queue import BLOCK, HANDLE, OTHER, OUT
from test_startup_usb_gate_release import (CLIENT, CURRENT, DONE, FLAG, IDLE, MANAGER, Q, QUEUE,
                                           SWITCH, WORKER, idle_call, segment, state, suspend)
from test_startup_usb_gate_timer import (CLOCK, PROGRAM, REGS, STACK, STOP, UC_ARM_REG_LR,
                                         UC_ARM_REG_SP)
from test_startup_usb_gate_wait import BEFORE, SIGNAL, open_post, order, post
from test_startup_usb_priority_change import (DECODE, FRESH, LOG, LOOP, POST, RECORD,
                                              constructor, decode)
from test_startup_usb_priority_ties import CHECK
from test_startup_usb_tick_late import TAKE, finish
from test_startup_usb_tick_slice import TICK
from test_usb_replay import run, v


def compare(r, credit):
    client, worker, manager = suspend(r)
    r.code.extend(CONTROL)
    for second in (16, 30, 60, 180):
        r.store(CURRENT+4, 1)
        idle_call(r, TICK, second, 0)
        r.store(CURRENT+4, 0)
        idle_call(r, CHECK)
        v.require(r.load(CURRENT) == IDLE and r.cpu.mem_read(MANAGER+73, 1)[0] == 2
                  and not r.load(HEAD) and r.load(DONE+8) == 1 and state(r) == (0, 0, 0, 0),
                  "no independent return")
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 2)
    segment(r, RESUME, SWITCH, [])
    v.require(r.load(CURRENT) == MANAGER, "explicit resume selected manager")
    r.cpu.context_restore(manager)
    batch = open_post(r)
    segment(r, r.cpu.reg_read(UC_ARM_REG_LR), BEFORE, [*batch[:4], batch[-1]])
    order(r, MANAGER, CLIENT)
    finish(r)
    v.require(r.load(DONE+8) == 1 and r.load(FLAG) == 1, "late credit retained")

    # Supply an empty manager queue in a third slot. Keep the driver waiting on its own.
    other = Q+44
    r.store(0x46bc, 3)
    r.cpu.mem_write(other, bytes(44))
    r.store(other+16, 1200)
    r.store(other+20, 0x112000)
    r.store(other+36, 0x10000)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (HANDLE+2, 0x105600, 0)):
        r.cpu.reg_write(reg, arg)
    segment(r, BLOCK, SWITCH, [])
    v.require(r.load(other) == MANAGER and r.load(QUEUE) == WORKER, "both wait")
    decode(r, client)
    r.code.append((POST, POST+4))
    # The paired control clears only the single token at this boundary.
    r.cpu.mem_write(CLIENT+60, bytes([128, 1]))
    if not credit:
        r.store(DONE+8, 0)
    takes, posts = [], []

    def clock(sec, ns):
        r.store(sec, 180)
        r.store(ns, 0)
        return 0

    def sent(cpu, *_):
        posts.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1]), r.load(OUT), r.load(QUEUE)))

    def observe(cpu, *_):
        takes.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1]), r.load(DONE+8),
                      r.load(CURRENT), r.load(STACK-8192-32)))

    r.cpu.ctl_remove_cache(TAKE, TAKE+4)
    r.cpu.ctl_remove_cache(POST, POST+4)
    send_hook = r.cpu.hook_add(UC_HOOK_CODE, sent, begin=POST, end=POST)
    hook = r.cpu.hook_add(UC_HOOK_CODE, observe, begin=TAKE, end=TAKE)
    try:
        calls = [*constructor(r), (LOG, (49, 1), 0), post(r, 22)[0]]
        if not credit:
            calls.extend([(CLOCK, (None, None), clock), (PROGRAM, (190, 0), 0)])
        segment(r, DECODE+1, LOOP if credit else SWITCH, calls)
    finally:
        r.cpu.hook_del(hook)
        r.cpu.hook_del(send_hook)
    v.require(posts == [(OTHER, OUT, 22, WORKER)], "posted to waiting worker")
    v.require(takes == [(SIGNAL, 10000, credit, CLIENT, OUT)], "driver message before take")
    if not credit:
        order(r, WORKER)
        v.require(r.load(CURRENT) == WORKER and r.load(HEAD) == CLIENT+40
                  and r.load(DONE) == CLIENT and r.load(DONE+8) == 0xffffffff
                  and not r.load(RECORD+36), "no credit waits for the worker")
        return
    order(r, CLIENT, WORKER)
    v.require(r.load(CURRENT) == CLIENT and not r.load(DONE+8) and not r.load(HEAD)
              and not r.load(QUEUE) and r.load(OUT) == 22 and r.load(RECORD+32) == FRESH
              and r.load(FRESH+64) == 42 and r.load(RECORD+36) == 1, "enabled before worker")
    segment(r, LOOP+1, SWITCH, [TRACE])
    v.require(r.load(CURRENT) == WORKER and r.load(Q) == CLIENT, "worker selected")
    r.cpu.context_restore(worker)
    r.cpu.ctl_remove_cache(0xfe49d36a, 0xfe49d372)
    segment(r, r.cpu.reg_read(UC_ARM_REG_LR), 0xfe49d36a, [])
    v.require(r.cpu.reg_read(UC_ARM_REG_R7) == 22 and r.load(RECORD+36) == 1
              and not r.load(DONE+8), "driver decodes 22 after enable")


def exercise(r):
    compare(r, 1)
    compare(r, 0)


if __name__ == "__main__":
    run("v250", exercise, [], "64 command 22 waits consuming the late signal and 64 blocking controls")
