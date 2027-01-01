# SPDX-License-Identifier: GPL-2.0-or-later
"""V981–990. Run the peer semaphore wait alongside the resource timer and file setup."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP, Replay
from test_startup_stage_consumer import AGAIN, append, begin, dispatch, pulse, seed, setup
from test_startup_stage_peer_response import (CALL, CTX, CURRENT, FINISHED, FLAG, FREE, INFO, JOB,
                                              LOG, MATCH, PICK, RELEASE, SEM, SEQ, SWITCH, THREAD,
                                              TRACE, bulk, install, notify, submit, transport, until)
from test_startup_stage_service_fifo import queue
from test_usb_replay import bundle, run, v, verify_v33

BOX, GET = 0x20010, 0xfe3f4498
STACK_TOP = STACK-32768


def wait(r):
    submit(r)
    append(r, THREAD, 14)
    Replay.call(r, PICK, (), THREAD)
    r.store(CURRENT, THREAD)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], CTX)
    until(r, FINISHED, SWITCH, (TRACE, (0x3f, 5), 0))
    lr, sp = r.cpu.reg_read(UC_ARM_REG_LR), r.cpu.reg_read(UC_ARM_REG_SP)
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(THREAD+80) == sp-64 and r.load(sp-12) == lr
              and r.load(CURRENT) == bulk.IDLE, "saved peer frame")
    blocked(r)
    return lr, sp


def blocked(r):
    v.require(r.load(CTX+28) == JOB and r.load(SEM) == THREAD
              and r.load(SEM+8) == 0xffffffff, "original sender still waiting")


def wake(r, frame, early):
    blocked(r)
    r.store(CURRENT+4, 1)
    notify(r)
    r.store(CURRENT+4, 0)
    until(r, 0x80000a97, SWITCH)
    v.require(r.load(CURRENT) == THREAD, "peer selected")
    lr, sp = frame
    until(r, SWITCH+1, lr-1)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == sp, "peer stack restored")
    until(r, lr, STOP, RELEASE, RELEASE, INFO, *([] if early else MATCH), (FREE, (JOB,), 0))
    v.require(not r.load(CTX+28) and r.load(CTX+40) == CTX+40 and not r.load(SEM+8)
              and r.load(FLAG) == 1, "completion retired original record")
    # The next IPC receive is an explicit scheduling boundary. Use an empty
    # replay queue so the sender cannot stay runnable across later ticks.
    q = r.load(0x5d50)+7*44
    v.require(not r.load(q+16), "unused replay queue")
    queue(r, q, 4, THREAD+128)
    r.code.append((GET, GET+4))
    r.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (BOX, THREAD+160, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, GET, SWITCH)
    v.require(r.load(q) == THREAD and r.load(CURRENT) == bulk.IDLE, "peer parked")
    until(r, SWITCH+1, 0xfe27d9e4)


def trial(r, status=1, when=100, delayed=False):
    setup(r)
    state = begin(r, False, 48, status)
    q, worker, actions, inbox = state[:4]
    saved = seed(r, inbox, True)
    frame = wait(r)
    visits = []

    def observe(cpu, pc, size, data):
        visits.append((ms, r.load(SEQ+32), r.load(FLAG)))

    r.cpu.hook_add(UC_HOOK_CODE, observe, begin=CALL-1, end=CALL-1)
    early = when is not None and (when < 110 or (when == 110 and not delayed))
    for ms in range(0, 331, 10):
        if ms:
            pulse(r, ms, worker if ms == 110 else None, post=ms == 110)
        if ms == 110:
            dispatch(r, q, worker, actions, *state[-1])
            v.require(r.load(inbox+16) >> 16 == 1 and not r.load(SEQ+32), "resource post")
        if ms == when and early:
            wake(r, frame, True)
        if ms == 110:
            v.require(r.load(FLAG) == int(early), "arrival latch before file setup")
            r.cpu.context_restore(saved)
            until(r, 0xfe0fceef, AGAIN-1)
            calls, _ = install(r, bool(r.load(FLAG)))
            until(r, AGAIN, 0xfe0fceee, (LOG, (0, 5, None, None, 1), 0), *calls)
            v.require(r.load(SEQ+32) == (0x2080 if early else 0x102080), "file latch")
        if ms == when and not early:
            wake(r, frame, False)
        if when is None or ms < when:
            blocked(r)
    expected = [] if when is None else [(when, 0x200 if when < 110 else
                                         0 if early else 0x102080, int(not early))]
    mask = 0x102080 if when is None else 0x2080
    v.require(visits == expected and r.load(SEQ+32) == mask and r.load(inbox+16) == 10,
              "callback history and single file post")
    return mask


def exercise(r):
    transport(r, 1, True, "delayed")


def sweep(rom):
    for status in (1, 2):
        for when in (0, 10, 100, 110, 120, 220, 330, None):
            for delayed in ((False, True) if when == 110 else (False,)):
                mask = trial(Replay(rom), status, when, delayed)
                print("PASS: peer clock", status, when, delayed, hex(mask))


if __name__ == "__main__":
    run("v990", exercise, [], "64 file queue checks with earlier peer participation")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
