# SPDX-License-Identifier: GPL-2.0-or-later
"""V89. Collect actual setup sleep requests through two exhausted waits."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_usb_access_budget import ACCESS, DRIVER, GIVE, LOG, READ, accesses
from test_startup_usb_flag_owners import BUS
from test_startup_usb_setup_budget import CONTROL, ENTRY, LEVEL, SLEEP, start
from test_startup_usb_setup_chain import configure, exercise
from test_startup_usb_setup_poll import LINE, PIN, WAIT
from test_startup_usb_setup_receive import RECEIVE
from test_startup_usb_setup_send import SEND
from test_usb_replay import bundle, run, v, verify_v33


def trace(rom, both):
    r = Replay(rom)
    configure(r)
    cpu = r.cpu
    cpu.hook_del(r.step_hook)
    channel, steps, delays = None, [], []

    def enter(cpu, pc, size, data):
        nonlocal channel
        if pc == WAIT:
            mask = cpu.reg_read(REGS[3])
            v.require(mask == (1, 4)[len(steps)], "channel order")
            channel = mask
            steps.append([mask, 0, 0])
        else:
            channel = None

    def service(cpu, pc, size, data):
        if channel and pc == ACCESS:
            steps[-1][1] += 1
            if steps[-1][1] % 10000 == 1:
                v.require(tuple(cpu.reg_read(x) for x in REGS[:3]) == (READ, 29, 0), "channel")
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
        elif channel and pc == SLEEP:
            steps[-1][2] += 1
            v.require(steps[-1][1] == steps[-1][2]*10000, "batch")
            sleep(cpu.reg_read(REGS[0]))
            if not both and channel == 1 and steps[0][2] == 500:
                r.store(LEVEL, 0)
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
        else:
            r.step(cpu, pc, size, data)

    def sleep(ms):
        v.require(ms == 20, "sleep length")
        delays.append(ms)
        return 0

    def restore(*args):
        r.store(LEVEL, 1 << 16)
        return 0

    calls = [(SLEEP, (20,), sleep), (BUS, (CONTROL, 4, 1), 0), (BUS, (CONTROL, 4, 17), 0),
             (0xfe311b20, (), 0)]
    for pc, args, result in start(r, False):
        if pc == RECEIVE and not both:
            calls.append((LOG, (0, 3), restore))
        if pc not in (SEND, RECEIVE, LINE, PIN):
            calls.append((pc, args, result))
    calls.extend([(0xfe311b44, (), 0), (SLEEP, (20,), sleep)])
    calls.extend((ACCESS, (op, reg-0x81, value), result)
                 for op, reg, value, result in accesses(2, 0))
    calls.append((GIVE, (55,), 0))
    for pc in (WAIT, 0xfe49c92e, 0xfe49ca5c):
        cpu.hook_add(UC_HOOK_CODE, enter, begin=pc, end=pc)
    for pc in {row[0] for row in calls}:
        cpu.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
    Replay.call(r, ENTRY, (), 0, *calls, limit=140000000)
    v.require(steps == [[1, 5000000, 500], [4, 5000000 if both else 0, 500 if both else 0]]
              and sum(delays) == (20040 if both else 10040)
              and r.load(DRIVER+28) == 2 and r.load(DRIVER) == 1, "setup and final state")
    print("PASS: channel mask, reads, sleeps", steps, "requested ms", sum(delays))
    return tuple(delays)


if __name__ == "__main__":
    run("v89", exercise, [], "64 stopped receives before the extended wait checks")
    image = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for both in (False, True):
        trace(image, both)
