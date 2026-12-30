# SPDX-License-Identifier: GPL-2.0-or-later
"""V119. Follow the scan-generated notice on either side of the enable return."""
from test_startup_usb_client_gate import LOOP, OWNER, PACKET, RECORD, segment
from test_startup_usb_client_start import WAIT
from test_startup_usb_enable_order import DRIVER, REPLY, dispatch, notice
from test_startup_usb_inflight import ENTER, reply
from test_startup_usb_reschedule import EVENT, message
from test_startup_usb_setup_inputs import REGISTERED
from test_startup_usb_setup_poll import LINE, PIN
from test_startup_usb_setup_send import read
from test_usb_replay import run, v


def respond(r, early, present=True):
    notice(r)
    r.code.extend([(0xfe49b4c2, 0xfe49b4e8), (0xfe49d0f2, 0xfe49d236), (0xfe572108, 0xfe5721c2),
                   (0xfe2dcfc8, 0xfe2dcfd4), (0xfe31161e, 0xfe311624),
                   (0xfe571e4c, 0xfe571e94), (0xfe572094, 0xfe5720a2)])
    for address, value in ((OWNER, 1), (0x9f1c, 0), (0x9f20, 1),
                           (RECORD+28, 0), (RECORD+60, 0)):
        r.store(address, value)
    if not early:
        segment(r, 0xfe49d767, LOOP, [WAIT])
    v.require(r.load(RECORD+36) == int(not early), "client gate")
    calls = [read(24, REPLY if present else 0)]
    if present:
        calls.extend([ENTER, (LINE, (), REGISTERED), (PIN, (REGISTERED,), 1),
                      read(24, REPLY), *reply((1, 0, 0, 0)), *([EVENT] if early else message(r, 10))])
    dispatch(r, 21, [*calls, read(29, 0)])
    if early:
        segment(r, 0xfe49d767, LOOP, [WAIT])
    sent = present and not early
    v.require(r.load(RECORD+60) == int(sent) and r.load(RECORD+36) == 1
              and r.load(DRIVER+28) == 7 and (r.load(PACKET) == 10) == sent, "reply outcome")


def exercise(r):
    for early in (False, True):
        for present in (False, True):
            respond(r, early, present)


if __name__ == "__main__":
    run("v119", exercise, [], "256 scan notices with 128 type 1 replies and 64 client posts")
