# SPDX-License-Identifier: GPL-2.0-or-later
"""V99. Drive the registered type-1 callback into its message queue."""
from test_startup_usb_access_budget import BLOCK, DRIVER, LOG, POST
from test_startup_usb_inflight import ENTER
from test_startup_usb_resume_sources import NOTE, OWNER, RECORD, TABLE, deliver, install
from test_usb_replay import run, v

BUFFER = BLOCK+256
EVENT = (LOG, (50, 3), 0)


def active(r):
    install(r)
    r.code.extend([(0xfe2dcfc8, 0xfe2dcfd4), (0xfe31161e, 0xfe311624),
                   (0xfe571e4c, 0xfe571e94), (0xfe572094, 0xfe5720a2)])
    for offset, word in ((0, 1), (4, 81), (16, 82)):
        r.store(OWNER+offset, word)
    r.store(0x9f1c, 0)
    r.store(0x9f20, 1)
    r.store(RECORD+28, 0)
    r.store(RECORD+36, 1)
    r.store(RECORD+60, 0)


def message(r, number, retry=False):
    def copy(dest, src, length):
        v.require(r.load(src) == number, "message selection")
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, length)))
        return dest

    calls = [EVENT, (LOG, (50, 1), 0), (0xfe326180, (82,), BUFFER),
             (0xfe3f44e8, (BUFFER, None, 36), copy), (POST, (81, BUFFER), int(retry))]
    if retry:
        calls.extend([EVENT, (0xfe3f4390, (81, BUFFER, 0), 0)])
    calls.append((LOG, (50, 1, None, 0), 0))
    return calls


def exercise(r):
    active(r)
    r.store(RECORD+36, 0)
    deliver(r, 1, [EVENT])
    v.require(not r.load(RECORD+60), "inactive client")
    r.store(RECORD+36, 1)
    for i in range(3):
        deliver(r, 1, message(r, 10, i == 1))
        v.require(r.load(RECORD+60) == i+1 and r.load(BUFFER) == 10, "count and event")
    # Switch only the selector, retaining the installed slot deliberately.
    r.store(TABLE, 1)
    deliver(r, 1, message(r, 4))
    v.require(r.load(RECORD+60) == 3 and r.load(BUFFER) == 4, "threshold")
    deliver(r, 13, [ENTER, (NOTE, (50, 3), 0)])
    deliver(r, 1, message(r, 11))
    v.require(not r.load(RECORD+60) and r.load(BUFFER) == 11 and r.load(DRIVER+28) == 7,
              "counter cleared without setup status change")


if __name__ == "__main__":
    run("v99", exercise, [], "448 delivered replies, 320 owner messages and 64 repeat posts")
