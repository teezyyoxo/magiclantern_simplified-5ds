# SPDX-License-Identifier: GPL-2.0-or-later
"""V1041–1050. Couple receive timing, OS retirement, idle restore and a late driver visit."""
from pathlib import Path
import struct
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SPSR

from test_services import STACK, STOP
from test_startup_peer_delivery_clock import (ASSERT, DRIVER, FIRST, LINK, PACKED, PORT, RX, TRACE,
                                              VECTOR, install, receive)
from test_startup_reboot_clock import DISPATCH, LINE, MASK
from test_startup_stage_usb_recovery import late_driver
from test_startup_task_retirement import (CURRENT, REGS, RESTORE, RETURN, UC_ARM_REG_SP, Replay,
                                          finish, recovery, seed, stage, until)
from test_startup_usb_ipc_vector import semaphore
from test_usb_replay import bundle, run, v, verify_v33

IDLE, WORKER, MANAGER = recovery.bulk.IDLE, recovery.bulk.WORKER, recovery.bulk.MANAGER
TOP, WAIT = 0x35e000, 0xfe27da58
PROFILES = ("tie", "late", "ack", "error", "missing", "held")


def restore(r, profile):
    # V37's idle-tail frame is separate from the shared service stack.
    # Never interpret a service return left by the fixture as an idle PC.
    v.require(r.load(0x800015cc) == 0x80001501 and r.cpu.mem_read(0x800015d4, 5) == b"idle\0",
              "idle descriptor")
    stage.page(r, TOP-4)
    r.cpu.mem_write(TOP-64, bytes(56)+struct.pack("<II", 0x80001549, 0x73))
    r.store(IDLE+80, TOP-64)
    finish(r, profile)
    r.code.extend([(RESTORE, RESTORE+12), (0x80001548, 0x8000154c), (0x80006e2c, 0x80006e30)])
    until(r, RESTORE+1, WAIT)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == TOP and r.load(CURRENT) == IDLE,
              "restored idle reaches wait")


def missed_irq(r, ports):
    # Use the V740 exception entry and let the OS maintain both nesting words.
    out, sense = ports
    cpu = r.cpu
    r.store(PORT+0x48, PACKED)
    r.store(PORT+0x68, 0)
    r.store(out, 0)
    r.store(sense, 1 << 16)
    v.require(r.load(0x4548) == 1 and r.load(0x5c78) == 0xfe0eef6b
              and not r.load(CURRENT+4) and not r.load(0x44d0), "report and IRQ context")
    seen, reads = [], []

    def record(cpu, pc, size, data):
        seen.append((pc, cpu.reg_read(REGS[2]) if pc == ASSERT else 0,
                     r.load(CURRENT+4), r.load(0x44d0)))

    hooks = [cpu.hook_add(UC_HOOK_CODE, record, begin=pc, end=pc)
             for pc in (ASSERT, 0xfe0ef026, 0xfe0ef032, 0xfe0ef036)]
    hooks.append(cpu.hook_add(UC_HOOK_MEM_READ, lambda *_: reads.append(1), begin=sense, end=sense))
    previous = r.code[:]
    r.code.extend([*DISPATCH, *MASK])
    r.store(LINE, RX)
    r.store(LINE+16, 0)
    cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    cpu.reg_write(UC_ARM_REG_CPSR, 0xd2)
    cpu.reg_write(UC_ARM_REG_SPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_LR, STOP+4)
    perms = next(p for a, b, p in cpu.mem_regions() if a <= 0x80000000 <= b)
    kernel = bytes(cpu.mem_read(0x80000800, 2048))
    cpu.mem_protect(0x80000000, 4096, perms | UC_PROT_WRITE)
    try:
        until(r, 0x19, STOP, DRIVER, DRIVER, (TRACE, (62, 6), 0))
    finally:
        for hook in hooks:
            cpu.hook_del(hook)
        cpu.mem_protect(0x80000000, 4096, perms)
        r.code = previous
    v.require(cpu.mem_read(0x80000800, 2048) == kernel and r.load(LINE+16) == RX
              and not r.load(0x44d0) and not r.load(CURRENT+4) and r.load(CURRENT) == IDLE
              and cpu.reg_read(UC_ARM_REG_SP) == STACK-12288, "receive IRQ return")
    v.require(seen == [(ASSERT, 0xce, 1, 1), (0xfe0ef026, 0, 1, 1), (0xfe0ef036, 0, 1, 1)]
              and len(reads) == 31 and r.load(out) == FIRST, "interrupt diagnostic")
    return len(reads)


def trial(r, point, profile):
    saved, ports, probes, actions = [], [], [], []
    waiting, pulse = recovery.waiting, recovery.pulse
    base = 44890 if profile == "ack" else 44900
    retry = profile in ("late", "missing")
    role = int(profile in ("late", "ack", "held"))

    def keep(machine, name):
        result = waiting(machine, name)
        saved.append(result[2])
        return result

    def incoming(machine, high):
        if not ports:
            # The power-only fixture marks the line occupied without installing
            # a receiver. Replace only that placeholder before registration.
            v.require(machine.load(0xb058) == 1 and not machine.load(0xb060)
                      and not machine.load(VECTOR+8*RX) and not machine.load(LINK+28),
                      "unpopulated receive fixture")
            machine.store(0xb058, 0)
            ports.append(install(machine, role))
        probes.append(missed_irq(machine, ports[0]) if high == 31 else
                      receive(machine, ports[0], high))

    def tick(machine, ms, *args, **kwargs):
        pulse(machine, ms, *args, **kwargs)
        if retry and ms == base+100:
            context = machine.cpu.context_save()
            v.require(not machine.load(CURRENT+4), "before failed handshake")
            incoming(machine, 31)
            machine.cpu.context_restore(context)
            recovery.blocked(machine, semaphore(machine, 2*machine.load(0x46b4)))

    def deliver(machine):
        incoming(machine, 30 if profile in ("error", "held") else 0)

    def retire(machine, name):
        restore(machine, name)
        actions.append("idle")

    def observe(machine):
        v.require(machine.load(CURRENT) == IDLE and len(saved) == 1, "idle observation")
        visits = []
        for pc in (recovery.BUILDER, 0xfe49d3a6, 0xfe49ce86, recovery.RESUME):
            machine.cpu.hook_add(UC_HOOK_CODE, lambda cpu, addr, *_: visits.append(addr),
                                 begin=pc, end=pc)
        start = base+{"late": 440, "missing": 330, "held": 110}.get(profile, 220)
        for part in (0, 1):
            for offset in range(10, 1010, 10):
                pulse(machine, start+part*1000+offset)
                recovery.check_usb(machine)
                v.require(machine.load(CURRENT) == IDLE and machine.load(recovery.bulk.QUEUE) == WORKER
                          and machine.load(recovery.bulk.DONE+8) == 1, "idle worker and credit")
            if not part:
                v.require(not visits, "no command before control")
                code = machine.code
                late_driver(machine, saved[0])
                machine.code = code
        v.require(visits == [recovery.BUILDER, 0xfe49d3a6, 0xfe49ce86], "command 2 only")
        actions.append("driver")

    with patch.object(recovery, "waiting", keep), patch.object(recovery, "seed", seed), \
            patch.object(recovery, "notify", deliver), patch.object(recovery, "pulse", tick):
        result = recovery.trial(r, point, profile, retire, RETURN, observe)
    expected = {"missing": "peer", "held": "property"}.get(profile, "returned")
    reads = {"late": [31, 1], "missing": [31], "held": [31], "error": [31]}.get(profile, [1])
    v.require(probes == reads and result == expected and
              actions == (["idle", "driver"] if result == "returned" else ["driver"])
              and r.load(CURRENT) == MANAGER and not recovery.bulk.suspended(r, MANAGER),
              "independent checks and explicit resume")
    return result


if __name__ == "__main__":
    run("v1050", recovery.exercise, [], "64 queue comparisons before the combined replay")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for profile in PROFILES:
            result = trial(Replay(rom), point, profile)
            print("PASS: combined", point, profile, result, "driver only then explicit resume")
