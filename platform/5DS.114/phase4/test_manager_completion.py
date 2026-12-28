# SPDX-License-Identifier: GPL-2.0-or-later
"""V32. Accepting a send does not supply bit 8 or deliver a subscriber callback."""
from itertools import product
from pathlib import Path
import sys

from test_manager_failure import (Beyond, FLAGS, LOG, Ordered, PM, PM_TASK, SEQ, STAGE,
                                  bundle, expected_pixels, neutral, snapshot, stock, v)
from test_startup_factory import INBOX, LOCK, POST
import verify_v32


class WaitingForManager(Exception):
    pass


class Completion(Beyond):
    missing_eight = False

    def advance(self, index, services):
        if index == 0 and self.failure:
            Ordered.advance(self, 0, self.initial_steps(accepted=True))
            v.require(self.load(SEQ+32) == 0x208 and not self.posts, "wrong barrier")
            return
        super().advance(index, services)

    def signal(self, mask):
        if mask != 0x208:
            return super().signal(mask)
        if self.missing_eight:
            Ordered.signal(self, 0x200)
            v.require(self.load(SEQ+32) == 8 and self.load(SEQ+28) == 1 and
                      not self.posts and not self.load(0x5118) and not self.load(0x4934) and
                      not self.load(0x4914) and not self.load(0x4bb0) and not self.load(0x4908)
                      and not self.load(self.s["lifecycle"]) and not self.load(self.s["machine"]),
                      "stage advanced without completion")
            raise WaitingForManager

        # The successful factory registered this notification entry. Supply
        # its input, then let the actual callback clear its own bit.
        if self.other_first:
            Ordered.signal(self, 0x200)
        self.code.extend([(0xfe465d3e, 0xfe465de0), (0xfe465b5a, 0xfe465b5e)])

        def post(queue, index):
            v.require(not self.load(0x5118), "notifier already returned")
            self.posts.append(index)
            return 0

        calls = [(POST, (INBOX, 1), post)] if self.other_first else []
        self.call(0xfe465d3f, (2, self.event_kind, 0, 0, 0), None,
                  (LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK, *calls,
                  (STAGE, (PM_TASK, PM, 10, PM+0x100, 20), 0))
        v.require(self.load(0x5118) == 1 and self.load(PM+24) == 1 and
                  self.load(SEQ+32) == (0 if self.other_first else 0x200),
                  "wrong manager completion")
        # Deliver the posted record through the normal manager handler.
        # Payload services are modeled. Canon decrements its own count.
        self.code.extend([(0xfe34fb02, 0xfe34fc78), (0xfe34fe80, 0xfe34fe98)])
        service = 0xfe34f0c4 if self.event_kind else 0xfe34d8b2
        self.call(self.load(0xfe9fb674), (PM, PM+0x100), self.load(0xa2c8),
                  (service, (PM, 0, 0), 0), *LOCK)
        v.require(not self.load(PM+24), "manager record still pending")
        if not self.other_first:
            Ordered.signal(self, 0x200)
        v.require(self.posts == [1] and self.startup[-2:] == [0xfe0f15bc]*2,
                  "missing startup callbacks")
        # Ordered counts the combined 0x208 completion once.
        self.startup.pop()


def main(out, rom, dest=None, *, profile=verify_v32):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    if not dest:
        for point, thumb, ten in product((None, "task", "buffer"), FLAGS, FLAGS):
            for cleared in (FLAGS if point else (False,)):
                class Blocked(Completion):
                    ten_first, failure, clear = ten, point, cleared
                    missing_eight = True

                try:
                    Blocked(data, packets, thumb, 0, True)
                except WaitingForManager:
                    print("PENDING: no manager completion", point, thumb, ten, cleared)
                else:
                    raise AssertionError("missing gate")
    for thumb, ten, other, kind, before in product(FLAGS, FLAGS, FLAGS, (0, 14), FLAGS):
        if dest and (thumb or not ten or not before):
            continue

        class Run(Completion):
            ten_first, other_first, event_kind = ten, other, kind
            seen = []

        r = Run(data, packets, thumb, 0, True)
        if before:
            r.install()
        r.begin_test(pixels)
        r.exercise("queued", True, 0, 0)
        v.require(r.load(r.s["manager_start"]) == 1, "constructor evidence rejected")
        if dest:
            suffix = "last" if other else "first"
            snapshot(r, pixels, dest, f"completion-{kind}-{suffix}", profile.TAG)
        print("PASS: manager completion", thumb, ten, other, kind, before)
    print("LIMIT: callback inputs, other clients and the task send results are modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
