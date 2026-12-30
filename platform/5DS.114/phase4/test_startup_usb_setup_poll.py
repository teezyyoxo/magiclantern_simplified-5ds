# SPDX-License-Identifier: GPL-2.0-or-later
"""V83. Count the setup channel poll batches, line checks and sleeps."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_usb_access_budget import BLOCK, LEVEL, LOG, setup
from test_startup_usb_setup_budget import SLEEP
from test_startup_usb_status import ACCESS, PIN, READ
from test_usb_replay import bundle, run, v, verify_v33

WAIT, LINE, TABLE = 0xfe49e114, 0xfe310cac, 0x52f0
POLL_CODE = [(WAIT, 0xfe49e1a0), (LINE, LINE+22), (PIN, PIN+14)]


def prepare(r):
    setup(r)
    r.store(TABLE+20, LEVEL)
    r.code = POLL_CODE.copy()


def exercise(r):
    prepare(r)
    for index, mask in ((29, 1), (29, 2), (29, 4), (13, 0x1000)):
        args = (READ, index, 0, mask, BLOCK)
        r.store(BLOCK, 7)
        r.store(LEVEL, 0)
        Replay.call(r, WAIT+1, args, 0, (LOG, (0, 3), 0))
        v.require(r.load(BLOCK) == 1, "disabled before read")
        r.store(LEVEL, 1 << 16)
        for wrong in (0, 0xffff ^ mask):
            value = mask | 0x8000
            Replay.call(r, WAIT+1, args, value, (ACCESS, args[:3], wrong),
                        (ACCESS, args[:3], value), (LOG, (0, 1, None, None, value), 0))
            v.require(r.load(BLOCK) == 0, "mask matched")


def batches(rom):
    # Only observe service entries for the long runs. The stock helper
    # executes both counters, all pin reads and every mask comparison.
    r = Replay(rom)
    prepare(r)
    cpu = r.cpu
    cpu.hook_del(r.step_hook)

    def service(cpu, pc, size, data):
        nonlocal count, sleeps
        value = 0
        if pc == ACCESS:
            count += 1
            if count % 10000 == 1:
                v.require(tuple(cpu.reg_read(x) for x in REGS[:3]) == (READ, 29, 0), "read")
            if count == drop:
                r.store(LEVEL, 0)
            if count == match:
                value = 6
        elif pc == SLEEP:
            sleeps += 1
            v.require(cpu.reg_read(REGS[0]) == 20 and count == sleeps*10000, "batch delay")
        else:
            logs.append(cpu.reg_read(REGS[1]))
        cpu.reg_write(REGS[0], value)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    for pc in (ACCESS, SLEEP, LOG):
        cpu.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
    for match, drop, reads, pauses, expected in (
            (10000, 0, 10000, 0, [1]), (10001, 0, 10001, 1, [1]),
            (0, 37, 10000, 0, [3]), (0, 0, 5000000, 500, [])):
        count, sleeps, logs = 0, 0, []
        r.store(BLOCK, 7)
        r.store(LEVEL, 1 << 16)
        Replay.call(r, WAIT+1, (READ, 29, 0, 2, BLOCK), 6 if match else 0, limit=reads*16+200)
        v.require((count, sleeps, logs, r.load(BLOCK)) == (reads, pauses, expected, int(not match)),
                  "read and sleep totals")
        print("PASS: reads", count, "requested ms", sleeps*20, "failure", r.load(BLOCK))


if __name__ == "__main__":
    run("v83", exercise, [], "768 channel and handshake controls")
    batches(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
