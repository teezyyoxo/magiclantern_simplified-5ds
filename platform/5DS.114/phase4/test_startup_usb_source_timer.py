# SPDX-License-Identifier: GPL-2.0-or-later
"""V178. Compare the unset configuration word with three local state gates."""
from test_startup_usb_source_deferral import BEGIN, CONFIG, REQUEST, prepare, select
from test_usb_replay import run, v

FLAGS, STATUS, SOURCE = 0x9cc0, 0x9cc4, 0x9cac
PARAMS = CONFIG+256
UNSET = 0xffffffff


def conditions(r):
    prepare(r)
    r.code.extend([(0xfe3d9f28, 0xfe3d9f52), (0xfe3d8b9c, 0xfe3d8ba4)])
    r.store(CONFIG+84, UNSET)
    r.store(SOURCE, PARAMS)
    r.store(FLAGS, 0)
    r.store(STATUS, 0)
    r.store(PARAMS+32, 0)


def exercise(r):
    conditions(r)
    for address, value in ((FLAGS, 2), (STATUS, 8), (STATUS, 24), (PARAMS+32, 1)):
        r.store(address, value)
        for setting in (UNSET, 0):
            r.store(CONFIG+84, setting)
            deferred = setting == UNSET
            select(r, 2, 1, 1, int(deferred), *([] if deferred else [BEGIN]))
        r.store(address, 0)
    r.store(CONFIG+84, UNSET)
    r.store(STATUS, 23)
    r.store(FLAGS, 1)
    r.store(PARAMS+32, 2)
    select(r, 2, 1, 1, 0, (REQUEST, (1, 2), 0), BEGIN)


if __name__ == "__main__":
    run("v178", exercise, [], "576 configuration samples with 256 deferred preparations")
