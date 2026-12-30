# SPDX-License-Identifier: GPL-2.0-or-later
"""V92. Separate startup event 0x4000 from USB register readiness."""
from test_services import Replay
from test_startup_usb_access_budget import DRIVER, LOG
from test_startup_usb_setup_inputs import REGISTERED
from test_startup_usb_setup_poll import LINE, TABLE, prepare
from test_startup_usb_status import ACCESS, POLL, READ
from test_usb_replay import run, v

INIT, START, EVENT = 0xfe0f0b90, 0xfe310c78, 0xfe0fcff6
SEEN, OWNER, STATE = 0x4554, 0x4520, 0x20dd0


def exercise(r):
    prepare(r)
    for page in (0x4000, 0x20000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([(INIT, INIT+0xd0), (START, LINE), (POLL, POLL+38)])
    event = EVENT, (r.load(OWNER), 0x4000), 0
    for first_result in (0, 1):
        r.store(SEEN, 0)
        r.store(STATE, 9)
        r.store(TABLE+20, 0)
        calls = [(LOG, (0x8b, 5), 0), (0xfe4c3f74, (0,), 0), (0xfe4c3fc4, (), 0),
                 (0xfe323e6c, (49, 25), first_result)]
        if not first_result:
            calls.append((0xfe49d5b0, (49, 25), 0))
        calls.extend([(0xfe4c4086, (), 0),
                      *((pc, (66, 25, 4), 0) for pc in (0xfe0f5a10, 0xfe418644, 0xfe416e5c)),
                      (0xfe5dee48, (67, 25, None, 1, 4), 0), (0xfe0fc88e, (157, 25), 0),
                      (0xfe5dff96, (0xfe41491f, 3), 0), (0xfe41763a, (0xfe41491f, 4), 0),
                      (0xfe0f5ee4, (), 0), event])
        Replay.call(r, INIT+1, (), 0, *calls)
        v.require(r.load(STATE) == (9 if first_result else 0) and r.load(SEEN) == 1
                  and [r.load(TABLE+i) for i in (20, 24, 28)] == [REGISTERED, 49, 25],
                  "registered input before branch")
        Replay.call(r, INIT+1, (), 0, event)
        Replay.call(r, LINE+1, (), REGISTERED)
        for mask in (0x4000, 0x2000):
            for value in (0, mask):
                Replay.call(r, POLL+1, (mask, 0), int(not value), (ACCESS, (READ, 24, 0), value))
        v.require(r.load(DRIVER+28) == 7, "status unchanged")


if __name__ == "__main__":
    run("v92", exercise, [], "128 registrations, 128 repeat events and 512 independent flag polls")
