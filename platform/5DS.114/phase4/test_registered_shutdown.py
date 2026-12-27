# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Carry the startup file object and power subscriber into shutdown."""
from itertools import product
from pathlib import Path
import sys

import test_v10
from test_first_display import STAGES, Waiting
from test_power_registration import Registered, TOKEN, RECORDS, VALUE
from test_startup_services import (FM, FM_TASK, PM, PM_TASK, SEQ, STAGE, SCHEDULES, bundle,
                                   expected_pixels, neutral, profile, snapshot, stock, v)
from test_v13 import ABORT, SHUTDOWN, LOG, RECV, Blocked


class NoMediaReply(Exception):
    """Observation stop while the file service is still busy."""


class PowerEvent(Registered):
    token_at_setup = TOKEN

    def setup_power(self, rom, abort):
        v.require(self.load(0x4914) == self.token_at_setup and self.load(0x50b0) == FM and
                  self.load(FM+4) == FM_TASK and self.load(0x511c) == PM and
                  self.load(PM+4) == PM_TASK and not self.load(0xd2a0) and
                  not any(self.load(addr) for addr in (0x4924, 0x4928, FM+0xcc,
                                                        FM+0x138, FM+0x1a4)), "unexpected setup")
        if self.active:
            # This control sets the second media slot flag used by V18.
            self.store(FM+0x138, 1)
        self.events = []

    def call(self, name, args, expected, *calls, **options):
        if name in (0xfe0f2b4d, 0xfe0f2aa7):
            prop = ABORT if self.abort else SHUTDOWN
            index = 2 if self.abort else 0
            record = RECORDS + 64*index
            token = self.load(self.load(record+28)+8)
            v.require(self.load(record) == prop and self.load(0x4914) == token == TOKEN and
                      name == (0xfe0f2aa7 if self.abort else 0xfe0f2b4d), "unexpected property")
            # Deliver the owner's property state to the subscriber. State 3
            # remains a separate modeled owner event for normal shutdown.
            self.store(PM+28, prop)
            self.store(VALUE, args[0])
            self.events.append((prop, args[0]))
            name, args = self.load(token+4), (prop, self.load(token+8), VALUE, 4)
        return super().call(name, args, expected, *calls, **options)

    def property_done(self):
        return (STAGE, (PM_TASK, PM, 5, TOKEN, ABORT if self.abort else SHUTDOWN), 0)

    def peripherals(self):
        # Preserve the initial flags from the startup table.
        return []

    def suspend(self):
        if self.active:
            return super().suspend()
        return [(LOG, (0x24, 22), 0), *self.notify(0 if self.abort else 2)]

    def pause(self, steps, mask):
        if self.active or mask != 0x80:
            return super().pause(steps, mask)
        # The file service invoked the callback inline. Preserve its posted
        # reply and task context before consuming the next stage.
        def hold(*_):
            raise Blocked
        try:
            self.call(0xfe0fce89, (self.seq,), None, *steps, (RECV, (self.q, None, 0), hold))
        except Blocked:
            v.require(not self.pending and mask == 0x80, "unexpected media pause")
            self.save_task()
            return
        raise AssertionError("missed media completion")

    def media_done(self):
        if self.active:
            v.require(self.media == (0xfe0f2a9d if self.abort else 0xfe0f2a27, 0x80) and
                      self.load(FM+0x208) == 1 and self.load(FM+0x210) == int(self.abort) and
                      self.load(self.seq+32) == 0x80 and not self.writes and not self.fifo,
                      "file callback precondition")
            if self.silent:
                raise NoMediaReply
            # Service the posted message with the initialized lock and state
            # handles. Model a non-recording worker and the three mode calls.
            self.code += [(0xfe31d6a0, 0xfe31d6fe), (0xfe31d74c, 0xfe31d774)]
            info = (LOG, (0x24, 3), 0)
            modes = [] if self.abort else [(0xfe46eb1e, (i, 0), 0) for i in (1, 2, 3)]
            self.call(0xfe31d6a1, (FM, *self.media), 0x158,
                      info, (0xfe3f44e0, (0x156, 0), 0), info,
                      (0xfe3fb3d8, (), 0), (0xfe3f4488, (0x158,), 0), *modes, info,
                      *self.notify(0 if self.abort else 2), (0xfe3fb3f6, (), 0),
                      (0xfe3f4480, (0x156,), 0))
            self.media = None
            v.require(not self.load(FM+0x208), "worker failed to clear busy")
            return
        v.require(self.media is None and not self.load(self.seq+32) and
                  list(self.fifo) == [0 if self.abort else 2], "missing inline completion")


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, hold, abort, late, media in product(
            (False, True), STAGES, (False, True), (False, True), ("inline", "worker", "silent")):
        if dest and (thumb or hold != "frame" or abort or not late or media == "silent"):
            continue
        r = PowerEvent(data, packets, thumb, *SCHEDULES[0])
        r.hold = hold
        r.active, r.silent = media != "inline", media == "silent"
        if not late:
            r.subscribe()
        try:
            r.start(pixels)
        except Waiting:
            v.require(hold == STAGES[r.index] and r.load(SEQ+32) == 0x209000,
                      "wrong GUI wait")
        else:
            raise AssertionError("expected blocked display")
        frozen = r.ring()
        if late:
            r.subscribe()
        r.prepare(data[0], abort)
        tag = ("thumb" if thumb else "arm", hold, "abort" if abort else "normal",
               "late" if late else "early", media)
        try:
            r.direct()
            r.finish(window_open=False)
        except NoMediaReply:
            v.require(r.silent and r.media and not r.writes and not r.handoffs,
                      "submission while media outstanding")
            print("LIMIT: media callback pending, no TX at observation", *tag)
        else:
            v.require(not r.silent and r.handoffs == [0x0100180f] and len(r.writes) == 2 and
                      r.load(FM+0x208) == int(not r.active), "transfer or media state")
            if dest:
                snapshot(r, test_v10.BACKGROUND, dest, "power-" + media, profile.TAG)
            print("PASS: registered power event, one TX and exit", *tag)
        v.require(r.ring() == frozen and r.load(SEQ+32) == 0x209000 and
                  r.events == ([(ABORT, 0)] if abort else [(SHUTDOWN, 0), (SHUTDOWN, 3)]),
                  "display advanced or wrong property delivery")
        r.check_stage()
    print("LIMIT: inline callback leaves file busy flag set. Media persistence unknown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
