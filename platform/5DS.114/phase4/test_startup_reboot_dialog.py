# SPDX-License-Identifier: GPL-2.0-or-later
"""V601–610. Identify the two event 6 callbacks and their dialog owners."""
from pathlib import Path
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE

from test_services import Replay
from test_startup_reset import REBOOT
from test_usb_replay import bundle, run, v, verify_v33

LOG, SET, KEY = 0xfe3f4530, 0xfe465ce2, 0x80010003
MANAGER, TASK, DIALOG, WINDOW = 0xda6c, 0x115000, 0x115100, 0x115300
CREATE, CONTROL, DISPATCH = 0xfe48ccfa, 0xfe48c779, 0xfe61aef1
# Start, callback, handle, message resource, text selector, close routine.
APPS = {
    "flash": (0xfe72efab, 0xfe72eef3, 0x19ffc, 0xfa1, 0xfe72f026, 0xfe72eed0),
    "lens": (0xfe737ee1, 0xfe737e3b, 0x1a710, 0xfa0, 0xfe737f5c, 0xfe737e18),
}


def fresh(rom):
    r = Replay(rom)
    r.cpu.mem_map(0x4000, 0x18000, UC_PROT_READ | UC_PROT_WRITE)
    r.cpu.mem_write(0x4000, rom[0xeaa720:0xeaa720+0x16770])
    return r


def init_gui(r):
    if not any(lo <= 0x19000 <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0x19000, 4096, UC_PROT_READ | UC_PROT_WRITE)
    for addr in (0xda9c, 0xdbd8):
        r.store(addr, r.load(0xfeeaa720+addr-0x4000))


def create(r, app, failed=False):
    init_gui(r)
    start, callback, handle, resource, select, close = APPS[app]
    r.code = [(close, select), (REBOOT, REBOOT+28)]
    r.store(handle, 0)
    r.store(handle+4, 0)
    log = (LOG, (0x83, 3), 0)
    if failed:
        Replay.call(r, start, (0,), 7, log, (CREATE, (0, 0, callback, 0xd3, 0), 7),
                    (LOG, (0x83, 6, None, 7), 0))
        v.require(r.load(handle) == 7 and not r.load(handle+4), "failed creation")
        return
    # Supply a fresh allocation, a window and an empty controller list.
    r.cpu.mem_write(TASK, bytes(0x400))
    r.store(MANAGER, 0x42)
    r.store(MANAGER+8, 0)
    r.store(WINDOW, r.load(0xdbd8))
    r.code.extend([(CREATE, 0xfe48cef2), (0xfe61afa2, 0xfe61b01a), (0xfe61af00, 0xfe61af02)])
    Replay.call(r, start, (0,), 0, log, (0xfe2bd6d0, (12, 1), 0), (0xfe2bd786, (1,), 0),
                (0xfe45e9a8, (0x110,), DIALOG), (0xfe61b3bc, (), 0), (0xfe61b3c2, (), 0),
                (0xfe4887f0, (0, 0, 10, 10), WINDOW), (0xfe2bd754, (1,), 0),
                (0xfe45e9a8, (24,), TASK), (0xfe3f4328, (0x42, 0), 0),
                (0xfe3f4330, (0x42,), 0), (0xfe61aef0, (TASK, 0x802, 0, 0), 0),
                (0xfe61b480, (0, TASK), 0), (0xfe2bd754, (0,), 0),
                (0xfe481b40, (None, DIALOG), 0x80), (0xfe30533e, (None, None, DIALOG), 0x90),
                (0xfe30b276, (0xd3,), 0), (LOG, (), 0), (0xfe481b8a, (), 0),
                (0xfe30b084, (DIALOG, 0xd3), 0), (0xfe61b438, (), 0),
                (0xfe2bd786, (0,), 0), (0xfe2bd6d0, (12, 0), 0),
                (0xfe48b748, (DIALOG, 12, resource, 3), 0), (0xfe48d4fa, (DIALOG, 6), 0),
                (select, (0,), 0), (0xfe48cef2, (DIALOG,), 0), (0xfe47f4be, (2,), 0),
                (0xfe4756c6, (0x17b, DIALOG), 0))
    v.require(r.load(handle) == DIALOG and r.load(handle+4) == 1 and r.load(MANAGER+8) == TASK
              and r.load(TASK) == CONTROL and r.load(TASK+4) == DIALOG
              and r.load(DIALOG+0x3c) == TASK and r.load(DIALOG+0x64) == callback,
              "application, controller and dialog binding")


def reboot(r, result=0):
    def observe(key, ptr, length):
        v.require(r.load(ptr) == 0, "reboot property value")
        return result

    return [(LOG, (131, 3, 0xfe47f790), 0), (SET, (KEY, None, 4), observe)]


def confirm(r, app, result=0):
    calls = [(LOG, (131, 3, 0xfe72f14c if app == "flash" else 0xfe738078), 0)]
    if app == "flash":
        calls.append((0xfe5be9c0, (0,), 0))
    return calls + reboot(r, result)


def trial(r, app, event, result=0):
    create(r, app, event == 0)
    if not event:
        return
    handle = APPS[app][2]
    if event == 6:
        calls = confirm(r, app, result)
    else:
        calls = [(LOG, (131, 3), 0)]
        if app == "flash":
            calls.append((0xfe5be9c0, (0,), 0))
        if event == 0x804:
            calls.append((0xfe47f4be, (1,), 0))
        calls.append((0xfe4756c6, (0, 0), 0))
        if event == 0x805:
            calls.extend([(LOG, (131, 3), 0), (0xfe48c2a0, (DIALOG,), 0),
                          (0xfe47f4be, (1,), 0)])
    Replay.call(r, r.load(DIALOG+0x64), (DIALOG, 0, event, 0, DIALOG), int(event == 0x804), *calls)
    v.require((r.load(handle), r.load(handle+4)) == ((DIALOG, 1) if event == 6 else (0, 0)),
              "dialog state after callback")


def exercise(r):
    for app in APPS:
        trial(r, app, 6)


def sweep(rom):
    for app in APPS:
        for event, result in ((0, 0), (6, 0), (6, 9), (0x804, 0), (0x805, 0)):
            trial(fresh(rom), app, event, result)
            print("PASS: dialog", app, hex(event), "setter", result if event == 6 else "unused")


if __name__ == "__main__":
    run("v610", exercise, [], "64 paired flash and lens completion dialog callbacks")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
