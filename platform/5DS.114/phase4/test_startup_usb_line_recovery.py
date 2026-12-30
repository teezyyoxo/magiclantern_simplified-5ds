# SPDX-License-Identifier: GPL-2.0-or-later
"""V97. Follow every reply type through the notification dispatch table."""
from test_services import Replay
from test_startup_usb_access_budget import DRIVER
from test_startup_usb_flag_owners import REPLY
from test_startup_usb_inflight import ENTER, RECHECK, configure, reply
from test_startup_usb_setup_send import read
from test_usb_replay import run, v

FIRST, SECOND = 0xfe49d734, 0xfe49d738
SEND, STORED = 0xfe49d088, 0xa9d4


def select(r):
    configure(r)
    r.code.extend([(0xfe49d0f2, RECHECK), (0xfe49df18, 0xfe49df24)])
    # Synthetic callback destinations intercepted at entry.
    for offset, word in ((72, FIRST+1), (76, 71), (80, SECOND+1), (84, 72)):
        r.store(DRIVER+offset, word)


def exercise(r):
    select(r)
    routes = {1: [(FIRST, (71,), 0)],
              3: [(0xfe49c4de, (42, 3, 11, 22, 33), 0)],
              4: [(0xfe49be50, (0, 0, 0, 4, 11), 0)],
              5: [(0xfe49bf6c, (0, 0, 0), 0)],
              13: [ENTER, (SECOND, (72, 2), 0)],
              14: [(SEND, (18, 0, 0), 0)], 15: [(SEND, (17, 0, 0), 0)]}
    for kind in (*range(17), 0xffff):
        r.store(STORED, 0)
        calls = [ENTER, read(24, REPLY), *reply((kind, 11, 22, 33)), *routes.get(kind, ())]
        Replay.call(r, RECHECK+1, (), None, *calls)
        v.require(r.load(STORED) == (22 | 33 << 16 if kind == 12 else 0)
                  and r.load(DRIVER+28) == 7, "reply destination and setup status")


if __name__ == "__main__":
    run("v97", exercise, [], "1152 reply dispatches covering all 16 table entries and two outliers")
