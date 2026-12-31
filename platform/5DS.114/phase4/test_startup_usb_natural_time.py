# SPDX-License-Identifier: GPL-2.0-or-later
"""V296. Delay the sleep interrupt but keep it strictly before the setup deadline."""
from test_startup_usb_natural_exit import enable, stamp
from test_startup_usb_natural_finish import CLIENT, DONE, HEAD, completed
from test_usb_replay import run, v


def exercise(r):
    for ms in (10000, 14999):
        enable(r, completed(r, ms), ms)
        v.require(r.load(DONE) == CLIENT and r.load(HEAD) == CLIENT+40
                  and (r.load(CLIENT+52), r.load(CLIENT+56)) == stamp(ms+10000),
                  "enable gets its own timeout")


if __name__ == "__main__":
    run("v296", exercise, [], "128 delayed sleep returns before expiry with independently armed enable timers")
