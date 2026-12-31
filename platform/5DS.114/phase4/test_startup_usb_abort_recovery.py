# SPDX-License-Identifier: GPL-2.0-or-later
"""V441–450. Integrate the USB restart, error queue, serial abort and resume control."""
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_usb_bulk_recovery import (CLIENT, CURRENT, DMA, DONE, HEAD, HELD, IDLE, LIMIT,
                                            LINE, LOCK, MANAGER, PRIVATE, Q, REPORT, RESULT, RX_LIMIT,
                                            STAGES, UC_ARM_REG_LR, WORKER, finish, recover, service,
                                            state, suspended, until)
from test_startup_usb_report_queue import CAPACITY, FLAG, report, select
from test_startup_usb_report_owner import dispatch, take_action
from test_startup_usb_abort_dispatch import FIRST, MAIL, THREAD, transmit
from test_startup_usb_abort_result import serial
from test_startup_usb_gate_route import AFTER, BEFORE, NOTE, NOTIFY, SAVED, STOP, open_post, timer
from test_startup_usb_natural_wait import (BLOCK, HANDLE, MANAGER_Q, QUEUE, STACK, SWITCH,
                                          UC_ARM_REG_SP, decode)
from test_startup_usb_controller_poll import POST
from test_startup_usb_gate_review import (DECODE, LOG, LOOP, OUT, PROGRAM, RECORD, constructor, post)
from test_startup_usb_natural_exit import origin, stamp
from test_usb_replay import bundle, run, v, verify_v33


def deadline(r, frames, due, stage, mode, contexts):
    service(r, LIMIT-1, IDLE, LIMIT)
    service(r, LIMIT, MANAGER, due)
    r.cpu.context_restore(frames[1])
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), RESULT)
    v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(DONE)
              and r.load(HEAD) == DMA+40, "manager expired first")
    until(r, RESULT+1, REPORT)
    report(r, CAPACITY if mode == "full" else 0)
    code = r.code[:]
    contexts.append(r.cpu.context_save())
    if mode != "full":
        select(r, LIMIT+1, due)
        dispatch(r)
        take_action(r)
        transmit(r, slot=49)
        serial(r, mode)
    v.require(r.load(CURRENT) == IDLE and suspended(r, MANAGER) and r.load(FLAG) == 1
              and r.load(LINE) == DMA and r.load(PRIVATE) == WORKER and not r.load(DONE+8)
              and r.load(HEAD) == DMA+40 and r.load(HELD) and not r.load(LOCK+8),
              "caller suspended while both inner waits remain live")
    r.code = code
    return RX_LIMIT if stage == "receive" else None


def run_case(r, stage, mode, misses=14):
    contexts = []

    def expire(replay, frames, due):
        return deadline(replay, frames, due, stage, mode, contexts)

    replies = [None]*misses + ([17] if misses < 50 else [])
    frames, now, outer = recover(r, stage, replies, on_timeout=expire)
    v.require(outer != LIMIT and len(contexts) == 1, "deadline inside restart")
    v.require(now == (1020 if stage == "receive" else 1022)+1010*misses+int(misses < 50),
              "unchanged restart duration")
    # V400 checks the late signal at three later ticks before explicit selection.
    finish(r, frames, now, True)
    v.require(r.load(CURRENT) == MANAGER and r.load(DONE+8) == 1 and r.load(FLAG) == 1
              and r.load(Q) == CLIENT and state(r) == (0, 0, 0, 0), "explicit selection")
    return frames[0], contexts[0]


def continued(r, client, caller, clear=False):
    r.cpu.context_restore(caller)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), 0xfe49d930)
    r.code.append((POST, POST+4))
    batch = open_post(r)
    until(r, 0xfe49d931, BEFORE, *batch[:4], batch[-1])
    v.require(r.load(CURRENT) == MANAGER and state(r) == (0, 0, 0, 0)
              and r.load(LOCK+8) == 1 and r.load(DONE+8) == 1, "late signal still pending")
    until(r, BEFORE+1, AFTER)
    until(r, AFTER+1, STOP, NOTE, NOTIFY, timer(76))
    v.require(r.load(SAVED) == 76 and state(r) == (2, 2, 2, 0), "open published")
    # The V370 handoff uses a separate DMA mailbox. Restore the property
    # queue's handle range before adding the manager's own receive object.
    r.store(0x46bc, 5)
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
    r.code.append((POST, POST+4))
    r.cpu.mem_write(CLIENT+60, bytes([128, 1]))
    v.require(r.load(DONE+8) == 1 and r.load(FLAG) == 1 and not r.load(RECORD+36),
              "before next command")
    if clear:
        # Synthetic comparison only. No automatic removal is assumed.
        r.store(DONE+8, 0)
    calls = [*constructor(r), (LOG, (49, 1), 0), post(r, 22)[0]]
    if clear:
        calls.extend([origin(r, 300000), (PROGRAM, stamp(310000), 0)])
    until(r, DECODE+1, SWITCH if clear else LOOP, *calls)
    v.require(r.load(OUT) == 22 and not r.load(QUEUE) and r.load(FLAG) == 1
              and r.load(MAIL) == THREAD and r.load(FIRST) == 29, "enable posted")
    if clear:
        v.require(r.load(CURRENT) == WORKER and r.load(HEAD) == CLIENT+40
                  and r.load(DONE) == CLIENT and not r.load(RECORD+36), "client waits for 22")
    else:
        v.require(r.load(CURRENT) == CLIENT and not r.load(DONE+8) and not r.load(HEAD)
                  and r.load(RECORD+36) == 1, "old completion consumed before 22 runs")


def rejected(r, caller):
    r.cpu.context_restore(caller)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SWITCH, (0xfe52ba7a, (None,), 0),
          (0xfe595676, (None, None), 0), (LOG, (139, 6), 0),
          (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0))
    v.require(suspended(r, MANAGER) and r.load(CURRENT) == IDLE and r.load(DONE+8) == 1
              and r.load(Q) == CLIENT and state(r) == (0, 0, 0, 0), "outer handler suspended again")


def exercise(r):
    continued(r, *run_case(r, "header", "complete"))


def sweep(rom):
    for stage in STAGES:
        for mode in ("quiet", "paused", "continued", "complete", "full"):
            for clear in ((False,) if mode == "full" else (False, True)):
                r = Replay(rom)
                misses = 50 if mode == "continued" else 14
                client, caller = run_case(r, stage, mode, misses)
                if mode == "full":
                    rejected(r, caller)
                    result = "suspended again"
                else:
                    continued(r, client, caller, clear)
                    result = "client waits" if clear else "client enabled early"
                print("PASS: integrated", stage, mode, misses, "after explicit resume", result)


if __name__ == "__main__":
    run("v450", exercise, [], "64 integrated abort transmissions with late completion and explicit resume")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
