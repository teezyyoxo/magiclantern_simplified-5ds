# SPDX-License-Identifier: GPL-2.0-or-later
"""V53. Deliver drive events into the V52 FileMgr queue after prepare."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from test_startup_defaults import FM_TASK, PNG, STAGE, neutral, snapshot
from test_startup_media import (DRIVE, FLAGS, FM, FM_ENTRY, LOG, LOG3, MATCH, SEQ, SET,
                                Measured, Media, bundle, expected_pixels, stock, v, verify_v33)
from test_startup_tasks import FQUEUE

# V52 inputs, supplied event-15 replies (one-based drive, result).
CASES = {
    "first": ("first", [(1, 0)]),
    "split": ("split", [(2, 0)]),
    "both": ("both", [(1, 0), (2, 0)]),
    "reverse": ("both", [(2, 0), (1, 0)]),
    "mode-one": ("mode-one", [(2, 0), (1, 0)]),
    "mode-two": ("mode-two", [(1, 0), (2, 0)]),
    "error": ("mode-two", [(1, 0), (2, 1)]),
    "waiting": ("both", [(1, 0)]),
}
CAPTURES = ("first", "split", "reverse", "error")


class Replies(Media):
    def initial_messages(self):
        self.profile_name, self.replies = CASES[self.profile_name]
        super().initial_messages()

    def transport(self):
        super().transport()
        done = set()
        for drive, status in self.replies:
            v.require(drive in self.requests and drive not in done, "unexpected drive reply")
            done.add(drive)
            self.reply(drive, status, done)

    def reply(self, drive, status, done):
        index = drive-1
        message = (FM, 6, status, drive)
        released = len(self.released)
        services = [LOG3]
        if status:
            services.extend([(0xfe3f5066, (2,), 0), (0xfe5ab17c, (0x82104001,), 0)])
        self.call(DRIVE, (status, 15, drive, 0), None, *services,
                  (STAGE, (FM_TASK, *message), 0), limit=10000)
        v.require(list(self.file_queue) == [message] and self.load(FQUEUE+16) == 2000+(1 << 16),
                  "drive message queued")
        ready = done == set(self.requests)
        steps = [LOG3]
        if status:
            steps.append((LOG, (0x24, 5), 0))
        steps.extend([(0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, drive), 0), LOG3])
        writes = [(0x80000020+index, 1+status)]
        writes.extend((key+index, 0) for key in (0x2010006, 0x2010000, 0x2010010, 0x2010015))
        steps.extend((SET, (key, None, 4), 0) for key, _ in writes)
        expected = [(0xfe31d1c7, 0x80)]
        if ready:
            if self.file_mode in (1, 2):
                # With no registered comparison callback, model both lookups as equal.
                v.require(self.load(FM+0x60) == 2 and not self.load(FM+0xa0), "mode comparison")
                steps.extend([(0xfe4656ac, (1, 0, 0, 0), 0),
                              (0xfe495e0a, (0, 0, 0), 0)]*2)
                steps.append((LOG, (0x24, 5), 0))
            steps.extend(MATCH)
            expected.append((0xfe31eb4f, 0x2000))
        pos = len(self.writes)
        self.in_file = True
        self.call(FM_ENTRY, self.file_queue.popleft(), self.file, *steps, (0xfe3fb3f6, (), 0))
        self.in_file = False
        self.remaining = 0 if ready else 0x2000
        v.require(self.values(0xd0) == tuple(int(n in done) for n in (1, 2, 3))
                  and self.writes[pos:] == writes and self.completions == expected
                  and self.decisions[-1] == (0xfe31eb32, int(ready), 0x2000)
                  and len(self.decisions) == 1+len(done) and self.load(self.file+28) == 1+ready
                  and self.load(SEQ+32) == 0x100000 | self.remaining
                  and self.load(FQUEUE+16) == 2000 and self.released[released:] == [self.message],
                  "drive reply result")


def check_frames(dest):
    names = {f"v53-{heap}-{label}.png" for heap in ("nested", "fallback") for label in CAPTURES}
    v.require({p.name for p in dest.iterdir()} == names, "V53 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = held = 0
    for label in CASES:
        class Probe(Replies):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(label == "waiting" and r.load(SEQ+32) == 0x2000
                          and r.values(0xd0) == (1, 0, 0), "unexpected drive wait")
                held += 1
            else:
                v.require(label != "waiting" and not r.remaining, "unexpected release")
                r.finish_start(pixels)
                menus += 1
                if dest and not thumb and ten and kind == 14 and label in CAPTURES:
                    heap = "nested" if pool else "fallback"
                    snapshot(r, pixels, dest, f"{heap}-{label}", "v53")
        print("PASS:", label, "16 starts, requests", r.requests, "replies", r.replies)
    v.require((menus, held) == (112, 16), "drive reply coverage")
    if dest:
        check_frames(dest)
    print("PASS: 128 starts, 112 verified menus, 16 waiting for drive two")
    print("LIMIT: simulated fields, drive callback entry and service results. No media access.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
