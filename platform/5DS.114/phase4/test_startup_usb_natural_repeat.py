# SPDX-License-Identifier: GPL-2.0-or-later
"""V283. Run the complete command 22 scan with the client blocked on enable."""
from test_startup_usb_flag_timing import ALLOC, FIRST, ISR, LOG, READ, REPLY
from test_startup_usb_handoff_decode import FREE
from test_startup_usb_handoff_enable import COMPLETE, INSTALL, QUEUE
from test_startup_usb_handoff_work import (ACCESS, CONTROL, ENTER, LEAVE, MASK, SCAN, START,
                                           WRITE)
from test_startup_usb_natural_exit import (CLIENT, DECODED, DONE, HEAD, OUT, RECORD, enable,
                                          timely, until)
from test_usb_replay import run, v


def scan(r, client, reply=False):
    for page in (MASK & ~4095, CONTROL & ~4095):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([(START, 0xfe49ddf0), (SCAN, 0xfe49de54)])
    calls = [(FREE, (OUT,), 0), (0xfe52a4cc, (49,), 0), (ENTER, (), 7), (LEAVE, (7,), 0),
             (ACCESS, (WRITE, 10, 8), 0), (ACCESS, (WRITE, 8, 0x2001), 0),
             (ENTER, (), 5), (LEAVE, (5,), 0)]
    for index in range(31):
        calls.extend([(ACCESS, (READ, index, 0), 0), (LOG, (49, 1), 0)])
    calls.append((ACCESS, (READ, 24, 0), REPLY if reply else 0))
    if reply:
        calls.extend([(LOG, (49, 1), 0), (ALLOC, (12,), FIRST)])
    calls.extend([(LOG, (49, 1), 0), (INSTALL, (None, 170, ISR+1, 0), 0)])
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls)]
    until(r, DECODED+1, COMPLETE, *calls)
    v.require(r.load(QUEUE+16) == (0x1000a if reply else 10) and r.load(DONE) == CLIENT
              and r.load(HEAD) == CLIENT+40 and not r.load(RECORD+36), "waiting through scan")
    return client


def exercise(r):
    for reply in (False, True):
        scan(r, enable(r, timely(r)), reply)


if __name__ == "__main__":
    run("v283", exercise, [], "128 on-time setup continuations through both scan outcomes before the command 22 give")
