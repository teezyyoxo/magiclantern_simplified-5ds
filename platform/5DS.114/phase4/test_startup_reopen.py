# SPDX-License-Identifier: GPL-2.0-or-later
"""V57. Watch a failed read, another read, recovery and setup on the same object."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from test_startup_sector_recovery import (BUFFER, DEVICE, ENTRY, FLAGS, READER, SETUP, STAGES,
                                          Media, Replay, bundle, expected_pixels, stock,
                                          v, verify_v33)

FAILURE = DEVICE+0x54
CASES = ("ready", "status", "reset", "preflight", "absent")


class Reopen(Media):
    def record_failure(self, cpu, access, address, size, value, data):
        self.fail_writes.append((cpu.reg_read(UC_ARM_REG_PC), size, self.load(address), value))

    def run_case(self):
        self.fail_writes = []
        watch = self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.record_failure, begin=FAILURE, end=FAILURE+3)
        limits = bytes(self.cpu.mem_read(0xe88c, 8))
        try:
            if self.case in ("preflight", "absent"):
                self.preflight_read()
            else:
                self.reopen_read()
        finally:
            self.cpu.hook_del(watch)
            self.cpu.mem_write(0xe88c, limits)

    def preflight_read(self):
        ready = self.case == "preflight"
        self.profile = "ready" if ready else "absent"
        self.store(DEVICE+0x50, 1)
        self.outcomes = [0] if ready else []
        Replay.call(self, READER, (DEVICE, BUFFER, 1, 12), int(not ready), limit=30000)
        v.require(self.stages == (STAGES if ready else STAGES[:2]) and not self.returns
                  and self.load(DEVICE+0x50) == int(not ready) and not self.fail_writes
                  and self.row_args == ([(BUFFER, 512, 1, 6)] if ready else [])
                  and len(self.guard) == 2*int(ready), "preflight result")

    def reopen_read(self):
        self.profile, self.outcomes = "absent", [1]*6
        request = (DEVICE, BUFFER, 1, 12)
        Replay.call(self, READER, request, 1, limit=20000)
        v.require(self.fail_writes == [(0xfe2f19d4, 4, 0, 1)] and self.load(FAILURE) == 1
                  and self.returns == [1] and len(self.row_args) == 6, "terminal failure")
        self.profile = "ready"
        Replay.call(self, READER, request, 1)
        # Separate control. Invoke recovery explicitly while the failure word
        # is set. The read entry itself never calls recovery on this path.
        self.stages.clear()
        Replay.call(self, STAGES[0] | 1, (DEVICE,), 0, limit=30000)
        Replay.call(self, READER, request, 1)
        v.require(self.stages == STAGES and self.load(FAILURE) == 1 and len(self.guard) == 2
                  and len(self.row_args) == 6 and len(self.fail_writes) == 1, "latched read")

        self.stages.clear()
        self.profile = self.case
        ready = self.case == "ready"
        Replay.call(self, SETUP, (DEVICE, 0, 0), DEVICE if ready else 0, limit=30000)
        v.require(self.fail_writes == [(0xfe2f19d4, 4, 0, 1), (0xfe2f20a8, 4, 1, 0)]
                  and self.load(FAILURE) == 0 and self.load(DEVICE) == ENTRY, "setup clear")
        expected = {"ready": STAGES[2:], "status": STAGES[2:4],
                    "reset": [STAGES[2], STAGES[1], STAGES[2]]}
        v.require(self.stages == expected[self.case] and self.load(DEVICE+0x40) == 1
                  and self.load(DEVICE+0x50) == 0, "setup return path")
        if ready:
            self.outcomes = [0]
            Replay.call(self, READER, request, 0)
            v.require(self.row_args[6:] == [(BUFFER, 512, 1, 6)] and self.load(DEVICE+0x28) == 512
                      and self.load(DEVICE+0x60) == 0x20003 and not self.load(DEVICE+0x64),
                      "reopened read")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = changes = 0
    for label in CASES:
        class Probe(Reopen):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            runs += 1
            changes += len(r.fail_writes)
        print("PASS:", label, "16 starts, failure word transitions",
              [(before, after) for _, _, before, after in r.fail_writes], "rows", len(r.row_args))
    v.require((runs, changes) == (80, 96), "failure coverage")
    print("PASS: 80 verified menus, 48 failure sets and clears, 32 preflight reads")
    print("LIMIT: explicit re-entry with a reused object, modeled hardware and service results.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
