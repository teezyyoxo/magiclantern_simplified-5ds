# SPDX-License-Identifier: GPL-2.0-or-later
"""V1131–1140. Follow distinct records and the rendezvous across three peer transfers."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STOP, Replay
from test_startup_peer_reply_owner import ACQUIRE
from test_startup_peer_retry_irq import (CALL, CTX, CURRENT, FLAG, FREE, IDLE, INFO, JOB, MATCH, RELEASE,
                                         SWITCH, THREAD, arrive, missed_irq, recovery, register, until)
from test_startup_stage_fifth_recovery import STACK_TOP
from test_startup_stage_peer_response import ACTION, FINISHED, SEND, TRACE, submit
from test_usb_replay import bundle, run, v, verify_v33

SECOND, THIRD = JOB+64, JOB+128
BEGIN = (TRACE, (63, 5), 0)


def enqueue(r, modes):
    submit(r)
    original = bytes(r.cpu.mem_read(JOB, 28))
    for job, high in zip((SECOND, THIRD), modes):
        v.require(not any(r.cpu.mem_read(job, 48)), "unused job")
        # Same request fields, different allocation and supplied list flag.
        r.cpu.mem_write(job, original)
        r.store(job+44, high)
        Replay.call(r, r.load(ACTION+32+12), (CTX, job), 0x122, INFO)
        v.require(r.load(CTX+28) == JOB, "first transfer remains active")
    return [JOB, THIRD, SECOND] if modes == (0, 1) else [JOB, SECOND, THIRD]


def finish(r, pc, job, following, sem):
    ignored = [MATCH[0], (MATCH[0][0], (0, 22), 0)] if r.load(FLAG) else []
    calls = [RELEASE, RELEASE, INFO, *ignored, (FREE, (job,), 0)]
    if following:
        calls.extend([ACQUIRE, (SEND, (0x120, CTX, 3, following, 48), 0)])
    until(r, pc, STOP, *calls)
    v.require(not r.load(recovery.SEQ+32), "no pending stage bit cleared")
    v.require(r.load(CTX+28) == following and not r.load(job+28) and not r.load(job+32)
              and not r.load(sem+8) and r.load(FLAG) == 1, "retired and selected successor")


def trial(r, point, modes, early):
    jobs = []
    with patch.object(recovery, "submit", lambda machine: jobs.extend(enqueue(machine, modes))):
        _, _, frame, base = recovery.overlap(r, point, "tie")
    lr, sp, sem = frame
    v.require(not r.load(FLAG) and not r.load(recovery.SEQ+32), "before file setup")
    ports = register(r, modes[0])
    seen = []
    for pc in (CALL-1, recovery.RESUME, recovery.BUILDER, 0x80007f88, 0x800088ca):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, addr, *_: seen.append((addr, r.load(CTX+28))),
                       begin=pc, end=pc)
    missed_irq(r, ports)
    for offset in range(120, 331, 10):
        recovery.pulse(r, base+offset)
        recovery.blocked(r, sem)
    v.require(not seen and not r.load(recovery.bulk.HEAD), "no timed resend")
    for i, job in enumerate(jobs):
        if i:
            # The next command and DMA are separate supplied boundaries.
            # Block the original task on its own signal unless precredited.
            v.require(r.load(CURRENT) == THREAD and r.load(CTX+28) == job, "active successor")
            r.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
            r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
            r.cpu.reg_write(REGS[0], CTX)
            until(r, FINISHED, 0x800080f2 if early else SWITCH, BEGIN)
            if not early:
                lr, sp = r.cpu.reg_read(UC_ARM_REG_LR), r.cpu.reg_read(UC_ARM_REG_SP)
                until(r, SWITCH+1, 0xfe27d9e4)
        if not i or not early:
            v.require(r.load(CURRENT) == IDLE and r.load(sem) == THREAD
                      and r.load(sem+8) == 0xffffffff, "same sender blocked")
            arrive(r, ports, 0, (lr, sp, sem))
            until(r, lr, 0x800080f2)
        finish(r, 0x800080f3, job, jobs[i+1] if i < 2 else 0, sem)
        if early and i < 2:
            recovery.notify(r)
            v.require(r.load(sem+8) == 1 and r.load(CTX+28) == jobs[i+1], "early word")
    v.require(seen == [(CALL-1, job) for job in jobs] and not r.load(CTX+28)
              and all(r.load(h) == r.load(h+4) == h for h in (CTX+40, CTX+48)), "distinct jobs")
    recovery.check_usb(r)
    return [1+(job-JOB)//64 for job in jobs]


def exercise(r):
    v.require(enqueue(r, (0, 1)) == [JOB, THIRD, SECOND] and r.load(CTX+44) == JOB+28
              and r.load(CTX+40) == SECOND+28 and r.load(CTX+52) == THIRD+28, "linked successors")


if __name__ == "__main__":
    run("v1140", exercise, [], "64 peer list checks with two distinct successors")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for modes in ((0, 0), (0, 1), (1, 0), (1, 1)):
            for early in (False, True):
                result = trial(Replay(rom), point, modes, early)
                print("PASS: jobs", point, *modes, early, *result)
