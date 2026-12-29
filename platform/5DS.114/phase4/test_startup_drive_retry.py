# SPDX-License-Identifier: GPL-2.0-or-later
"""V56. Execute the first drive worker's start and stop bodies inside V47."""
from itertools import product
from pathlib import Path
import sys

from test_services import REGS
from test_startup_presence import FLAGS, LOG, Presence, bundle, expected_pixels, stock, v, verify_v33

START, STOP_DRIVE, SHORT = 0xfe2bfb7e, 0xfe2bfbdc, 0xfe3de25e
ENABLED, PORT = 0xee94, 0xd20b0838
# Number of start calls, stop entries, register 4 polls after the initial check, delays.
CASES = {"mounted": (1, 0, 1, 0), "retry": (3, 2, 1001, 1000), "error": (3, 4, 1500, 1500)}


class DriveRetry(Presence):
    inspecting_drive = False
    timing = "early"

    def worker(self, kind):
        cpu = self.cpu
        if not any(lo <= PORT <= hi for lo, hi, _ in cpu.mem_regions()):
            cpu.mem_map(PORT & ~4095, 4096)
        self.starts, self.stops, self.polls, self.pauses = 0, 0, 0, 0
        self.transitions, self.commands = [], []
        self.in_body = False
        self.inspecting_drive = True
        with self.allow((START, 0xfe2bfc0c)):
            super().worker(kind)
        self.inspecting_drive = False
        expected = CASES[self.scenario]
        failed = self.scenario == "error"
        v.require((self.starts, self.stops, self.polls, self.pauses) == expected,
                  "drive attempts")
        stop_count = self.stops-int(failed)
        expected_transitions = [(1, 0xd0002), (0, 0xc0003)]*stop_count
        if failed:
            expected_transitions.append((0, 0xc0003))
        else:
            expected_transitions.append((1, 0xd0002))
        v.require(self.transitions == expected_transitions and self.load(ENABLED) == int(not failed)
                  and len(self.commands) == 4*self.starts+2*stop_count, "drive state")

    def step(self, cpu, pc, size, data):
        if self.inspecting_drive:
            if pc in (START, STOP_DRIVE):
                # Replace only these two V47 service boundaries. Preserve
                # the inherited drive polls, worker and FileMgr checks.
                target, args, result = self.pending.popleft()
                v.require(target == pc and args == (cpu.reg_read(REGS[0]),) and result == 0,
                          "drive boundary")
                self.in_body = True
                calls = []
                if pc == START:
                    self.starts += 1
                    calls.append((LOG, (0x22, 0x16), 0))
                    for value, delay in ((0, 1), (0x1000, 0), (0x1300, 50), (0x300, 30)):
                        calls.append((SHORT, (0xfe74bde0, 26, value), self.write_result))
                        if delay:
                            calls.append((0xfe307548, (delay,), 0))
                else:
                    self.stops += 1
                    if self.load(ENABLED):
                        calls.extend([(SHORT, (0xfe74bde0, 26, 0x200), 0),
                                      (SHORT, (0xfe74be1c, 1, 0), 0)])
                self.pending.extendleft(reversed(calls))
            elif pc in (0xfe2bfbda, 0xfe2bfc0a):
                self.in_body = False
                self.transitions.append((self.load(ENABLED), self.load(PORT)))
            elif pc == 0xfe2e35aa:
                self.polls += 1
            elif pc == 0xfe2e35c2:
                self.pauses += 1
            elif pc == SHORT and self.in_body:
                self.commands.append(self.pending[0][1])
        super().step(cpu, pc, size, data)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = starts = polls = delays = 0
    for label, result in product(CASES, (0, 1)):
        class Probe(DriveRetry):
            scenario = label
            write_result = result

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            runs += 1
            starts += r.starts
            polls += r.polls
            delays += r.pauses
        print("PASS:", label, "16 starts, write return", result, "polls", r.polls,
              "start calls", r.starts, "stop entries", r.stops)
    v.require((runs, starts, polls, delays) == (96, 224, 80064, 80000), "worker coverage")
    print("PASS: 96 verified menus, 224 drive starts, 80064 readiness polls and 80000 waits")
    print("LIMIT: supplied presence, register responses, delays and later drive services.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
