# SPDX-License-Identifier: GPL-2.0-or-later
"""V150. Test close and reopen when the client requests delayed reuse."""
from test_startup_usb_pair_close import PREP, USB_STOP
from test_startup_usb_pair_handles import TABLE
from test_startup_usb_pair_state import (BLOCK, DECODE, DRIVER, EVENT, FRESH, INFO, LOOP, RECORD,
                                         SLEEP, build, prepare_usb, row, segment, supply)
from test_startup_usb_selector_choice import NOTE
from test_usb_replay import run, v


def exercise(r):
    for result in (0, 1, 2):
        prepare_usb(r)
        build(r, BLOCK)
        r.code.extend([(0xfe310efa, 0xfe310f3c), (0xfe49dcc8, 0xfe49dcce)])
        r.store(TABLE+24, 49)
        r.store(RECORD+40, 1)
        r.store(DRIVER+28, 2)

        def inspect(one, two, three):
            r.store(one, result)
            return 0

        supply(r, 3)
        calls = [(PREP[0], PREP[1], inspect), EVENT]
        if result == 1:
            calls.extend([USB_STOP, (0xfe3dd880, (1,), 0), (0xfe49d8e4, (), 0), NOTE])
        segment(r, DECODE+1, LOOP, calls)
        v.require(r.load(RECORD+32) == BLOCK and row(r, 2)[1] == BLOCK
                  and r.load(RECORD+40) == int(result == 1), "retained client")
        if result == 1:
            supply(r, 2)
            segment(r, DECODE+1, LOOP, [EVENT, SLEEP, INFO])
            v.require(not r.load(RECORD+40) and r.load(RECORD+32) == BLOCK, "consumed reuse")
        else:
            build(r, FRESH, 100)


if __name__ == "__main__":
    run("v150", exercise, [], "192 special closes with 64 selector checks followed by delayed reuse")
