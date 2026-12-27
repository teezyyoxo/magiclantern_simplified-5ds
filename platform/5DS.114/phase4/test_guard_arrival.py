# SPDX-License-Identifier: GPL-2.0-or-later
"""Sample power state changes during creation and the first paint, in Unicorn only."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_PROT_READ

import test_v10
import verify_v23 as profile
from test_start_cancel import IDLE, REQUESTED, power_state
from test_static import FAILED, FINISHED, H, W, X, Y
from test_v10 import ALLOC, FREE, GUI, MANAGER, PIXELS, ROOT, STOP_EVENT, WIN
from test_v13 import EXECUTE
from test_v18 import SCHEDULES, Startup, bundle, expected_pixels, neutral, snapshot, stock, v

STATES = {"request": REQUESTED, "execute": (0, EXECUTE, 0, 0),
          "abort": (0, 0, EXECUTE, 0), "flag": (0, 0, 0, 1)}


class Arrival(Startup):
    changed = False
    retire_terminal = False

    def arrive(self, *_):
        # Supply a snapshot of the slots only. This does not simulate
        # preemption, property delivery or a real shutdown sequence.
        v.require(not self.changed and power_state(self) == IDLE, "bad arrival point")
        self.changed = True
        for addr, value in zip((0x4908, 0x490c, 0x4910, 0x4918), self.state):
            self.store(addr, value)

    def open_window(self, pixels, drop):
        self.protect_ring(UC_PROT_READ)
        before = self.ring()
        if self.at == "allocation":
            self.arrive()
        elif self.at == "store":
            first = PIXELS + 4*(Y*W+X)
            self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.arrive, begin=first, end=first)
        else:
            entry = self.s[self.at]
            self.cpu.hook_add(UC_HOOK_CODE, self.arrive, begin=entry, end=entry)
        if self.at == "store":
            # The first store is after the last read. Keep this as an
            # explicit counterexample to an atomic suppression guarantee.
            if self.retire_terminal:
                self.drive(None, STOP_EVENT, self.allocator([(ALLOC, (48,), WIN), (FREE, (WIN,), 0)]))
                v.require(self.load(self.panel) == FINISHED and self.load(self.panel+4) == 1 and
                          not self.load(self.panel+8) and not self.load(ROOT+40) and
                          self.load(MANAGER+12) == ROOT and self.load(0x5174) == 48 and
                          self.cpu.mem_read(PIXELS, 4*W*H) == pixels, "late retirement failed")
            else:
                super().open_window(pixels, drop)
        else:
            self.protect_pixels(UC_PROT_READ)
            self.drive(None, STOP_EVENT, self.allocator([(ALLOC, (48,), WIN), (FREE, (WIN,), 0)]))
            phase = FAILED if self.at == "allocation" else FINISHED
            v.require(self.load(self.panel) == phase and not self.load(self.panel+4) and
                      not self.load(self.panel+8) and not self.load(ROOT+40) and
                      self.load(MANAGER+12) == ROOT and self.load(0x5174) == 48 and
                      self.cpu.mem_read(PIXELS, 4*W*H) == test_v10.BACKGROUND,
                      "first paint changed the surface or leaked a node")
        v.require(self.changed and power_state(self) == self.state and not self.load(GUI+12)
                  and self.ring() == before and self.load(self.s["attempted"]) == 1 and
                  not self.load(self.s["deferred"]), "bad power state or retry")
        return self.at == "store" and not self.retire_terminal


def main(out, rom_path, dest=None, *, profile=profile, retire_terminal=False):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, state, at in product((False, True), STATES, ("allocation", "stage_window", "paint", "store")):
        if dest and (thumb or state != "request"):
            continue
        r = Arrival(data, packets, thumb, *SCHEDULES[0])
        r.at, r.state = at, STATES[state]
        r.retire_terminal = retire_terminal and state in ("execute", "abort")
        r.start(pixels)
        painted = at == "store"
        if dest:
            snapshot(r, pixels if painted else test_v10.BACKGROUND, dest,
                     "arrival-"+at.replace("_window", ""), profile.TAG)
        print("PASS: during creation", "thumb" if thumb else "arm", state, at, "painted", painted)
    print("LIMIT: a change at the first store is too late for suppression. No real task switch.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
