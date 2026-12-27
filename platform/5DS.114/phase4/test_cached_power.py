# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Replay a power value already in the property cache at subscription."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R2, UC_ARM_REG_R3

import test_v10
from test_file_busy import (Trace, SCHEDULES, Waiting, bundle, expected_pixels, neutral,
                            profile, snapshot, stock, v)
from test_first_display import STAGES
from test_power_registration import RECORDS, TOKEN
from test_v13 import SHUTDOWN, ABORT, PM, LOG


class Cached(Trace):
    token_at_setup = 0

    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        self.prop = ABORT if abort else SHUTDOWN
        self.record = RECORDS + (128 if abort else 0)
        self.store(PM+28, self.prop if self.current else 0xffffffff)
        self.store(self.record+4, 0)  # Original request state, four cached bytes.
        self.store(self.record+8, 4)
        self.observed_token = []
        self.routing = None
        self.ack = []
        self.cpu.hook_add(UC_HOOK_CODE, self.entered, begin=0xfe0f2c7a, end=0xfe0f2c7a)

    def entered(self, cpu, pc, size, unused):
        v.require(self.load(0x4914) == TOKEN and cpu.reg_read(UC_ARM_REG_R0) == self.prop and
                  cpu.reg_read(UC_ARM_REG_R3) == 4, "wrong subscriber or property")
        ptr = cpu.reg_read(UC_ARM_REG_R2)
        if not self.observed_token:
            v.require(ptr == self.record+4 and self.load(self.load(self.record+28)+8) == TOKEN,
                      "first dispatch must come from cache after token delivery")
        self.observed_token.append(self.load(ptr))

    def call(self, name, args, expected, *calls, **options):
        if name in (0xfe0f2b4d, 0xfe0f2aa7) and args == (0,):
            # Replace the previous fixture's request injection with the
            # registration operation. The stock subscriber must call the
            # power routine using the cached record inside that operation.
            v.require(not self.events and not self.load(0x4914), "duplicate power event")
            self.routing = calls
            self.subscribe()
            self.routing = None
            v.require(self.observed_token == [0] and
                      self.load(self.record+12) == int(self.current), "cached delivery count")
            self.events.append((self.prop, 0))
            return
        if name == 0xfe34ff1b and self.routing:
            lookup = (0xfe34d5e6, (self.prop,), self.record)
            i = calls.index(lookup)+1
            log = [(LOG, (0, 0x16, None, self.prop), 0)] if self.current else []
            calls = (*calls[:i], *log, *self.routing, *calls[i:])
        return super().call(name, args, expected, *calls, **options)

    def property_steps(self):
        # Completion is queued only for the property still being processed.
        active = self.load(PM+28) == self.prop
        if not active:
            return []
        pc, args, _ = self.property_done()

        def posted(*values):
            self.ack.append(values[-1])
            return 0
        return [(pc, args, posted)]


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, hold, abort, current, slots in product(
            (False, True), STAGES, (False, True), (False, True), (0, 2)):
        if dest and (thumb or hold != "frame" or not abort or not slots):
            continue
        r = Cached(data, packets, thumb, *SCHEDULES[0])
        r.hold, r.slots, r.skip, r.current = hold, slots, False, current
        try:
            r.start(pixels)
        except Waiting:
            v.require(STAGES[r.index] == hold, "wrong GUI wait")
        else:
            raise AssertionError("GUI advanced")
        r.prepare(data[0], abort)
        r.direct()
        r.finish(window_open=False)
        r.check_file()
        v.require(r.observed_token == ([0] if abort else [0, 3]) and
                  r.ack == [r.prop] * (int(current) + int(not abort)),
                  "wrong cached command, owner execute or acknowledgement")
        status = "current" if current else "inactive"
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "cached-" + status, profile.TAG)
        print("PASS: cached power", "thumb" if thumb else "arm", hold,
              "abort" if abort else "normal", status, slots, "completion posts", len(r.ack))
    print("LIMIT: cache contents and owner delivery are model inputs. No physical switch timing.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
