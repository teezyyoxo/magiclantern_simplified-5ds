# SPDX-License-Identifier: GPL-2.0-or-later
"""V132. Build the five driver tables and distinguish creation from selection."""
from test_startup_usb_alt_table import ROWS, SLOTS, Replay, prepare
from test_usb_replay import run, v

SETUP, BASE, SPEC = 0xfe4dd8f0, 0xe854, 0xfea3e810
CREATE, SELECT = 0xfe3f44b8, 0xfe3f44a0


def config(r, failure=None):
    prepare(r)
    if not any(lo <= BASE <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0xe000, 4096)
    r.code.append((SETUP, 0xfe4dd988))
    r.cpu.mem_write(SLOTS, bytes(20))
    r.cpu.mem_write(BASE, bytes(32))
    calls = [(0xfe4643fc, (title, 24, 2048, count, 100), handle)
             for title, count, handle in ((66, 256, 210), (r.load(SPEC-4), 16, 212))]
    for i, (events, states) in enumerate(((13, 11), (11, 9), (9, 6), (8, 5), (5, 1))):
        desc = SPEC+20*i
        table = ROWS if i == 4 else r.load(desc+4)
        calls.append((CREATE, (r.load(desc), 0, table, events, states),
                      1 if failure == CREATE and i == 4 else 104+i*2))
        if failure == CREATE and i == 4:
            break
        calls.append((SELECT, (104+i*2, 0), int(failure == SELECT and i == 4)))
    if not failure:
        calls.append((0xfe326098, (28, 256), 214))
    Replay.call(r, SETUP+1, (66, 24), {CREATE: 5, SELECT: 1, None: 0}[failure], *calls)
    v.require([r.load(SLOTS+i*4) for i in range(5)] == [104, 106, 108, 110,
              1 if failure == CREATE else 112], "table handles")
    v.require([r.load(BASE+i) for i in (20, 24, 28)] == [210, 0 if failure else 214, 212],
              "pool only after successful selection")


def exercise(r):
    for failure in (None, CREATE, SELECT):
        config(r, failure)


if __name__ == "__main__":
    run("v132", exercise, [], "192 table builds including 128 final table failures")
