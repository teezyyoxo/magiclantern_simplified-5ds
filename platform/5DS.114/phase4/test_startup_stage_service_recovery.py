# SPDX-License-Identifier: GPL-2.0-or-later
"""V891–900. Follow the service completions while the USB manager is suspended."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP, Replay
from test_startup_stage_consumer import CONSUMER, seed
from test_startup_stage_file_completion import (DRIVE, FILE, FILE_CODE, FILE_STATE, FM, LOG3, MATCH,
                                                SET, body, park)
from test_startup_stage_service_fifo import CALL
from test_startup_stage_natural_order import (AGAIN, LOG, SEQ, USB, arrival, drain, post,
                                              preserve_file, stage_three, stage_two, transport)
from test_startup_stage_usb_recovery import (AFTER, BUILDER, CLOCK, CURRENT, LINE_ID, MSG,
                                             POWER_TASK, PROP, RESOURCE, RESUME, RESUME_CODE,
                                             STAGES, SWITCH, begin, bulk, check_usb, clock_setup,
                                             complete, consume, pulse, stalled, timeout, until,
                                             vector, waiting)
from test_startup_usb_priority_ties import order
from test_usb_replay import bundle, run, v, verify_v33

PROFILES = ("tie", "between", "late", "absent", "held", "error", "ack", "present", "lookup",
            "release", "idle", "gates")


def overlap(r, stage, profile):
    seen, power, _ = waiting(r, stage)
    clock_setup(r)
    success = profile == "ack"
    origin = 44890 if success else 44900
    r.store(CLOCK, bulk.stamp(origin)[0])
    r.store(CLOCK+4, bulk.stamp(origin)[1])
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in
              (0xfe466168, 0xfe4661f4, 0xfe465ce2, 0xfe3f4428, 0xfe3f4278))]
    state = begin(r, False, 48, 2 if profile == "error" else 1)
    q, worker, actions, inbox = state[:4]
    context = seed(r, inbox, True)
    for ms in range(origin+10, origin+120, 10):
        wake = ms == origin+110
        pulse(r, ms, worker if wake else None, RESOURCE, post=wake)
    steps = consume(MSG)
    steps[2:2] = state[-1]
    until(r, worker[0]+1, SWITCH, *steps)
    v.require(r.load(q) == RESOURCE and actions == [RESOURCE]*2 and state[4] == state[5]
              and r.load(inbox+16) >> 16 == 1, "resource released index one")
    if success:
        vector(r, power)
        until(r, power[0]+1, bulk.REARM)
        until(r, 0xfe0f7955, AFTER)
        v.require(not r.cpu.reg_read(REGS[0]), "power acknowledged before expiry")
        complete(r)
    else:
        v.require(r.load(CURRENT) == POWER_TASK, "power runs at expiry")
        until(r, SWITCH+1, power[0])
        timeout(r, power, bulk.IDLE, 0)
    check_usb(r)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(USB+12) == 1
              and r.load(USB+24) == 0x20002, "live driver")
    r.cpu.context_restore(context)
    until(r, 0xfe0fceef, AGAIN-1)
    return inbox, seen


def release(r, frame):
    # Inject only the readiness input. Run the callback, direct handoff,
    # restored receive and the file action that owns the outstanding bit.
    ptr = 0x33f500
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (0, 15, 1, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, DRIVE, SWITCH, LOG3, (0x10ea, (16,), ptr))
    v.require(r.load(CURRENT) == FILE and r.load(SEQ+32) == 0x2000, "drive wake")
    until(r, SWITCH+1, frame[0])
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == frame[1], "drive frame")
    until(r, frame[0]+1, CALL, (0x1284, (ptr,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (FM, 6, 0, 1), "drive event")
    steps = [LOG3, (0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, 1), 0), LOG3]
    steps.extend((SET, (prop, None, 4), 0) for prop in
                 (0x80000020, 0x2010006, 0x2010000, 0x2010010, 0x2010015))
    steps.extend([*MATCH, (0xfe3fb3f6, (), 0)])
    v.require(body(r, steps) == FILE_STATE and r.load(FILE_STATE+28) == 2 and
              not r.load(SEQ+32) and r.load(FM+0xd0) == 1, "drive release")
    park(r, FILE, bulk.IDLE)
    return preserve_file(r)


def control(r, active):
    r.code.extend(RESUME_CODE)
    if active:
        saved = r.cpu.context_save()
        Replay.call(r, RESUME, (2,), 0)
        order(r, CONSUMER, bulk.MANAGER)
        v.require(r.load(CURRENT) == CONSUMER, "same priority retained consumer")
        # Separate control only. Supply a return from the index four callback
        # and let the consumer block on its next empty receive.
        r.cpu.context_restore(saved)
        until(r, 0xfe0fceef, SWITCH)
        v.require(r.load(CURRENT) == bulk.MANAGER, "manager turn after consumer blocks")
    else:
        r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
        r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
        r.cpu.reg_write(REGS[0], 2)
        until(r, RESUME, SWITCH)
        v.require(r.load(CURRENT) == bulk.MANAGER, "manager selected from idle")
    v.require(not bulk.suspended(r, bulk.MANAGER) and r.load(bulk.DONE+8) == 1,
              "separate explicit resume")


def trial(r, stage, profile):
    inbox, signals = overlap(r, stage, profile)
    events = []

    def log(cpu, pc, size, data):
        events.append(pc)

    for pc in (BUILDER, RESUME, 0xfe49d5b0, 0xfe0f11dc):
        r.cpu.hook_add(UC_HOOK_CODE, log, begin=pc, end=pc)
    position = {"between": 1, "late": 2}.get(profile, 0)
    deliveries = post(r, 15, position, gates=3 if profile == "gates" else 0)
    saved = r.cpu.context_save()
    present = profile in ("present", "release")
    if present:
        r.code.extend(FILE_CODE)
        Replay.call(r, DRIVE, (0, 1, 1, 0), None, LOG3)
        v.require(r.load(FM+0xcc) == 1, "presence input")
    drain(r, deliveries, position, present)
    frame = preserve_file(r)
    if profile != "absent":
        arrival(r)
    if profile == "release":
        frame = release(r, frame)
    r.cpu.context_restore(saved)
    mask = {"absent": 0x100000, "late": 0x80, "present": 0x2000, "gates": 0x4000}.get(profile, 0)
    v.require(r.load(SEQ+32) == mask and r.load(inbox+16) >> 16 == int(not mask),
              "file prerequisites")
    if not mask:
        mode = profile if profile in ("lookup", "held") else "last"
        mask = stage_two(r, inbox, mode)
    if not mask:
        stage_three(r, inbox, frame, True)
        r.code.append((0xfe0f11dc, 0xfe0f11e0))
        until(r, 0xfe0fce99, 0xfe0f11de, (LOG, (0, 5, None, None, 4), 0))
        v.require(r.load(SEQ+32) == 0x209000 and r.load(SEQ+28) == 5
                  and r.load(CURRENT) == CONSUMER, "next stage entry")
    expected = [] if mask else [0xfe49d5b0, 0xfe0f11dc]
    check_usb(r)
    if profile != "ack":
        stalled(r, 0)
    expected_signals = [("controller", PROP)]
    if profile == "ack":
        expected_signals.append(("completion", LINE_ID))
    v.require(events == expected and signals == expected_signals
              and r.load(USB+24) == 0x20002 and r.load(bulk.QUEUE) == bulk.WORKER,
              "no command, no resume and no queue replacement")
    if profile == "idle":
        # Same supplied return as in the positive control, before any resume.
        until(r, 0xfe0fceef, SWITCH)
        v.require(r.load(CURRENT) == bulk.IDLE and r.load(inbox) == CONSUMER
                  and events == expected, "consumer block alone returned to idle")
        check_usb(r)
    control(r, not mask and profile != "idle")
    v.require(events == expected+[RESUME], "explicit resume only")
    return mask


def exercise(r):
    transport(r, 2, False, "file")


def sweep(rom):
    for stage in STAGES:
        for profile in PROFILES:
            mask = trial(Replay(rom), stage, profile)
            print("PASS: recovery", stage, profile, hex(mask), "explicit only")


if __name__ == "__main__":
    run("v900", exercise, [], "64 service transport checks after storage status two")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
