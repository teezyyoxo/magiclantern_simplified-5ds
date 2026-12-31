# SPDX-License-Identifier: GPL-2.0-or-later
"""V272. Compare immediate exit and delayed poll success while stop waits."""
from test_startup_usb_natural_start import (BEGIN27, CLIENT, DONE, GIVE27, PIN, READY, begin,
                                            sample, until, wake, writes)
from test_usb_replay import run, v


def exercise(r):
    for active in (False, True):
        begin(r)
        r.store(PIN, int(active) << 16)
        calls = ([sample(24, n) for n in (0, 0x2000, 0, READY)] + writes()) if active else []
        until(r, BEGIN27+1, GIVE27, *calls)
        v.require(r.load(DONE) == CLIENT, "stop waiting until give")
        wake(r)


if __name__ == "__main__":
    run("v272", exercise, [], "128 stop wakes covering an inactive pin and a delayed ready bit")
