"""Exercise read-only 5DS.114 property registration and delivery in local ROM1."""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE

from test_services import Replay
from verify import v


def check_registration(r, rom):
    # Real registration and cleanup wrappers, queue adapter, stock subscriber
    # and consumer routines. Simulate allocation, scheduling and property lookup.
    manager, packet, token, record = 0x100000, 0x101000, 0x102000, 0x103000
    queue, engine, prop = 0x2240, 0x2250, 0x8003000a
    r.store(0x511c, manager)
    r.store(manager + 4, queue)
    r.store(manager + 0x1c, prop)
    r.store(0xa2c8, engine)
    r.code = [(0xfe112020, 0xfe112082), (0xfe11208a, 0xfe1120ee),
              (0xfe465c12, 0xfe465c76), (0xfe465a94, 0xfe465ab8),
              (0xfe4661f4, 0xfe466226), (0xfe34ff1a, 0xfe35008a),
              (0xfe3500bc, 0xfe350176)]

    def copy(dst, src, size):
        r.cpu.mem_write(dst, bytes(r.cpu.mem_read(src, size)))
        return dst

    # FE1120CE puts the fifth argument (token callback) on the stack.
    r.call(0xfe11208b, (), 0,
           (0xfe3f44d0, (None, 0), 0x40), (0xfe3f44d0, (None, 0), 0x42),
           (0xfe3f44d0, (None, 0), 0x44), (0xfe2afa02, (4, 0x90, 0xfe112083, 0), 0),
           (0xfe3f4510, (20,), packet), (0xfe3f44e8, (packet + 16, None, 4), copy),
           (0xfe3f4418, (queue, manager, 3, packet, 20), 0),
           (0xfe3f44e0, (0x40, 2000), 0))
    v.require(struct.unpack("<5I", r.cpu.mem_read(packet, 20)) ==
              (0xfe112027, 0, 0xfe112021, 1, prop), "registration packet")

    # Simulate a cached four-byte property. Event 3 creates a separate token,
    # invokes its callback, delivers the value and frees the request packet.
    r.store(record, prop)
    r.store(record + 4, 0x12345678)
    r.store(record + 8, 4)
    r.store(record + 0x1c, record + 0x1c)
    r.store(record + 0x20, record + 0x1c)
    register, cleanup = (v.word(rom, 0x9fb624 + event * 8) for event in (3, 5))
    v.require((register, cleanup) == (0xfe34ff1b, 0xfe3500bd), "property event table")
    lookup = (0xfe34d5e6, (prop,), record)
    r.call(register, (manager, packet), engine,
           (0xfe3f4510, (24,), token), lookup,
           (0xfe3f4530, (0, 0x16, 0xfe3501d8, prop), 0),
           (0xfe3f4530, (0x90, 5, 0xfe11240c, prop), 0),
           (0xfe3f4480, (0x40,), 0),
           (0xfe3f4418, (queue, manager, 5, token, prop), 0),
           (0xfe3f4520, (packet,), 0))
    v.require(r.load(0x7444) == token and r.load(0x7454) == 0x12345678,
              "stock subscriber token and value")
    v.require(r.load(record + 12) == 1, "one pending acknowledgement")
    r.call(cleanup, (manager, token, prop), engine, lookup,
           (0xfe3f4530, (0, 3, None, prop, 0xfe112027), 0), (0xfe52a552, (1,), 0))
    v.require(r.load(record + 12) == 0 and r.load(manager + 0x1c) == 0xffffffff,
              "property acknowledgement")
    # A late cleanup for an inactive ID must not post another message.
    r.call("_prop_cleanup", (token, prop), None)
    r.call(cleanup, (manager, token, prop), engine, lookup)
    v.require(r.load(record + 12) == 0, "duplicate acknowledgement")

    ids = (0x8000003d, 0x8000004a, 0x80000047)
    r.cpu.mem_write(record, struct.pack("<3I", *ids))
    r.call("prop_register_slave", (record, 3, 0xfe112027, 0x6780, 0xfe112021), None,
           (0xfe3f4510, (28,), packet), (0xfe3f44e8, (packet + 16, record, 12), copy),
           (0xfe3f4418, (queue, manager, 3, packet, 28), 0))
    v.require(struct.unpack("<7I", r.cpu.mem_read(packet, 28)) ==
              (0xfe112027, 0x6780, 0xfe112021, 3, *ids), "property list and context")
    print("PASS: registration, token, stock callback, acknowledgement and inactive cleanup")


def check_settings(r, rom):
    # Compare the display dispatch table, dialog choices and stock readers.
    # The property record starts with an ID and has inline data at +4.
    handle, message = 0x105000, 0x106000

    def get_window(out, _):
        r.store(out, handle)
        return 0

    r.code = [(0xfe5fcae2, 0xfe5fcb2c), (0xfe5fc91e, 0xfe5fc95a),
              (0xfe5fd05e, 0xfe5fd09a), (0xfe476380, 0xfe476388),
              (0xfe477252, 0xfe47725a), (0xfe477440, 0xfe477446)]
    expected = {0x8000003d: (3, 1, 0, 2), 0x8000004a: (0, 1),
                0x80000047: (0, 1, 3, 4, 5, 6, 7)}
    # Table offset, property, display handler, diagnostic, getter, RAM, choices
    for offset, prop, handler, label, getter, slot, choices in (
        (0xbc6df0, 0x8000003d, 0xfe5fcae3, 0xfe5fce00, 0xfe476381, 0xcca4,
         tuple(v.word(rom, 0xbce324 + i * 24) for i in range(4))),
        (0xbc6e8c, 0x8000004a, 0xfe5fd05f, 0xfe5fd428, 0xfe477441, 0xcff8,
         tuple(v.word(rom, 0xbc8368 + i * 12) for i in range(2))),
        (0xbc6ed4, 0x80000047, 0xfe5fc91f, 0xfe5fcca4, 0xfe477253, 0xcfec,
         tuple(v.word(rom, 0xdbe034 + i * 12) for i in range(7))),
    ):
        v.require(v.word(rom, offset) == prop and v.word(rom, offset + 8) == handler,
                  f"display entry for {prop:#x}")
        v.require(choices == expected[prop], f"menu choices for {prop:#x}")
        for value in choices:
            # Extra ALO bytes must not affect the byte-wide comparison.
            data = value | 0x010200 if prop == 0x8000003d else value
            r.store(slot, data)
            r.call(getter, (), value)
            r.store(message, prop)
            r.store(message + 4, data)
            # Matching the cached setting exits without a drawing request.
            r.call(handler, (0x44, message, 1), None,
                   (0xfe3d4444, (None, 0x44), get_window),
                   (0xfe3f4530, (0x83, 1, label, value), 0))
    print("PASS: Canon ALO, HTP and mirror menu values, getters and display comparisons")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = Replay(rom)
    replay.cpu.mem_map(0x4000, 0xa000, UC_PROT_READ | UC_PROT_WRITE)
    check_registration(replay, rom)
    check_settings(replay, rom)
