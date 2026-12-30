# SPDX-License-Identifier: GPL-2.0-or-later
"""V140. Carry a pending event across re-enable into the client callback."""
from test_startup_usb_alt_mask import IRQ, sends
from test_startup_usb_alt_return import (ENTER, EVENT_TWO, EXIT, LEAVE, PIPE, PORT,
                                         Replay, connect, deliver)
from test_startup_usb_client_gate import OWNER, PACKET, RECORD
from test_startup_usb_reschedule import message
from test_startup_usb_selector_store import TABLE
from test_usb_replay import run, v


def client(r):
    connect(r)
    for page in (0x9000, 0x30000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([(0xfe57211a, 0xfe5721c2), (0xfe2dcfc8, 0xfe2dcfd4),
                   (0xfe31161e, 0xfe311624), (0xfe571e4c, 0xfe571e94), (0xfe572094, 0xfe5720a2)])
    for addr, val in ((OWNER, 1), (OWNER+4, 81), (OWNER+16, 82), (0x9f1c, 0), (0x9f20, 1),
                      (RECORD+28, 0), (RECORD+36, 1), (RECORD+60, 1), (TABLE, 1)):
        r.store(addr, val)


def exercise(r):
    for retained in (False, True):
        client(r)
        r.store(PORT+8, EVENT_TWO)
        Replay.call(r, IRQ+1, (), None)
        v.require(r.load(PORT+8) == EVENT_TWO, "no second delivery while masked")
        if not retained:
            r.store(PORT+8, 0)
        deliver(r, message(r, 11))
        v.require(r.load(PACKET) == 11 and r.load(PORT+8) == (EVENT_TWO if retained else 0),
                  "first message")
        r.store(PACKET, 0)
        calls = [ENTER, *([ENTER, LEAVE]*4), *sends(r, EVENT_TWO), EXIT] if retained else []
        Replay.call(r, IRQ+1, (), None, *calls)
        if retained:
            r.store(PIPE+8, 1)
            deliver(r, message(r, 11))
        v.require(r.load(PACKET) == (11 if retained else 0)
                  and r.load(RECORD+60) == 1 and not r.load(PORT+8), "repeat delivery")


if __name__ == "__main__":
    run("v140", exercise, [], "128 masked arrivals with 64 repeated message 11 deliveries after recheck")
