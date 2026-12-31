# SPDX-License-Identifier: GPL-2.0-or-later
"""V621–630. Execute the registered class method for dialog template D3, item six."""
from pathlib import Path
import sys

from test_services import REGS
from test_startup_reboot_dialog import (APPS, DIALOG, MANAGER, TASK, Replay, bundle, confirm,
                                        create, fresh, run, v, verify_v33)
from test_startup_reboot_dispatch import DATA, DISPATCH, ITEM, MEDIA, PROP, WIDGET, focus, page

TABLE, TEMPLATE = 0xff9d91b8, 0xffa23f04
DEFAULTS, CLASS, INSTANCE = 0x116100, 0x116500, 0x116600
EVENT, METHOD = 0xfe5f7dfd, 0xfe1c9953
KEYS = (0x812, 0x81d, 0x823)


def resource(r):
    # Supply the candidate resource base and use the ROM directory lookup.
    r.store(0x51c0, TABLE)
    r.code.append((0xfe2d0ff8, 0xfe2d101c))
    Replay.call(r, 0xfe2d0ff9, (0xd3,), TEMPLATE)
    ptr = TEMPLATE+24+(r.load(TEMPLATE+8) >> 16)+56
    ids = {}
    for _ in range(r.load(TEMPLATE+4) >> 16):
        kind, count = r.load(ptr) & 65535, r.load(ptr) >> 16
        ident = r.load(ptr+4) & 65535
        v.require(ident not in ids, "duplicate item")
        ids[ident] = kind
        ptr += 16
        for _ in range(count):
            ptr += 4+(r.load(ptr) >> 24)
    v.require(len(ids) == 6 and ids[6] == 2 and ptr == TABLE+r.load(TABLE+8*0xd4),
              "resource class and next template")


def register(r):
    def clear(p, n):
        r.cpu.mem_write(p, bytes(n))
        return 0

    for ptr in (0x670a0, 0x12498, 0x5b884):
        page(r, ptr)
    r.store(0x1249c, r.load(0xfeeaa720+0x1249c-0x4000))
    r.store(0x124a0, 0)
    r.store(0xdb18, 0)
    r.code.extend([(0xfe1c9e18, 0xfe1c9fb4), (0xfe5f7c38, 0xfe5f7cb2), (0xfe5f82ce, 0xfe5f82e4),
                   (0xfe5f7dfc, 0xfe5f7e46), (0xfe1c9952, 0xfe1c99f6), (0xfe1c8c66, 0xfe1c8d94),
                   (0xfe1ca064, 0xfe1ca0dc)])
    # Omit optional style overrides. Execute the default and class registrations.
    Replay.call(r, 0xfe1c9e19, (), 0, (0xfe45e9a8, (0x284,), DEFAULTS),
                (0xfe3f4518, (DEFAULTS, 0x284), clear), (0xfe2d101c, (2,), 1),
                (0xfe45e9a8, (72,), CLASS))
    Replay.call(r, 0xfe5f82cf, (2,), CLASS)
    v.require(r.load(CLASS+24) == METHOD and r.load(DEFAULTS+0x58) == 1
              and r.load(DEFAULTS+0x190) == 3, "class method and defaults")
    r.cpu.mem_write(INSTANCE, bytes(r.cpu.mem_read(DEFAULTS, 0x284)))
    r.store(INSTANCE+4, DIALOG)
    r.store(WIDGET, r.load(0x1249c))
    r.store(WIDGET+4, INSTANCE)
    r.store(WIDGET+16, CLASS)


def bind(r, app):
    create(r, app)
    resource(r)
    focus(r, "item")
    register(r)
    for i, value in enumerate((MEDIA, 0x8000, 1)):
        r.store(DATA+i*4, value)
    r.store(MANAGER+40, 0)
    r.code.extend([(0xfe61b1a2, 0xfe61b1d8), (0xfe61b29c, 0xfe61b29e), (0xfe61b2bc, 0xfe61b306),
                   (0xfe61aef0, 0xfe61af20), (0xfe61b458, 0xfe61b480),
                   (0xfe48c778, 0xfe48cab0), (0xfe48bfbc, 0xfe48bfbe), (0xfe48be1e, 0xfe48be24),
                   (0xfe4882b4, 0xfe4882c4), (0xfe487f6e, 0xfe487f70), (0xfe48688c, 0xfe486960)])
    v.require(r.load(DIALOG+0x6c) == ITEM and r.load(ITEM) == 6, "focus")


def dispatch(r, app, event):
    steps = [(0xfe3f4328, (0x42, 0), 0)]
    if event in KEYS:
        steps.append((0xfe48bb76, (DIALOG,), 0))
    if event in (*KEYS, 6):
        steps.extend(confirm(r, app))
    if event == PROP:
        steps.append((0xfe48c39e, (DIALOG, event), 1))
    steps.extend([(0xfe48e75c, (event, DIALOG), 0), (0xfe48bae2, (event, DIALOG), 0)])
    if event in KEYS:
        steps.append((0xfe48bb22, (DIALOG,), 0))
    Replay.call(r, DISPATCH, (event, 0, DATA), 0, *steps, (0xfe3f4330, (0x42,), 0))
    v.require(not r.load(MANAGER+40) and r.load(0x5b884) == TASK, "dispatch finished")


def exercise(r):
    for app in APPS:
        bind(r, app)
        dispatch(r, app, PROP)
        dispatch(r, app, 0x812)


def sweep(rom):
    for app in APPS:
        r = fresh(rom)
        bind(r, app)
        for event in (PROP, 0x82b, 6, *KEYS):
            dispatch(r, app, event)
            print("PASS: native", app, hex(event), "request", int(event in (*KEYS, 6)))
    r = fresh(rom)
    bind(r, "lens")
    for flag in (0, 1):
        for mode in (0, 1, 3, 5):
            r.store(INSTANCE+0x58, flag)
            r.store(INSTANCE+0x190, mode)
            actual = []
            events = [*range(0x800, 0x84a), 6, PROP, 0x1000012a]
            for event in events:
                active = event in KEYS[:2] or (event == 0x823 and mode in (1, 3))
                calls = [(0xfe48bb76, (DIALOG,), 0)] if active else []
                Replay.call(r, EVENT, (WIDGET, event, 0, DATA), 2*flag if active else 1, *calls)
                if r.cpu.reg_read(REGS[0]) == 2:
                    actual.append(hex(event))
            print("PASS: method", flag, mode, len(events), "selected", ",".join(actual) or "none")


if __name__ == "__main__":
    run("v630", exercise, [], "64 paired native item decisions for power and confirmation events")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
