# SPDX-License-Identifier: GPL-2.0-or-later
"""V1081–1090. Resume the manager and distinguish the two USB message queues."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

import test_startup_usb_gate_wait as gate
import test_startup_usb_priority_close as client
import test_startup_usb_report_wake as report
from test_services import REGS, STACK, STOP, Replay
from test_startup_registration import WAIT
from test_startup_retirement_recovery import CURRENT, MANAGER, WORKER, recovery, trial as combined
from test_startup_stage_fifth_recovery import SWITCH, queue, until
from test_startup_task_retirement import trial as retirement
from test_startup_usb_controller_recovery import state
from test_startup_usb_priority_block import BLOCK, CLIENT, HANDLE, Q, order
from test_startup_usb_priority_post import BEFORE, DEST, NOTE, NOTIFY, SAVED, open_post, timer
from test_usb_replay import bundle, run, v, verify_v33

CLIENT_TOP = 0x35f000
RETURN = 0xfe49d930


def save(r, task, top, saved):
    sp, lr = r.cpu.reg_read(UC_ARM_REG_SP), r.cpu.reg_read(UC_ARM_REG_LR)
    v.require(r.cpu.reg_read(UC_ARM_REG_PC) == SWITCH and r.cpu.reg_read(REGS[2]) == task+80
              and top-1024 < sp < top, "outgoing task")
    r.code.extend([(SWITCH, SWITCH+10), (0xfe27d9c4, 0xfe27d9f0)])
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(task+80) == sp-64 and r.load(sp-12) == lr and task not in saved,
              "saved task frame")
    saved[task] = sp, lr, bytes(r.cpu.mem_read(sp-64, 64))


def restore(r, task, saved):
    sp, lr, frame = saved[task]
    v.require(r.load(CURRENT) == task and r.load(task+80) == sp-64
              and r.cpu.mem_read(sp-64, 64) == frame and r.cpu.reg_read(REGS[0]) == task+80,
              "original restore target and frame")
    until(r, SWITCH+1, lr-1)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == sp, "restored task stack")
    return lr


def frames(r, start):
    saved = {}
    original = report.finish_report

    def client_wait(machine):
        context = client.asleep(machine)
        save(machine, CLIENT, CLIENT_TOP, saved)
        machine.cpu.context_restore(context)
        return context

    def suspend(machine, manager):
        context = original(machine, manager)
        save(machine, MANAGER, STACK-4096, saved)
        machine.cpu.context_restore(context)
        return context

    # Reserve a separate caller stack before the client's first receive.
    # Later startup services reuse the generic stack while the client waits.
    r.cpu.mem_map(CLIENT_TOP-4096, 4096)
    with patch.object(client, "STACK", CLIENT_TOP), patch.object(gate, "asleep", client_wait), \
            patch.object(report, "finish_report", suspend):
        result = start()
    v.require(r.load(CURRENT) == MANAGER and r.load(Q) == CLIENT and r.load(recovery.bulk.QUEUE) == WORKER
              and r.load(recovery.bulk.DONE+8) == 1, "explicit selection with two receivers")
    return result, saved


def publish(r, saved, token):
    # Observe the post at the kernel boundary. The open is a client message.
    sends = []
    for pc in (client.POST, recovery.BUILDER):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, addr, *_: sends.append(
            (addr, cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1]))), begin=pc, end=pc)
    lr = restore(r, MANAGER, saved)
    until(r, lr, RETURN)
    v.require(r.load(recovery.USB+28) == 2 and r.load(client.OWNER+4) == HANDLE
              and r.load(recovery.USB+24) == HANDLE-2, "separate handles")
    batch = open_post(r)
    services = [*batch[:4], batch[-1], NOTE, NOTIFY, timer(token)]
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p, _, _ in services)]
    until(r, RETURN+1, BEFORE, *services[:5])
    order(r, MANAGER, CLIENT)
    v.require(sends == [(client.POST, HANDLE, DEST)] and r.load(DEST) == 2
              and state(r) == (0, 0, 0, 0) and not r.load(Q), "client open before publication")
    r.code.extend(WAIT)
    until(r, BEFORE+1, STOP, *services[5:])
    v.require(state(r) == (2, 2, 2, 0) and r.load(SAVED) == token and len(sends) == 1
              and r.load(recovery.bulk.LOCK+8) == r.load(recovery.bulk.DONE+8) == 1
              and r.load(recovery.bulk.QUEUE) == WORKER, "publication and driver wait unchanged")


def decode(r, saved, queue_count=16):
    # Park the manager on one extra empty fixture queue after the open returns.
    base, count = r.load(0x5d50), r.load(0x46bc)
    slot = base+44*count
    v.require(count == queue_count and not any(r.cpu.mem_read(slot, 44)), "unused queue slot")
    r.store(0x46bc, count+1)
    queue(r, slot, 4, CLIENT_TOP-4096)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (0x20000+2*(count+1), CLIENT_TOP-4064, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, BLOCK, SWITCH)
    v.require(r.load(slot) == MANAGER, "manager parked")
    lr = restore(r, CLIENT, saved)
    until(r, lr, client.DECODE, *client.release(r, DEST))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 2 and r.load(DEST) == 0xa5a5a5a5
              and r.load(recovery.bulk.QUEUE) == WORKER, "decoded client message")


def trial(r, point, profile, driver):
    replay = combined if driver else retirement
    result, saved = frames(r, lambda: replay(r, point, profile))
    publish(r, saved, 76)
    decode(r, saved)
    return result


if __name__ == "__main__":
    run("v1090", recovery.exercise, [], "64 queue checks before the two-stack replay")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for profile in ("tie", "late", "ack"):
            for driver in (False, True):
                outcome = trial(Replay(rom), point, profile, driver)
                print("PASS: resumed", point, profile, driver, outcome, "client 2")
