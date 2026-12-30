# SPDX-License-Identifier: GPL-2.0-or-later
"""V66. Check that altered simulator observations fail the intended assertion."""
from gc import collect
from pathlib import Path
import sys

from test_startup_usb_channels import Channels, bundle, stock, verify_v33
from test_startup_usb_decision import DEPTH, OTHER, RESULT, THIRD, Decision, expected_pixels, v
from test_startup_usb_late import (CASES, COUNT, DONE, DRIVER, FLAG, HEAD, LOCK, MODE, TIMER,
                                  Late, run_pair)
from test_startup_usb_reply import FLAG_SLOT, STATE, Replies
from test_startup_usb_session import APPLIED, FIRST, MUTEX, OBJECT, SAVED, SECOND, WATCH, Session


def reject(check, reason):
    try:
        check()
    except ValueError as exc:
        v.require(str(exc) == reason, f"expected {reason}, got {exc}")
    else:
        raise AssertionError(f"accepted changed observation for {reason}")


class Verify:
    rejected = 0

    def validate(self, check, reason, histories=(), words=()):
        """Change one observation at a time. Never advance the CPU with altered state."""
        check()
        for name in histories:
            saved = getattr(self, name)
            v.require(saved, f"empty history for {name}")
            try:
                setattr(self, name, saved[:-1])
                reject(check, reason)
            finally:
                setattr(self, name, saved)
            self.rejected += 1
        for addr in words:
            saved = self.load(addr)
            try:
                self.store(addr, saved ^ 1)
                reject(check, reason)
            finally:
                self.store(addr, saved)
            self.rejected += 1
        check()


class MenuChecks(Verify, Decision):
    profile_name = "ready"

    def check_words(self, *args):
        def check():
            Decision.check_words(self, *args)

        self.validate(check, "selector-2 state", words=(DEPTH, OTHER, THIRD))


class ReplyChecks(Verify, Replies):
    def check_property_exchange(self, *args):
        def check():
            Replies.check_property_exchange(self, *args)

        self.validate(check, "response and acknowledgment", ["acks"], [STATE+8, RESULT])
        self.validate(check, "property wait result", ["directions", "commands", "events", "waits"])
        self.validate(check, "decision after reply", words=[DEPTH, OTHER, THIRD, HEAD, FLAG_SLOT, FLAG_SLOT+8])


class SessionChecks(Verify, Session):
    def check_selection(self):
        self.validate(super().check_selection, "selected manager state",
                      ["callbacks", "releases", "frees", "sent_ids"], [WATCH, FIRST, SECOND, 0x9d88, 0x9d98, MUTEX+8])

    def check_retry(self):
        self.validate(super().check_retry, "queued retry", ["sleeps", "sent_ids"], [DEPTH, OBJECT+16, MUTEX+8])

    def check_callbacks(self):
        check = super().check_callbacks
        self.validate(check, "manager queue", ["sent_ids", "releases", "visits"], [OBJECT+16, MUTEX+8, LOCK+8])
        self.validate(check, "selector and channel decisions",
                      ["commands", "waits", "directions", "sleeps", "side_calls"], [DEPTH])
        self.validate(check, "registered callback", ["exits", "targets", "effects"], [SAVED, APPLIED])


class ChannelChecks(Verify, Channels):
    def check_channels(self):
        check = super().check_channels
        self.validate(check, "listener decisions", ["receipts", "sleeps", "commands", "waits", "acks"])
        self.validate(check, "released objects", ["releases", "frees"], [OBJECT+16, LOCK+8, MUTEX+8])
        self.validate(check, "channel cleanup", ["callbacks", "close_calls"],
                      [FIRST, SECOND, MODE, DRIVER, DRIVER+56, DEPTH, FLAG, HEAD, COUNT, TIMER])


class LateChecks(Verify, Late):
    after_suspend = True
    worker_first = False

    def check_suspension(self):
        check = super().check_suspension
        self.validate(check, "suspended sender", ["path"], [HEAD, self.row])
        self.validate(check, "no automatic consumption", ["frees", "worker"], [MODE, DRIVER+28, FLAG, DONE+8, COUNT])

    def check_end(self):
        check = super().check_end
        self.validate(check, "completion order", ["signals", "results"], [DONE+8, DONE])
        self.validate(check, "cleanup aftermath", ["callbacks", "frees"],
                      [MODE, DRIVER, DRIVER+56, FLAG, HEAD, COUNT, TIMER, LOCK+8])


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    menu = MenuChecks(data, packets, False, True, True, 14, "last")
    menu.check_path()
    menu.check_lines(1)
    menu.finish_start(expected_pixels(*data[1:3]))
    menu.exercise()
    counts = [menu.rejected]
    del menu
    collect()
    for cls in (ReplyChecks, SessionChecks, ChannelChecks, LateChecks):
        # Only the nested heap, combined sampling control is needed here.
        result = next(run_pair(cls, data, packets, "combined", CASES["combined"]))
        counts.append(result.rejected)
        del result
        collect()
    v.require(counts == [42, 52, 32, 22, 24], "negative coverage")
    print("PASS:", sum(counts), "altered observations rejected and restored", counts)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
