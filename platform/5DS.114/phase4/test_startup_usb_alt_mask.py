# SPDX-License-Identifier: GPL-2.0-or-later
"""V136. Test the main interrupt filter before and after a group 4 post."""
from test_startup_usb_alt_source import EVENT_TWO, Replay, check, routed, sends
from test_startup_usb_client_sender import ENTER, LEAVE
from test_usb_replay import run, v

IRQ, PORT = 0xfe4dd290, 0xd6000000
EXIT = (0xfe3f3daa, (7,), 0)


def wired(r):
    routed(r)
    for page in (PORT, PORT+4096):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.append((0xfe4dd0a2, 0xfe4dd2ca))
    for offset in (4, 8, 12, 16, 256, 264, 280, 0x1014, 0x1018):
        r.store(PORT+offset, 0)


def fire(r, pending, mask):
    r.store(PORT+4, mask)
    r.store(PORT+8, pending)
    observed = pending & ~mask & 0xff000000
    calls = []
    if observed:
        calls = [ENTER, *([ENTER, LEAVE]*4 if observed & EVENT_TWO else []),
                 *sends(r, observed), EXIT]
    Replay.call(r, IRQ+1, (), None, *calls)
    check(r, observed)
    v.require(r.load(PORT+8) == pending & ~observed
              and r.load(PORT+4) == mask | (observed & EVENT_TWO), "ack and mask")


def exercise(r):
    for pending in (0, EVENT_TWO, EVENT_TWO | (1 << 25) | 16):
        for mask in (0, EVENT_TWO):
            wired(r)
            fire(r, pending, mask)
            posted = bool(pending & ~mask & EVENT_TWO)
            v.require([r.load(PORT+i) for i in (264, 280)] ==
                      ([0x110000, 0x10000] if posted else [0, 0]), "secondary masks")


if __name__ == "__main__":
    run("v136", exercise, [], "384 interrupt checks including 128 unmasked event 2 deliveries")
