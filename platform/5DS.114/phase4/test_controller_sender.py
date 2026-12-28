# SPDX-License-Identifier: GPL-2.0-or-later
"""V33. Compare local output with the same peer choices on three GUI paths."""
from itertools import product
from pathlib import Path
import sys

import test_v10
from test_controller_queue import (FLAGS, GUI, MACHINE, PM, PROP, QueuePath, REQUEST,
                                   SHUTDOWN, STOP_EVENT, Untracked, bundle, neutral,
                                   snapshot, stock, v, verify_v33, words)
from test_manager_power import Normal, expected_pixels
from test_peer_reply import ACK, CHANGE as WIRE_CHANGE
from test_sender_defaults import GATE
from test_sender_followup import CHANGE


class StockGUI(Untracked):
    def run_gui(self, calls):
        # Run the original ROM task for the stop. The preceding construction
        # and initial GUI events still use the common V33 fixture.
        self.code += [(0xfe12b1f0, 0xfe12b23c)]
        sem = self.load(self.load(0xfe461ad4)+0x50)
        self.drive(0xfe12b1f1, STOP_EVENT,
                   [(0xfe3f44e8, (None, 0xfe743808, 28), self.copy),
                    (0xfe3f44e0, (sem, 0), 0), (0xfe3f4480, (sem,), 0), *calls])


class Tracked(QueuePath, Normal):
    pass


PATHS = {"stock": StockGUI, "passive": Untracked, "tracked": Tracked}
# Name, original completion flag, cancel flag (None for a single input), new flag.
# A missing new flag means the peer requires output before sending anything else.
PLANS = {
    "original-change": (0, None, None),
    "original-ack": (1, None, None),
    "silent-cancel": (0, 0, None),
    "pending-cancel": (1, 1, None),
    "early-change": (0, 0, 0),
    "early-ack": (0, 0, 1),
    "wait-cancel": (0, 1, 0),
    "outstanding": (1, 0, 0),
}


def check(r, pixels, case):
    first, cancel, new = PLANS[case]
    tracked = isinstance(r, Tracked)
    r.via_table = True
    if tracked:
        r.begin_test(pixels)
        r.first = r.event_ptr
        r.open_controller(511, True)
    else:
        r.start_stop()
    v.require(CHANGE+16 <= MACHINE or MACHINE+32 <= CHANGE, "overlapping test allocations")
    machine = bytes(r.cpu.mem_read(MACHINE, 32))
    r.forward(r.first, 1 if tracked else None)
    r.link_edge(False)
    r.check_tx([])
    v.require(r.routed == [10] and not r.ops and not r.fifo and r.queued_count() == 1,
              "output before first controller dispatch")
    sent = []
    routes = [10]
    if cancel is not None:
        r.begin_cancel(cancel, False)
        routes.append(10)
        if cancel or first:
            routes.append(5)
        if case == "wait-cancel":
            sent.append(r.drain(ACK))
            v.require(not r.load(GATE) and r.queued_count() == 1, "wrong cancel response")
        else:
            r.link_edge(False)
            r.check_tx([])
        if new is None:
            v.require(not r.ops and not r.fifo and r.routed == routes and r.serial_frames == 2
                      and not r.forwarded and r.queued_count() == 1 and not r.writes
                      and not r.handoffs, "unexpected response or replacement")
            return "waiting", sent
        r.reissue_normal(REQUEST, first, new)
        routes.append(10)
        v.require(r.load(GUI+12) == 1 and r.load(REQUEST+32) == 0x8000 and
                  not r.fifo and r.queued_count() == 1, "replacement not pending")
    if tracked:
        r.reply(1, new is None)
        if new is not None:
            v.require(r.ids() == (2, 2, 1, 0) and not r.fifo and r.load(GUI+12) == 1
                      and r.load(REQUEST+32) == 0x8000, "late callback credited to replacement")
            r.forward(r.event_ptr, 2)
            r.reply(2, True)
    else:
        r.complete_first(REQUEST)
    depth = int(new is not None and not tracked)
    v.require(r.load(GUI+12) == depth and list(r.fifo) == [0] and not r.load(REQUEST+32)
              and r.forwarded[0][0] == PROP, "wrong request progress")
    r.post_request_change()
    v.require(r.cpu.mem_read(CHANGE, 16) == words(1, SHUTDOWN, 4, 2), "state change")
    if first or new:
        if case == "outstanding":
            r.cancel_completion()
        else:
            r.local_ack()
        routes.append(5)
    enabled = case not in ("original-ack", "early-ack", "wait-cancel")
    v.require(r.load(GATE) == int(enabled), "unexpected sender enable")
    r.consume(6, CHANGE, r.services(2, enabled))
    routes.append(6)
    if case == "wait-cancel":
        # The cancellation reply already used the sender. No artificial reopen.
        r.link_edge(False)
        v.require(not r.ops and r.notifications == [0xc0003, 0xd0002], "second reply")
    else:
        sent.append(r.drain(WIRE_CHANGE if enabled else ACK))
    remaining = int(case == "outstanding")
    v.require(r.load(r.record+12) == remaining and
              r.load(PM+28) == (SHUTDOWN if remaining else 0xffffffff) and
              r.routed == routes and r.serial_frames == routes.count(10) and
              r.cpu.mem_read(MACHINE, 32) == machine and r.load(GUI+12) == depth
              and not r.queued_count() and not r.fifo and not r.acks and not r.queued and
              not r.writes and not r.handoffs and r.ring() == r.frozen, "unexpected final state")
    return ("early" if depth else "own"), sent


def main(out, rom, dest=None, *, profile=verify_v33):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, case in product(FLAGS, FLAGS, PLANS):
        if dest and (thumb or not busy):
            continue
        outputs = []
        for name, cls in PATHS.items():
            r = cls(data, packets, thumb, PLANS[case][0], busy)
            state, sent = check(r, pixels, case)
            outputs.append(sent)
            if dest:
                frame = pixels if name == "tracked" else test_v10.BACKGROUND
                snapshot(r, frame, dest, f"wire-{name}-{case}", profile.TAG)
            print("OBSERVED: sender", case, name, thumb, busy, state, r.routed,
                  [item.hex() for item in sent], "GUI left", r.load(GUI+12))
        v.require(outputs[0] == outputs[1] == outputs[2], "different local replies")
    print("LIMIT: identical wire bytes need not imply identical timing. The peer is modeled.")
    print("LIMIT: no external execute is supplied. GUI snapshots cannot establish ownership.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
