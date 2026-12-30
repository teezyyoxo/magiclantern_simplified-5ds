# SPDX-License-Identifier: GPL-2.0-or-later
"""V184. Run the same client packets just after selector publication."""
from test_startup_usb_client_start import ENABLE, LOG, WAIT, post
from test_startup_usb_source_caller import (BEFORE, DECODE, FRESH, LOOP, NOTE, NOTIFY, PUBLISHED,
                                            RECORD, RELEASE, SAVED, STOP, constructor, packets,
                                            pending, segment, state, timer)
from test_usb_replay import run, v


def exercise(r):
    pending(r)
    segment(r, BEFORE+1, PUBLISHED, [RELEASE])
    v.require(state(r) == (2, 2, 2, 0) and not r.load(SAVED), "before timer")
    manager = r.cpu.context_save()
    packets(r)
    r.code.extend([(0xfe31117e, 0xfe3111ee), (ENABLE, 0xfe310d4e), (0xfe49d738, 0xfe49d782)])
    segment(r, DECODE+1, LOOP, [*constructor(r), (LOG, (49, 1), 0), *post(r, 22), WAIT])
    v.require(r.load(RECORD+32) == FRESH and r.load(FRESH+64) == 42
              and r.load(RECORD+36) == 1 and not r.load(SAVED), "enabled before timer")
    r.cpu.context_restore(manager)
    segment(r, PUBLISHED+1, STOP, [NOTE, NOTIFY, timer(76)])
    v.require(r.load(SAVED) == 76 and state(r) == (2, 2, 2, 0), "manager finished")


if __name__ == "__main__":
    run("v184", exercise, [], "64 published client opens before the manager timer was armed")
