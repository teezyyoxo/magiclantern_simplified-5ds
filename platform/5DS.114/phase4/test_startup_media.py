# SPDX-License-Identifier: GPL-2.0-or-later
"""V52. Compare FileMgr skip flags and prepare requests with two simulated drives present."""
from itertools import product
from pathlib import Path
import sys

from test_services import REGS
from test_startup_defaults import DRIVE, LOG3, MATCH, SET
from test_startup_fields import (DRIVES, FLAGS, FM, LOG, ROWS, SEQ, Fields, Measured,
                                 bundle, expected_pixels, stock, v, verify_v33)
from test_startup_volume import COMPLETE, GIVE, KEY, TAKE
from test_startup_tasks import FM_ENTRY

# File mode, drive values, status words, flags after message 0, flags after
# prepare, one-based drive requests. Presence is independent of these fields.
ALL, NONE = (1, 1, 1), (0, 0, 0)
CASES = {
    "skip": (0, NONE, ALL, ALL, ALL, ()),
    "both": (0, ALL, ALL, NONE, NONE, (1, 2)),
    "split": (0, (0, 1, 0), ALL, (1, 0, 1), (1, 0, 1), (2,)),
    "first": (0, NONE, (2, 1, 1), ALL, (0, 1, 1), (1,)),
    "second": (0, NONE, (1, 2, 1), ALL, (1, 0, 1), (2,)),
    "mode-one": (1, (0, 1, 0), ALL, NONE, NONE, (1, 2)),
    "mode-two": (2, NONE, (2, 1, 1), NONE, NONE, (1, 2)),
    "all-skipped": (1, NONE, ALL, ALL, ALL, ()),
}


class Media(Fields):
    presence_values = (1, 1, 0)

    def initial_messages(self):
        (self.file_mode, self.drive_values, self.status_values,
         self.after_zero, self.after_prepare, self.requests) = CASES[self.profile_name]
        super().initial_messages()

    def observe(self, cpu, pc, size, event):
        if event == "default" and cpu.reg_read(REGS[0]) in (DRIVES[23], ROWS[5]):
            key, ptr = cpu.reg_read(REGS[0]), cpu.reg_read(REGS[2])
            v.require(ptr == self.extra[key] and self.load(ptr) ==
                      (1 if key == DRIVES[23] else self.drive_values[0]), "shared drive default")
            self.shared.append(key)
            return
        super().observe(cpu, pc, size, event)

    def values(self, offset):
        return tuple(self.load(FM+offset+108*i) for i in range(3))

    def check_file(self):
        batch = self.expected_batch()
        pair = [(FM, 0, 0, 0), (FM, 2, COMPLETE, 0x2000)]
        v.require(list(self.file_queue) == batch+pair and batch[self.count_position][2] == KEY
                  and self.depths == list(range(35)), "media dispatch order")
        for _, _, key, _ in batch:
            if key in self.extra:
                self.call(FM_ENTRY, self.file_queue.popleft(), self.file, TAKE, *self.extra_steps(key, 0), GIVE)
            else:
                self.dispatch_file()
        self.before = tuple(1-x for x in self.drive_values)
        v.require(self.values(0xc8) == self.values(0xcc) == self.presence_values
                  and self.values(0xec) == self.before
                  and self.values(0xf0) == tuple((x >> 1) & 1 for x in self.status_values)
                  and set(self.shared) == {DRIVES[23], ROWS[5]}
                  and self.load(FM+0x5c) == self.file_mode and self.load(SEQ+32) == 0x102000,
                  "flags before message zero")
        steps = [LOG3, (0xfe4662b6, (5,), 1), (LOG, (0x24, 6), 0), (0xfe3f4aea, (None, None), 0)]
        if self.after_zero != self.before:
            steps.append(LOG3)
        self.call(FM_ENTRY, self.file_queue.popleft(), self.file, *steps)
        v.require(self.values(0xec) == self.after_zero, "initial group clearing")
        self.prepare_media()

    def prepare_media(self):
        steps = [LOG3, (0xfe46e86a, (0x24, 28, DRIVE), 0), (0xfe5ae610, (FM+0x88,), 0)]
        writes = []
        for n in self.requests:
            if self.status_values[n-1] & 2:
                writes.extend([(DRIVES[104+n], 0), (ROWS[4+n], 1)])
                steps.extend((SET, (key, None, 4), 0) for key, _ in writes[-2:])
            steps.append((0xfe46e8d8, (n, 0, 0), 0))
        self.remaining = 0x2000 if self.requests else 0
        if not self.requests:
            steps.extend([(LOG, (0x24, 5), 0), *MATCH])
        self.in_file = True
        self.call(FM_ENTRY, self.file_queue.popleft(), self.file, *steps)
        self.in_file = False
        expected = [(0xfe31d1c7, 0x80)]
        if not self.requests:
            expected.append((0xfe31eac9, 0x2000))
        v.require(self.values(0xec) == self.after_prepare and self.values(0xf0) == NONE
                  and self.values(0xd0) == NONE and self.writes == writes
                  and self.completions == expected
                  and self.decisions == [(0xfe31eaa8, int(not self.requests), 0x2000)]
                  and not self.file_queue and self.load(SEQ+32) == 0x100000 | self.remaining,
                  "prepare result")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    held = menus = 0
    for label in CASES:
        class Probe(Media):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.requests and r.load(SEQ+32) == 0x2000, "unexpected media wait")
                held += 1
            else:
                v.require(not r.requests, "unexpected completion")
                r.finish_start(pixels)
                menus += 1
        print("PASS:", label, "16 starts, skip flags", r.after_prepare, "requests", r.requests)
    v.require((menus, held) == (32, 96), "media coverage")
    print("PASS: 128 starts, 32 verified menus, 96 pending drive responses")
    print("LIMIT: simulated media fields, service boundaries and ordering. No drive replies or storage access.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
