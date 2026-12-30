# SPDX-License-Identifier: GPL-2.0-or-later
"""V185. Compare the selector store with the later mode and progress stores."""
from test_startup_usb_selector_store import watch
from test_startup_usb_source_notify import (BEFORE, DECODE, ENABLE, FRESH, LOG, LOOP, NOTE,
                                            NOTIFY, RECORD, RELEASE, SAVED, STOP, WAIT,
                                            constructor, packets, pending, post, segment, state, timer)
from test_usb_replay import run, v

MIDDLE = 0xfe310f1c


def exercise(r):
    pending(r)
    writes = []
    hook = watch(r, writes)
    try:
        segment(r, BEFORE+1, MIDDLE, [RELEASE])
        v.require(state(r) == (2, 0, 0, 0), "only selector published")
        manager = r.cpu.context_save()
        packets(r)
        r.code.extend([(0xfe31117e, 0xfe3111ee), (ENABLE, 0xfe310d4e), (0xfe49d738, 0xfe49d782)])
        segment(r, DECODE+1, LOOP, [*constructor(r), (LOG, (49, 1), 0), *post(r, 22), WAIT])
        v.require(r.load(RECORD+32) == FRESH and state(r) == (2, 2, 2, 0)
                  and not r.load(SAVED), "client published mode")
        r.cpu.context_restore(manager)
        segment(r, MIDDLE+1, STOP, [NOTE, NOTIFY, timer(76)])
    finally:
        r.cpu.hook_del(hook)
    v.require([pc for pc, off, _, _ in writes if off == 4] == [0xfe310d4a, 0xfe310f1e]
              and r.load(SAVED) == 76 and state(r) == (2, 2, 2, 0), "same mode twice")


if __name__ == "__main__":
    run("v185", exercise, [], "64 client handoffs across the two publication stores")
