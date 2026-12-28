# SPDX-License-Identifier: GPL-2.0-or-later
"""V32. From the successful constructor and notification through normal and abort stops."""
from itertools import product
from pathlib import Path
import sys

from test_active_paint import Active
from test_bound_abort import Abort
from test_manager_completion import (Completion, FLAGS, bundle, expected_pixels, neutral,
                                     snapshot, stock, v)
from test_owned_post import Continued, OUTCOMES
from test_ownership import LOG, TOKEN
from test_v13 import PM
import verify_v32


class Normal(Completion, Continued):
    pass


class Urgent(Completion, Abort):
    def call(self, name, args, expected, *steps, **opts):
        # Bridge's isolated fixture uses a zeroed manager. The stock
        # constructor supplies ID 1 to the property completion log.
        if name == self.load(0xfe9fb674) and hasattr(self, "prop"):
            v.require(self.load(PM+12) == 1, "wrong manager id")
            steps = tuple((LOG, (1, 3, None, self.prop), 0)
                          if s == (LOG, (0, 3, None, self.prop), 0) else s for s in steps)
        return super().call(name, args, expected, *steps, **opts)


def main(out, rom, dest=None, *, profile=verify_v32):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, other, kind, busy in product(FLAGS, FLAGS, (0, 14), FLAGS):
        if dest and (thumb or not other or not busy or kind):
            continue
        for case in (*OUTCOMES, "abort", "abort-lost"):
            abort = case.startswith("abort")

            class Run(Urgent if abort else Normal):
                ten_first, other_first, event_kind = True, other, kind
                seen = []

            r = Run(data, packets, thumb, int(abort), busy)
            r.is_abort = abort
            if abort:
                r.start(pixels)
                Active.consume(r, pixels, case == "abort-lost")
                v.require(r.delivered == (0x1000014f, 0, 0x20800) and len(r.handoffs) == 1 and
                          r.cpu.mem_read(r.s["lifecycle"]+4, 16) == bytes(16), "abort state")
            else:
                r.begin_test(pixels)
                r.continue_request("reverse", True)
                r.execute(case)
                submit = case in ("execute", "lost")
                v.require(r.handoffs == ([0x0100180f] if submit else []) and
                          len(r.writes) == 2*int(submit) and not r.load(r.base+8),
                          "unexpected normal transfer")
            v.require(r.load(r.s["manager_start"]) == 1 and r.published and
                      r.load(TOKEN+4) == r.s["observe_power"] and r.releases == 1 and
                      r.ring() == r.frozen and not r.fifo, "manager, queue or window state")
            if dest:
                snapshot(r, pixels, dest, "power-"+case, profile.TAG)
            print("OBSERVED: startup through", case, thumb, other, kind, busy)
    print("LIMIT: media and transfer timing are modeled. Lost completion still asserts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
