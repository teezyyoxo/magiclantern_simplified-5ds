# SPDX-License-Identifier: GPL-2.0-or-later
"""V111. Distinguish selector changes from clearing the current mode."""
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from test_services import Replay
from test_startup_usb_access_budget import setup
from test_startup_usb_setup_poll import TABLE
from test_usb_replay import run, v

READ_MODE, SET_MODE = 0xfe31161e, 0xfe311624
RESET, DROP = 0xfe310d4e, 0xfe310d6c
ALT_STOP, USB_STOP = (0xfe3240f6, (), 0), (0xfe49d782, (), 0)


def state(r):
    return tuple(r.load(TABLE+i) for i in (0, 4, 8, 12))


def seed(r, values):
    for i, value in enumerate(values):
        r.store(TABLE+4*i, value)


def watch(r, events):
    def record(cpu, access, addr, size, value, data):
        events.append((cpu.reg_read(UC_ARM_REG_PC), addr-TABLE, size, value))
    return r.cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=TABLE, end=TABLE+15)


def exercise(r):
    setup(r)
    r.code = [(READ_MODE, SET_MODE+6), (RESET, 0xfe310d94)]
    events = []
    hook = watch(r, events)
    try:
        for mode in (0, 1, 2):
            seed(r, (0, 2, 2, 1))
            events.clear()
            Replay.call(r, SET_MODE+1, (mode,), None)
            Replay.call(r, READ_MODE+1, (), mode)
            v.require(state(r) == (mode, 2, 2, 1) and events == [(SET_MODE+2, 0, 4, mode)],
                      "only selector written")
            for entry, args, calls, fields in (
                    (DROP, (1,), [ALT_STOP], (0, 2, 0)),
                    (DROP, (2,), [USB_STOP], (0, 0, 1)),
                    (RESET, (), [ALT_STOP, USB_STOP], (0, 0, 0))):
                seed(r, (mode, 2, 2, 1))
                events.clear()
                Replay.call(r, entry+1, args, None, *calls)
                v.require(state(r) == (mode, *fields) and all(e[1] for e in events), "retained selector")
    finally:
        r.cpu.hook_del(hook)


if __name__ == "__main__":
    run("v111", exercise, [], "192 selector writes and 576 release controls")
