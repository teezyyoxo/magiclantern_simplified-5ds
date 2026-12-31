# SPDX-License-Identifier: GPL-2.0-or-later
"""V631–640. Compare UI lock ownership and the two direct reboot property callers."""
from pathlib import Path
import sys

from test_startup_reboot_dialog import (DIALOG, KEY, LOG, REBOOT, SET, Replay, bundle, fresh,
                                        reboot, run, v, verify_v33)
from test_startup_usb_decision import OFF, ON, PROPERTY
from test_startup_usb_power_gui import PROP, page

VERSION, COMMAND, WORD = 0x16c04, 0x115800, 0x115900
OWNER, MASK, SOURCE = 0xd0fc, 0xd144, 0x4bac
NOTICE, REQUIRED = 0x1000012a, 0x17f
CALLBACK = 0xfe6a0fa1
# Both services stay outside the replay. No boot information is accessed.
PREPARE = [(0xfe5f01d8, (), 0), (0xfe5f01ac, (), 0)]
NORMAL = (LOG, (131, 3), 0)
CASES = ("exact", "superset", "missing", "source", "status", "owner", "other",
         "power", "usb-on", "usb-off", "repeated", "busy", "unchanged", "setter-error")


def setter(r, key, value, result=0):
    def observe(ident, data, size):
        v.require(r.load(data) == value, "property argument")
        return result

    return SET, (key, None, 4), observe


def prepare(r):
    for addr in (0x9000, VERSION):
        page(r, addr)
    r.code = [(0xfe6a0fa0, 0xfe6a11e8), (0xfe6a157c, 0xfe6a1602),
              (0xfe4756c6, 0xfe475718), (0xfe4757aa, 0xfe4757c0),
              (0xfe48688c, 0xfe486960), (0xfe4882b4, 0xfe4882c4), (0xfe487f6e, 0xfe487f70),
              (REBOOT, REBOOT+28), (0xfe14142e, 0xfe141442), (0xfe25d7e6, 0xfe25d7f8),
              (0xfe3d868c, 0xfe3d86ce)]
    r.store(VERSION, DIALOG)
    for a in (VERSION+8, VERSION+12, OWNER, MASK):
        r.store(a, 0)
    r.store(SOURCE, 0x41)


def version(r, case):
    prepare(r)
    if case == "busy":
        r.store(OWNER, DIALOG+32)
    if case == "unchanged":
        r.store(MASK, REQUIRED)
    posted = case not in ("busy", "unchanged")
    steps = [NORMAL, (0xfe3d4f68, (), 0), NORMAL]
    if posted:
        steps.append(setter(r, PROPERTY, 0x4100017f, 9 if case == "setter-error" else 0))
    # A supplied item 4 with no extra data takes the affirmative branch.
    Replay.call(r, CALLBACK, (DIALOG, 0, 4, 0, 0), 0, *steps)
    v.require(r.load(VERSION+8) == r.load(VERSION+12) == 1, "dialog state")
    if case == "busy":
        v.require(r.load(OWNER) == DIALOG+32 and not r.load(MASK), "busy owner")
        return
    v.require(r.load(OWNER) == DIALOG and r.load(MASK) == REQUIRED, "acquired UI lock")
    if case in ("unchanged", "setter-error"):
        return
    if case == "repeated":
        Replay.call(r, CALLBACK, (DIALOG, 0, 4, 0, 0), 0)
    if case == "owner":
        r.store(OWNER, DIALOG+32)
    event = PROP if case == "power" else NOTICE
    key = KEY if case == "other" else PROPERTY
    reply = {"missing": 0x4100017e, "source": 0x4200017f, "superset": 0x4100ffff,
             "status": 0x4101017f, "usb-on": ON, "usb-off": OFF}.get(case, 0x4100017f)
    r.store(WORD, key)
    r.store(WORD+4, reply)
    accepted = case in ("exact", "superset", "repeated")
    steps = []
    if case == "power":
        steps.append((0xfe4811d4, (PROP,), 0))
    elif case != "other":
        steps.append((LOG, (131, 3, None, reply), 0))
        if accepted:
            steps.extend([(0xfe47f4be, (2,), 0), *PREPARE, *reboot(r)])
        if case == "status":
            steps.extend([(LOG, (131, 6), 0), NORMAL, setter(r, PROPERTY, 0x41000000),
                          (0xfe48915a, (), 0), (0xfe4890fc, (), 0), (0xfe6a0f7c, (), 0),
                          (0xfe489152, (), 0), (0xfe48910e, (), 0)])
    Replay.call(r, CALLBACK, (DIALOG, 0, event, 0, WORD), 1, *steps)
    v.require(r.load(OWNER) == (0 if accepted or case == "status" else
                               DIALOG+32 if case == "owner" else DIALOG)
              and r.load(MASK) == (0 if case == "status" else REQUIRED), "post-response owner")
    if case == "repeated":
        Replay.call(r, CALLBACK, (DIALOG, 0, event, 0, WORD), 1, NORMAL)
        v.require(not r.load(OWNER), "owner consumed once")


def direct(r, which, result):
    prepare(r)
    if which == "named":
        name, target = r.load(0xfe743a88), r.load(0xfe743a8c)
        v.require(bytes(r.cpu.mem_read(name, 10)) == b"FA_Reboot\0" and target == 0xfe14142f,
                  "named factory entry")
        Replay.call(r, target, (), 0, setter(r, KEY, 0, result))
        return
    target = r.load(0xfe9f766c)
    v.require(target == 0xfe25d7e7, "table wrapper")
    r.cpu.mem_write(0x9cc8, bytes(6))
    r.store(COMMAND, 0)
    r.store(WORD+8, 77)
    Replay.call(r, target, (WORD, COMMAND), 77,
                (SET, (0x80030039, 0x9cc8, 6), result), setter(r, 0x80030024, 2, result),
                *PREPARE, setter(r, KEY, 0, result), (0xfe3f4500, (500,), 0))
    v.require(bytes(r.cpu.mem_read(0x9cc8, 6)) == bytes((1, 0, 0, 0, 0, 0)), "request byte")


def exercise(r):
    version(r, "exact")
    version(r, "usb-on")
    for source in ("named", "table"):
        direct(r, source, 0)


def sweep(rom):
    for case in CASES:
        version(fresh(rom), case)
        print("PASS: version", case, "reboots", int(case in ("exact", "superset", "repeated")))
    for source in ("named", "table"):
        for result in (0, 9):
            direct(fresh(rom), source, result)
            print("PASS: direct", source, "setter", result)


if __name__ == "__main__":
    run("v640", exercise, [], "64 version dialog comparisons and paired direct property requests")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
