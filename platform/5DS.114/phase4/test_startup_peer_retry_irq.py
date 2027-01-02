# SPDX-License-Identifier: GPL-2.0-or-later
"""V1071–1080. Deliver a second word through IRQ return to the original IPC waiter."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_SPSR

from test_services import REGS, STACK, STOP, Replay
from test_startup_ipc_receive_signal import SECOND
from test_startup_retirement_recovery import (CURRENT, DISPATCH, DRIVER, IDLE, LINE, LINK, MASK,
                                              PACKED, PORT, RX, TRACE, VECTOR, install, missed_irq,
                                              recovery, until)
from test_startup_stage_peer_response import CALL, CTX, FLAG, FREE, INFO, JOB, MATCH, RELEASE, THREAD
from test_startup_stage_fifth_recovery import BOX, GET, STACK_TOP, SWITCH, blocked, queue
from test_usb_replay import bundle, run, v, verify_v33


def register(r, role):
    v.require(r.load(0xb058) == 1 and not r.load(0xb060) and not r.load(VECTOR+8*RX)
              and not r.load(LINK+28), "empty receiver placeholder")
    r.store(0xb058, 0)
    return install(r, role)


def arrive(r, ports, high, frame=None):
    out, sense = ports
    cpu = r.cpu
    r.store(PORT+0x48, PACKED)
    r.store(PORT+0x68, 0)
    r.store(out, 0)
    samples = []

    def poll(*_):
        r.store(sense, int(len(samples) < high) << 16)
        samples.append((r.load(CURRENT+4), r.load(0x44d0)))

    hook = cpu.hook_add(UC_HOOK_MEM_READ, poll, begin=sense, end=sense)
    previous = r.code[:]
    r.code.extend([*DISPATCH, *MASK])
    r.store(LINE, RX)
    r.store(LINE+16, 0)
    v.require(r.load(CURRENT) == IDLE and not r.load(CURRENT+4) and not r.load(0x44d0),
              "idle exception boundary")
    cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    cpu.reg_write(UC_ARM_REG_CPSR, 0xd2)
    cpu.reg_write(UC_ARM_REG_SPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_LR, STOP+4)
    perms = next(p for a, b, p in cpu.mem_regions() if a <= 0x80000000 <= b)
    kernel = bytes(cpu.mem_read(0x80000800, 2048))
    cpu.mem_protect(0x80000000, 4096, perms | UC_PROT_WRITE)
    target, sp, task = (frame[0]-1, frame[1], THREAD) if frame else (STOP, STACK-12288, IDLE)
    try:
        until(r, 0x19, target, DRIVER, DRIVER, INFO, (TRACE, (63, 5), 0))
    finally:
        cpu.hook_del(hook)
        cpu.mem_protect(0x80000000, 4096, perms)
        r.code = previous
    v.require(cpu.mem_read(0x80000800, 2048) == kernel and r.load(LINE+16) == RX
              and not r.load(0x44d0) and not r.load(CURRENT+4) and r.load(CURRENT) == task
              and cpu.reg_read(UC_ARM_REG_SP) == sp, "restored caller")
    v.require(samples == [(1, 1)]*(high+1) and r.load(out) == SECOND, "receive completed")


def release(r, ports, frame, high):
    lr, _, sem = frame
    blocked(r, sem)
    ready = r.load(FLAG)
    arrive(r, ports, high, frame)
    v.require(r.load(IDLE+80) == STACK-12288-64, "idle frame saved by IRQ")
    until(r, lr, STOP, RELEASE, RELEASE, INFO, *(MATCH if ready else []), (FREE, (JOB,), 0))
    v.require(not r.load(CTX+28) and r.load(CTX+40) == CTX+40 and not r.load(sem+8)
              and r.load(FLAG) == 1, "one callback retired the active transfer")
    # Model the next empty IPC queue. Restore the actual interrupted frame.
    q = r.load(0x5d50)+2*44
    v.require(not r.load(q+16), "free queue")
    queue(r, q, 4, THREAD+128)
    r.code.append((GET, GET+4))
    r.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (BOX, THREAD+160, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, GET, SWITCH)
    v.require(r.load(q) == THREAD and r.load(CURRENT) == IDLE, "peer parked")
    until(r, SWITCH+1, STOP)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK-12288, "back to interrupted idle")


def trial(r, point, role, high, repeats):
    _, _, frame, origin = recovery.overlap(r, point, "tie")
    ports = register(r, role)
    events = []
    for pc in (CALL-1, recovery.BUILDER, recovery.RESUME):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, addr, *_: events.append(addr), begin=pc, end=pc)
    missed_irq(r, ports)
    for ms in range(120, 331, 10):
        recovery.pulse(r, origin+ms)
        blocked(r, frame[2])
    release(r, ports, frame, high)
    for _ in range(repeats):
        arrive(r, ports, high)
    credit = r.load(frame[2]+8)
    v.require(events == [CALL-1] and not r.load(CTX+28) and credit == int(repeats > 0),
              "callback count and outstanding credit")
    recovery.check_usb(r)
    return credit


if __name__ == "__main__":
    run("v1080", recovery.exercise, [], "64 resource queue checks before IRQ return comparisons")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for role in (0, 1):
            for high in (0, 30):
                for repeats in (0, 1, 2):
                    credit = trial(Replay(rom), point, role, high, repeats)
                    print("PASS: retry", point, role, high, repeats, credit)
