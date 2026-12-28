# SPDX-License-Identifier: GPL-2.0-or-later
"""Model the startup property state machine and deliver the actual registration packet."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from test_ownership_control import (EXECUTE, GUI, RegisteredLink, TOKEN, bundle, expected_pixels,
                                    neutral, snapshot, stock, v)
from test_power_inbox import FREE, HANDLERS, LISTS, PM
from test_v10 import RW, words
import verify_v29

# Keep this 32-byte fixture allocation clear of the state-change packet at PM+0xb00.
MACHINE = PM + 0xb40
TABLE = HANDLERS - 4
STATE = 0xa2c8
STAGE = 0x45a4


class Factory:
    """Construct the manager before stage one. Leave physical services modeled."""
    published = False

    def call(self, name, args, expected, *steps, **options):
        # Older manager fixtures expected an empty state-machine slot.
        if name == 0xfe3500bd and expected == 0:
            expected = MACHINE
        return super().call(name, args, expected, *steps, **options)

    def advance(self, index, services):
        if index == 1:
            self.construct()
        super().advance(index, services)

    def construct(self):
        self.code.extend([(0xfe3509ec, 0xfe350a4c), (0xfe3f44b8, 0xfe3f44bc),
                          (0x23c2, 0x23f8), (0x2338, 0x23c2)])
        cpu = self.cpu
        cpu.mem_map(0x30000, 4096, RW)
        self.call(0xfe3509ed, (0,), MACHINE, (0x10ea, (32,), MACHINE), limit=3000)
        v.require(self.load(STATE) == MACHINE and self.load(MACHINE) == self.load(0x35b4)
                  and cpu.mem_read(MACHINE+8, 24) == words(0, 0x2357, TABLE, 27, 1, 0),
                  "unexpected property state machine")
        # The older Inbox fixture maps the same list page for its own setup.
        self.lists = bytes(cpu.mem_read(LISTS, 624))
        cpu.mem_unmap(0x30000, 4096)

    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        self.cpu.mem_write(LISTS, self.lists)
        self.timeline = []
        for pc, label in ((0xfe34ff1a, "registration"), (0xfe0f2a20, "token"),
                          (0xfe350004, "link"), (0xfe0f2c7a, "subscriber")):
            self.cpu.hook_add(UC_HOOK_CODE, self.observe_step, label, begin=pc, end=pc)

    def observe_step(self, cpu, pc, size, label):
        self.timeline.append((label, self.load(0x4914), self.load(TOKEN+4),
                              self.load(self.s["lifecycle"])))

    def consume(self, kind, packet, steps):
        if kind != 3:
            return super().consume(kind, packet, steps)
        v.require(packet == self.power_packet and self.load(STATE) == MACHINE, "wrong registration source")
        self.handler = kind
        self.call(0x2339, (MACHINE, PM, 3, packet, 40), MACHINE, *steps, (FREE, (packet,), 0),
                  limit=6000)
        names = [row[0] for row in self.timeline]
        v.require(names == ["registration", "token", "link", "subscriber", "link", "link",
                            "subscriber", "link", "link", "link"], "registration order")
        v.require(self.load(MACHINE+16) == TABLE and self.load(TOKEN+80) == TOKEN,
                  "unexpected final table or incomplete subscription")
        self.published = True


class Original(Factory, RegisteredLink):
    register_early = False


def main(out, rom, dest=None):
    if dest:
        neutral()
    data = bundle(out, rom, verify_v29)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, flag, busy, delivered in product((False, True), (0, 1), (False, True), (False, True)):
        if dest and (thumb or flag or not busy):
            continue
        r = Original(data, packets, thumb, flag, busy)
        r.start(pixels)
        v.require(r.published and r.timeline[3] == ("subscriber", TOKEN, 0xfe0f2c7b, 0),
                  "unexpected first subscriber")
        r.compare(pixels, flag, flag, delivered)
        v.require(r.load(GUI+12) == 1 and list(r.fifo) == [0] and not r.load(EXECUTE+32)
                  and not r.load(r.s["lifecycle"]), "missing V29 early advance")
        point = "controller" if delivered else "gui"
        if dest:
            snapshot(r, pixels, dest, "original-"+point, "v30")
        print("CONTROL: V29 publication before linkage", point, thumb, flag, busy)
    print("LIMIT: startup services, heap and manager scheduling are simulated.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
