# SPDX-License-Identifier: GPL-2.0-or-later
"""V1091–1100. Compare a missing reply with IRQ completion through client enable."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R7, UC_ARM_REG_SP

import test_startup_stage_usb_recovery as stage
from test_services import REGS, STACK, Replay
from test_startup_peer_retry_irq import missed_irq, register, release
from test_startup_retirement_recovery import IDLE, restore as idle, semaphore
from test_startup_stage_usb_command import SUBMIT
from test_startup_task_retirement import RETURN, recovery, seed, until
from test_startup_usb_gate_review import (CLIENT, CURRENT, DECODE, DONE, FRESH, HEAD, LOG,
                                          LOOP, OTHER, OUT, POST, PROGRAM, Q, QUEUE, RECORD, SIGNAL,
                                          SWITCH, TAKE, WORKER, constructor, order, post)
from test_startup_usb_client_gate import TRACE
from test_startup_usb_dispatch import DRIVER, FREE, NEXT
from test_startup_usb_flag_timing import ISR, READ
from test_startup_usb_handoff_decode import CASE22, DECODED, START
from test_startup_usb_gate_ready import REARM
from test_startup_usb_handoff_enable import COMPLETE, INSTALL
from test_startup_usb_handoff_work import ACCESS, CONTROL, ENTER, LEAVE, MASK, MODE, SCAN, WRITE
from test_startup_usb_natural_exit import origin as timer_origin, stamp
from test_startup_usb_manager_return import decode, frames, publish, restore, save
from test_startup_usb_priority_change import ENABLE, ENTRY, OPEN
from test_usb_replay import bundle, run, v, verify_v33


def startup(r, point, profile, role):
    ports, probes = [], []
    pulse, control = recovery.pulse, recovery.control
    origin = 44890 if profile == "ack" else 44900

    def tick(machine, ms, *args, **kwargs):
        pulse(machine, ms, *args, **kwargs)
        if profile != "ack" and ms == origin+100:
            context = machine.cpu.context_save()
            ports.append(register(machine, role))
            probes.append(missed_irq(machine, ports[0]))
            machine.cpu.context_restore(context)
            recovery.blocked(machine, semaphore(machine, 2*machine.load(0x46b4)))

    def deliver(machine, frame):
        if not ports:
            ports.append(register(machine, role))
        high = 30 if profile == "late" else 0
        release(machine, ports[0], frame, high)
        probes.append(high+1)

    def observe(machine, active):
        start = origin+{"late": 440, "missing": 330, "ack": 220}[profile]
        for offset in range(10, 1010, 10):
            pulse(machine, start+offset)
            recovery.check_usb(machine)
            v.require(machine.load(CURRENT) == IDLE and machine.load(QUEUE) == WORKER
                      and machine.load(DONE+8) == 1, "suspended with driver waiting")
        control(machine, active)

    with patch.object(recovery, "seed", seed), patch.object(recovery, "wake", deliver), \
            patch.object(recovery, "pulse", tick), patch.object(recovery, "control", observe):
        result = recovery.trial(r, point, profile, idle, RETURN)
    v.require(probes == {"late": [31, 31], "missing": [31], "ack": [1]}[profile]
              and result == ("peer" if profile == "missing" else "returned"), "peer path")
    return result


def enable(r, credit):
    r.code.extend([*SUBMIT, (POST, POST+4), (TAKE, TAKE+4),
                   (OPEN, ENTRY), (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30),
                   (0xfe49d7cc, 0xfe49d7fe), (0xfe49d83a, 0xfe49d86c),
                   (0xfe310fe8, 0xfe311000), (0xfe49d67a, 0xfe49d680),
                   (0xfe31117e, 0xfe3111ee), (ENABLE, 0xfe310d4e), (0xfe49d738, 0xfe49d782)])
    v.require(r.load(CURRENT) == CLIENT and not r.load(RECORD+32) and r.load(DONE+8) == 1,
              "before client dispatch")
    # Preserve the V250 client wait configuration in both arms. Only the
    # comparator removes the credit left by the setup worker.
    r.cpu.mem_write(CLIENT+60, bytes([128, 1]))
    if not credit:
        r.store(DONE+8, 0)
    visits = []

    def record(cpu, addr, *_):
        visits.append((addr, cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1]),
                       r.load(CURRENT), r.load(QUEUE), r.load(DONE+8)))

    for pc in (recovery.BUILDER, POST, TAKE):
        r.cpu.ctl_remove_cache(pc, pc+4)
        r.cpu.hook_add(UC_HOOK_CODE, record, begin=pc, end=pc)
    calls = [*constructor(r), (LOG, (49, 1), 0), post(r, 22)[0]]
    if not credit:
        now = 1000*r.load(recovery.CLOCK)+r.load(recovery.CLOCK+4)//1000000
        v.require(46000 < now < 47000, "continued clock")
        calls.extend([timer_origin(r, now), (PROGRAM, stamp(now+10000), 0)])
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls)]
    until(r, DECODE+1, LOOP if credit else SWITCH, *calls)
    v.require(visits == [(recovery.BUILDER, 22, 0, CLIENT, WORKER, credit),
                         (POST, OTHER, OUT, CLIENT, WORKER, credit),
                         (TAKE, SIGNAL, 10000, CLIENT, 0, credit)]
              and [r.load(OUT+i) for i in (0, 4, 8)] == [22, 0, 0]
              and not r.load(QUEUE) and r.load(RECORD+32) == FRESH and r.load(FRESH+64) == 42,
              "client submitted driver command 22 before taking the completion")
    if credit:
        order(r, CLIENT, WORKER)
        v.require(r.load(CURRENT) == CLIENT and not r.load(DONE+8) and not r.load(HEAD)
                  and r.load(RECORD+36) == 1, "enabled before driver runs")
        until(r, LOOP+1, SWITCH, TRACE)
    else:
        v.require(r.load(DONE) == CLIENT and r.load(HEAD) == CLIENT+40
                  and r.load(DONE+8) == 0xffffffff and not r.load(RECORD+36), "client waits")
    return visits


def dispatch(r, worker, credit):
    order(r, WORKER)
    # The worker restore also saves the client that is switching out.
    sp, client_lr = r.cpu.reg_read(UC_ARM_REG_SP), r.cpu.reg_read(UC_ARM_REG_LR)
    lr = restore(r, WORKER, worker)
    v.require(r.load(CLIENT+80) == sp-64 and r.load(sp-12) == client_lr, "saved client")
    waiting = {CLIENT: (sp, client_lr, bytes(r.cpu.mem_read(sp-64, 64)))}
    until(r, lr, DECODED)
    v.require(r.cpu.reg_read(UC_ARM_REG_R7) == 22, "worker read command 22")
    r.code = [(a, b) for a, b in r.code if not a <= FREE < b]
    until(r, DECODED+1, CASE22, (FREE, (OUT,), 0))
    until(r, CASE22+1, START)
    v.require(r.load(DRIVER+8) == 1 and r.load(RECORD+36) == credit
              and r.load(DONE+8) == (0 if credit else 0xffffffff), "driver enable entry")
    return waiting


def complete(r, credit, waiting):
    # Supply an idle bus and a successful registration. Continue through the
    # same driver's give, keeping the client on its original wait or receive.
    for page in (MASK & ~4095, CONTROL & ~4095):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.store(MASK, 0x855)
    r.store(MODE, 0)
    r.store(CONTROL, 0)
    r.code.extend([(START, 0xfe49ddf0), (SCAN, 0xfe49de54)])
    calls = [(0xfe52a4cc, (49,), 0), (ENTER, (), 7), (LEAVE, (7,), 0),
             (ACCESS, (WRITE, 10, 8), 0), (ACCESS, (WRITE, 8, 0x2001), 0),
             (ENTER, (), 5), (LEAVE, (5,), 0)]
    for index in range(31):
        calls.extend([(ACCESS, (READ, index, 0), 0), (LOG, (49, 1), 0)])
    calls.extend([(ACCESS, (READ, 24, 0), 0), (LOG, (49, 1), 0),
                  (INSTALL, (None, 170, ISR+1, 0), 0)])
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls)]
    until(r, START+1, COMPLETE, *calls)
    v.require(r.load(MASK) == 0x55 and r.load(MODE) == 0x80004c
              and r.load(CONTROL) == 60 and r.load(DRIVER+20) == SIGNAL, "scan and install")
    until(r, COMPLETE+1, NEXT)
    v.require(r.load(CURRENT) == WORKER and not r.load(DONE) and r.load(DONE+8) == credit
              and r.load(RECORD+36) == credit and r.load(HEAD) == (0 if credit else CLIENT+40),
              "fresh credit or direct wake")
    until(r, NEXT+1, SWITCH)
    if not credit:
        lr = restore(r, CLIENT, waiting)
        r.code = [(a, b) for a, b in r.code if not a <= REARM < b]
        until(r, lr, LOOP, (REARM, (0, 0), 0))
        until(r, LOOP+1, SWITCH, TRACE)
    v.require(r.load(QUEUE) == WORKER and r.load(Q) == CLIENT and r.load(CURRENT) == IDLE
              and r.load(DONE+8) == credit and not r.load(HEAD) and r.load(RECORD+36) == 1,
              "both waiting after enable")


def trial(r, point, profile, role, credit):
    worker = {}
    release_usb = stage.release_usb

    def park(machine, *args):
        release_usb(machine, *args)
        context = machine.cpu.context_save()
        save(machine, WORKER, STACK-8192, worker)
        machine.cpu.context_restore(context)

    with patch.object(stage, "release_usb", park):
        result, saved = frames(r, lambda: startup(r, point, profile, role))
    publish(r, saved, 76)
    decode(r, saved, 14 if result == "peer" else 16)
    visits = enable(r, credit)
    waiting = dispatch(r, worker, credit)
    complete(r, credit, waiting)
    v.require(len(visits) == 3, "no further driver submission or wait")
    if result == "peer":
        recovery.blocked(r, semaphore(r, 2*r.load(0x46b4)))
    return result


if __name__ == "__main__":
    run("v1100", recovery.exercise, [], "64 resource queue checks before paired driver completions")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for profile in ("ack", "late", "missing"):
            for role in (0, 1):
                for credit in (0, 1):
                    result = trial(Replay(rom), point, profile, role, credit)
                    print("PASS: paired", point, profile, role, credit, result, "driver 22", credit)
