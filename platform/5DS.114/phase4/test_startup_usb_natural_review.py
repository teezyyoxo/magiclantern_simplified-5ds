# SPDX-License-Identifier: GPL-2.0-or-later
"""V300. Track the client diagnostic independently of the setup manager."""
from unicorn import UC_HOOK_CODE

from test_services import REGS
from test_startup_report import ERROR_KEY, HANDLER, LOG, PM_TASK, STAGE
from test_startup_usb_gate_release import FLAG, IDLE, PACKET, PROPERTY, QUEUE, segment, state
from test_startup_usb_gate_review import OTHER, POST, SIGNAL, TAKE
from test_startup_usb_dispatch import GIVE, SIGNAL as RELEASE
from test_startup_usb_natural_pair import (CLIENT, CURRENT, DONE, HEAD, RECORD, REPORT, SWITCH,
                                          WORKER, decide, service)
from test_startup_usb_natural_result import retired
from test_startup_usb_natural_route import activate
from test_startup_usb_natural_wait import MANAGER, MANAGER_Q
from test_usb_replay import run, v


def events(r, scenario):
    trace = []

    def observe(cpu, pc, size, _):
        a, b = [cpu.reg_read(reg) for reg in REGS[:2]]
        if pc == POST and a == OTHER:
            trace.append(("post", r.load(b)))
        elif pc != POST and a == SIGNAL:
            count = r.load(DONE+8)
            trace.append(("take" if pc == TAKE else "give", -1 if count == 0xffffffff else count))

    hooks = []
    try:
        for pc in (POST, TAKE, GIVE, RELEASE):
            r.cpu.ctl_remove_cache(pc, pc+4)
            hooks.append(r.cpu.hook_add(UC_HOOK_CODE, observe, begin=pc, end=pc))
        scenario(r)
    finally:
        for hook in hooks:
            r.cpu.hook_del(hook)
    return trace


def compare(r):
    # Each count is sampled immediately before the service runs.
    v.require(events(r, retired) == [
        ("post", 24), ("take", 0), ("give", -1),
        ("post", 22), ("take", 0), ("give", -1), ("post", 21),
        ("post", 27), ("take", 0), ("give", -1),
        ("post", 23), ("take", 0), ("give", -1),
    ], "on-time sequence")
    v.require(events(r, activate) == [
        ("post", 24), ("take", 0), ("give", 0),
        ("post", 22), ("take", 1), ("post", 21), ("give", 0),
        ("post", 27), ("take", 1),
        ("post", 23), ("take", 0), ("give", -1), ("give", 0),
    ], "explicit resume sequence")


def exercise(r):
    if any(a <= FLAG <= b for a, b, _ in r.cpu.mem_regions()):
        r.store(FLAG, 0)
    compare(r)
    r.store(FLAG, 0)
    decide(r, False)
    caller = r.cpu.context_save()
    # The V249 handler fixture now resolves the reporting client as task one.
    r.code.extend([(0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa), *HANDLER])
    r.store(0x5c78, 0)
    r.store(FLAG, 0)
    r.store(0x511c, PROPERTY)
    r.store(PROPERTY+4, PM_TASK)
    r.code.extend([(0xfe465a94, 0xfe465ab8), (0xfe465b5a, 0xfe465b5e)])
    r.cpu.ctl_remove_cache(0xfe0efa0c, 0xfe0efa14)
    segment(r, 0xfe0efa07, 0xfe0efa0c, [])
    v.require(r.load(0x5c78) == 0xfe0eef6b, "handler registration")
    r.cpu.context_restore(caller)
    r.store(0x467c, CLIENT)
    r.store(0x46b0, 1)
    r.store(CLIENT+64, 1)

    def name(task, dest):
        r.store(dest, r.load(0xfe741e48))
        return 0

    def copy(dest, src, size):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, size)))
        return dest

    calls = [(0xfe3f4438, (2, None), name), (0xfe465788, (), 0), *[(LOG, (139, 6), 0)]*3,
             (0xfe3f4510, (16,), PACKET), (0xfe3f4528, (PACKET+12, None, 4), copy),
             (STAGE, (PM_TASK, PROPERTY, 6, PACKET, 16), 0), (0xfe52ba7a, (None,), 0),
             (0xfe595676, (None, None), 0), (LOG, (139, 6), 0),
             (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0)]
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls)]
    segment(r, REPORT+1, SWITCH, calls)
    v.require(r.load(CURRENT) == IDLE and r.cpu.mem_read(CLIENT+73, 1)[0] == 2
              and r.load(FLAG) == 1 and [r.load(PACKET+i) for i in range(0, 16, 4)]
              == [1, ERROR_KEY, 4, 29], "client suspended")
    for ms in (10021, 15000, 30000, 180000):
        service(r, ms, IDLE)
        v.require(r.load(QUEUE) == WORKER and r.load(MANAGER_Q) == MANAGER
                  and r.cpu.mem_read(CLIENT+73, 1)[0] == 2 and not r.load(HEAD)
                  and r.load(DONE+8) == 1 and not r.load(RECORD+36)
                  and state(r) == (2, 2, 2, 0), "no independent return from timer service")


if __name__ == "__main__":
    run("v300", exercise, [], "128 complete command traces, 64 enable diagnostics and 256 later timer checks")
