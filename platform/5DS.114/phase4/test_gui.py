"""Offline 5DS.114 GUI replay. No real input, display or task dispatcher."""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE

from test_services import Replay
from verify import v


def check_queue(r):
    # Real GUI_Control and the stock type-zero producer. Stop at the
    # diagnostic logger, critical-section helpers and DryOS queue boundary.
    r.code = [(0xfe12b396, 0xfe12b3bc), (0xfe12b188, 0xfe12b1f0)]
    gui, ring, queue = 0x4b80, 0x1c7f0, 0x900
    r.store(gui + 0x30, queue)
    r.store(gui + 0x28, 0x400)
    for slot, key, obj, arg in ((0x400, 4, 0, 1), (0, 6, 0x102000, -123456)):
        ptr = ring + slot * 16
        r.call("GUI_Control", (key, obj, arg & 0xffffffff, 0x5555), None,
               (0xfe3f4530, (0x85, 3, 0xfe12b6f4, key, obj), 0),
               (0xfe3f4440, (), 0x99), (0xfe3f4448, (0x99,), 0),
               (0xfe3f4490, (queue, ptr), 0))
        v.require(bytes(r.cpu.mem_read(ptr, 16)) == struct.pack("<IIIi", 0, key, obj, arg),
                  "event record")
        v.require(r.load(gui + 0x28) == (slot + 1) % 0x401, "ring wrap")
    v.require(r.load(gui + 12) == 2, "event count")
    # Type zero uses the first of the seven GUI handlers. Follow the
    # queued SET through the stock handler up to the button dispatcher.
    r.code = [(0xfe12b53a, 0xfe12b580), (0xfe12b7e8, 0xfe12b800)]
    r.call(0xfe12b53b, (ring + 0x400 * 16,), None,
           (0xfe3f4530, (0x84, 1, 0xfe12b914, 4), 0),
           (0xfe2fc618, (4, 0, 1), 0))
    print("PASS: event arguments, ring wrap, queue pointer, count and type-zero dispatch")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = Replay(rom)
    replay.cpu.mem_map(0x4000, 0x21000, UC_PROT_READ | UC_PROT_WRITE)
    check_queue(replay)
