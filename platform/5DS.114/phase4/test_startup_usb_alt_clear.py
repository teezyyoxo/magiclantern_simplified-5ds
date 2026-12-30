# SPDX-License-Identifier: GPL-2.0-or-later
"""V138. Route the queued word through the copied state machine."""
from test_startup_address_views import COPIES
from test_startup_usb_alt_dispatch import DISPATCH
from test_startup_usb_alt_pending import PIPE, TASK, Replay, finish, pending, take
from test_startup_usb_alt_table import ROWS, SLOTS
from test_startup_usb_client_sender import EVENT
from test_usb_replay import run, v

FSM = PIPE+512


def install(r):
    for page in (0x1000, 0x2000, 0x3000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
            length = min(4096, COPIES[0][2]-page)
            src = 0xfe000000+COPIES[0][0]+page
            r.cpu.mem_write(page, bytes(r.cpu.mem_read(src, length)))
    r.code.extend([(0x2338, 0x23f8), (DISPATCH, DISPATCH+4)])
    Replay.call(r, 0x23c3, (r.load(0xfea3e860), 0, ROWS, 5, 1), FSM, (0x10ea, (32,), FSM))
    r.store(SLOTS+16, FSM)
    v.require([r.load(FSM+i) for i in (12, 16, 20, 24, 28)] == [0x2357, ROWS, 5, 1, 0],
              "installed dispatcher")


def exercise(r):
    for enabled in (False, True):
        pending(r)
        install(r)
        if not enabled:
            r.store(FSM, 0)
        calls = [(EVENT, (), 0)] if enabled else []
        Replay.call(r, TASK+1, (PIPE,), None, *take(r), *calls, finish(r))
        v.require(not r.load(FSM+28) and not r.load(PIPE+8), "state zero after dispatch")


if __name__ == "__main__":
    run("v138", exercise, [], "128 queued events with 64 alternate handler entries and 64 inactive controls")
