# SPDX-License-Identifier: GPL-2.0-or-later
"""V1011–1020. Run the sequencer from the task trampoline to the idle restore boundary."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R4, UC_ARM_REG_SP

import test_startup_stage_consumer as stage
import test_startup_stage_fifth_consumer as fifth
import test_startup_stage_fifth_recovery as recovery
from test_startup_task_exit import (CURRENT, ENTRY, REGS, RESTORE, RETURN, SEQ, STOP, TRAMPOLINE,
                                    Replay, prepare, retired, row, until)
from test_usb_replay import bundle, run, v, verify_v33

TASK, TOP = stage.CONSUMER, stage.STACK_TOP
PROFILES = ("tie", "late", "error", "ack", "missing", "held")


def seed(r, inbox, serial):
    # Enter from the trampoline with a separate 16-byte caller frame. The
    # original fixture schedules the sequencer explicitly between stages.
    stage.stage(r)
    stage.signal(r, 0x110)
    v.require(serial and r.load(inbox+16) >> 16 == 1 and not r.load(stage.DATA), "initial post")
    previous = r.load(CURRENT)
    stage.page(r, TOP)
    r.store(CURRENT, TASK)
    r.store(TASK+12, ENTRY)
    r.store(TASK+16, SEQ)
    r.cpu.reg_write(UC_ARM_REG_SP, TOP+16)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.code.append((TRAMPOLINE-1, RETURN-1))
    until(r, TRAMPOLINE, ENTRY-1)
    v.require(r.cpu.reg_read(UC_ARM_REG_LR) == RETURN and r.cpu.reg_read(REGS[0]) == SEQ
              and r.cpu.reg_read(UC_ARM_REG_SP) == TOP, "OS entry")
    stage.advance(r, ENTRY, 0, (0xfe0efe0c, (0, 0, 0), 0))
    saved = r.cpu.context_save()
    r.store(CURRENT, previous)
    stage.signal(r, 8)
    v.require(r.load(inbox+16) == 10 and r.load(SEQ+32) == 0x200, "first stage")
    return saved


def finish(r, profile):
    with patch.object(fifth, "STOP", RETURN-1):
        fifth.terminal(r, int(profile == "late"), int(profile == "error"))
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == TOP and r.cpu.reg_read(UC_ARM_REG_R4) == TASK
              and r.load(TOP+12) == STOP+1, "original trampoline frame")
    recovery.order(r, TASK)
    recovery.check_usb(r)
    prepare(r, TASK, False, False, TOP+16-0x2800)
    # The fixture uses indefinitely blocking receives with no armed task timer.
    v.require(not r.load(0x468c) and not r.load(0x4690), "idle timer list")
    r.cpu.mem_write(TASK+61, bytes([1]))
    until(r, RETURN, RESTORE)
    retired(r, TASK, recovery.bulk.IDLE, False)
    v.require(not any(r.cpu.mem_read(row(), 8)), "sequencer unlinked")
    recovery.check_usb(r)


def trial(r, point, profile, final=finish):
    exits = []

    def observe(machine, name):
        final(machine, name)
        exits.append(name)

    with patch.object(recovery, "seed", seed):
        outcome = recovery.trial(r, point, profile, observe, RETURN)
    expected = {"missing": "peer", "held": "property"}.get(profile, "returned")
    v.require(outcome == expected and exits == ([profile] if expected == "returned" else []),
              "exit only after completion")
    return outcome


if __name__ == "__main__":
    run("v1020", recovery.exercise, [], "64 resource comparisons before task retirement")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for profile in PROFILES:
            result = trial(Replay(rom), point, profile)
            print("PASS: retirement", point, profile, result, "explicit only")
