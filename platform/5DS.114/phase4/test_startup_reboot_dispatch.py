# SPDX-License-Identifier: GPL-2.0-or-later
"""V611–620. Distinguish controller input, selected item ID and application event."""
from pathlib import Path
import sys

from test_startup_reboot_dialog import (APPS, DIALOG, MANAGER, TASK, Replay, bundle, confirm,
                                        create, fresh, run, v, verify_v33)
from test_startup_usb_power_gui import MEDIA, PROP, page

ITEM, WIDGET, ENABLED, DATA = 0x115500, 0x115600, 0x115700, 0x115800
DISPATCH, SELECT = 0xfe61b1a3, 0xfe48d4fb
INPUT = 0x82b
MODES = ("item", "raw", "power", "translated", "handled", "other", "missing", "disabled", "absent", "invalid")


def focus(r, mode):
    def query(widget, key, out, size):
        r.store(out, ENABLED)
        return 0

    def activate(widget, key, ptr, size):
        v.require(r.load(ptr) == 1, "activation flag")
        return 0

    r.code.append((SELECT-1, 0xfe48d5c4))
    r.store(DIALOG+0x60, ITEM)
    r.store(DIALOG+0x6c, 0)
    r.store(ITEM, 5 if mode == "missing" else 6)
    r.store(ITEM+4, WIDGET)
    r.store(ITEM+32, ITEM+48)
    r.store(ITEM+52, 0)
    r.store(ENABLED, int(mode != "disabled"))
    steps = [(0xfe2bd6d0, (10, 1), 0), (0xfe2bd786, (1,), 0), (0xfe2bd6d0, (10, 0), 0)]
    if mode != "missing":
        steps.append((0xfe5f7ea6, (WIDGET, 2, None, None), query))
        if mode != "disabled":
            steps.extend([(0xfe5f7e46, (WIDGET, 8, None, 4), activate), (0xfe48bc10, (DIALOG,), 0)])
    result = {"missing": 25, "disabled": 1}.get(mode, 0)
    Replay.call(r, SELECT, (DIALOG, 6), result, *steps, (0xfe2bd786, (0,), 0))
    v.require(r.load(DIALOG+0x6c) == (0 if result else ITEM), "selected item")


def route(r, app, mode):
    create(r, app)
    page(r, 0x5b884)
    r.store(MANAGER+40, 0)
    r.store(0x5b884, 0)
    r.code.extend([(0xfe61b1a2, 0xfe61b1d8), (0xfe61b29c, 0xfe61b29e), (0xfe61b2bc, 0xfe61b306),
                   (0xfe61aef0, 0xfe61af20), (0xfe61b458, 0xfe61b480),
                   (0xfe48c778, 0xfe48cab0), (0xfe48bfbc, 0xfe48bfbe), (0xfe48be1e, 0xfe48be24),
                   (0xfe4882b4, 0xfe4882c4), (0xfe487f6e, 0xfe487f70), (0xfe48688c, 0xfe486960)])
    focus(r, mode)
    event = {"raw": 6, "power": PROP, "translated": PROP}.get(mode, INPUT)
    for offset, value in enumerate((MEDIA, 0x8000, 1)):
        r.store(DATA+offset*4, value)
    v.require(r.load(DIALOG+0x78) == 1, "initial dispatch mode")
    if mode == "absent":
        r.store(MANAGER+8, 0)
        Replay.call(r, DISPATCH, (event, 0, DATA), 0)
        v.require(not r.load(0x5b884), "empty controller list")
        return
    steps = [(0xfe3f4328, (0x42, 0), 0)]
    if mode == "invalid":
        r.store(DIALOG, 0)
    else:
        choice = {"raw": 1, "power": 1, "handled": 0}.get(mode, 2)
        if mode == "other":
            r.store(ITEM, 7)
        if r.load(DIALOG+0x6c):
            steps.append((0xfe5f7dfc, (WIDGET, event, 0, DATA), choice))
        if mode in ("item", "raw", "translated"):
            steps.extend(confirm(r, app))
        if mode == "power":
            steps.append((0xfe48c39e, (DIALOG, event), 1))
        steps.extend([(0xfe48e75c, (event, DIALOG), 0), (0xfe48bae2, (event, DIALOG), 0)])
        if mode in ("item", "other", "handled", "translated"):
            steps.append((0xfe48bb22, (DIALOG,), 0))
    Replay.call(r, DISPATCH, (event, 0, DATA), 0, *steps, (0xfe3f4330, (0x42,), 0))
    v.require(not r.load(MANAGER+40) and r.load(0x5b884) == TASK, "controller stack unwound")


def exercise(r):
    for app in APPS:
        route(r, app, "item")


def sweep(rom):
    for app in APPS:
        for mode in MODES:
            route(fresh(rom), app, mode)
            print("PASS: dispatch", app, mode, "requests", int(mode in ("item", "raw", "translated")))


if __name__ == "__main__":
    run("v620", exercise, [], "64 paired controller dispatches through focused item 6")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
