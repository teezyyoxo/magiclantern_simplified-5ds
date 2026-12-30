# SPDX-License-Identifier: GPL-2.0-or-later
"""V67. Selector subscriptions and the relationship between reply and request words."""
from test_services import Replay
from test_startup_usb_decision import DEPTH, OFF, ON, PROPERTY, v
from test_startup_usb_reply import REPLY, SUBSCRIPTION, Replies
from test_usb_replay import run

REGISTER, COPY, SAVE = 0xfe465c12, 0xfe3f44e8, 0xfe3d6bf8
ONE, GROUP = 0xfe3d7344, 0xfe3da258
# Source and word count by the low three bits of the installer argument.
A, B, C = (0xfe9f7854, 44), (0xfe9f7904, 40), (0xfe9f79a4, 41)
CHOICES = (None, B, A, A, C, B, A, A)


def routes(r):
    r.code = [(ONE, ONE+28), (GROUP, 0xfe3da2b8), (SAVE, SAVE+6)]
    if not any(lo <= SUBSCRIPTION <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0x9000, 4096)

    def copy(dest, src, size):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, size)))
        return dest

    def registration(src, n):
        def inspect(ptr, count, receiver, owner, callback):
            keys = [r.load(ptr+4*i) for i in range(count)]
            v.require(keys == [r.load(src+4*i) for i in range(count)], "copied property list")
            if n == 1:
                v.require(keys == [0x80040052], "single registration")
            else:
                v.require(keys[0] == PROPERTY and keys.count(PROPERTY) == 1
                          and keys[29] == 0x80030019 and not {0x80030016, 0x80030017}.intersection(keys),
                          "selector key membership")
            return 0
        return REGISTER, (None, n, REPLY+1, 0, SAVE+1), inspect

    Replay.call(r, ONE | 1, (), 0, registration(0xfe9f7850, 1))
    for mask, choice in enumerate(CHOICES):
        calls = []
        if choice:
            source, count = choice
            calls = [(COPY, (None, source, 4*count), copy), registration(source, count)]
        Replay.call(r, GROUP | 1, (mask,), 0, *calls)
    # Explicit callback deliveries. The registration service itself is supplied.
    for handle in (57, 58):
        Replay.call(r, SAVE | 1, (handle,), handle)
        v.require(r.load(SUBSCRIPTION) == handle, "saved registration handle")


class Correlation(Replies):
    def pair(self, mode):
        if mode != 1:
            return
        super().pair(mode)
        self.linking = self.active = True
        v.require(not self.load(DEPTH), "released after the V66 wait")
        # Use the same event and receiver. No timer or scheduler turn is needed
        # for these replies delivered synchronously inside the change service.
        for direction, response, result, depth in (
                (1, OFF, 0, 1), (0, ON, 0, 0), (1, 0x41010000, 1, 0),
                (1, 0x41020000, 0, 1), (0, 0x4101005f, 1, 1), (0, 0x4102005f, 0, 0)):
            self.property_exchange(None, None, direction, response, "early")
            self.check_property_exchange(direction, response, "early", result, depth)
        self.linking = self.active = False
        self.checked = True


if __name__ == "__main__":
    run("v67", routes, [Correlation],
        "512 group choices, 64 single registrations, 128 handle deliveries and 24 opposite-word replies")
