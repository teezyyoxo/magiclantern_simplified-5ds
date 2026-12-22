"""Replay actual ML frames through the 5DS.114 ARM exporter, entirely offline.

The host substitutes a private packet at the XimrExe argument boundary.
Kernel services, allocations, pixel memory and the peer are simulated.
There is no firmware interception or display sink in the camera build.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_R0
from run_fixture import read_image
from test_menu import check_active
from test_screen import (A, A_PIXELS, ALPHA_A, ALPHA_B, B, B_PIXELS, CONTEXT, COPY, H,
                         LOG, N, POOL, RGB, RGBA, RGB_PIXELS, SLOT, W, completion,
                         descriptor, osd, stock)
from test_services import Replay, STACK
from verify_v9 import RECORD, RECORD_HASH, inputs, v

RING, SEM, EVENT = 0xbff00400, 0x104000, 0x105000
SLOTS, MSG = RING + 0x68, RING + 0x100
RAW, PRIVATE, STATE, NATIVE = 0x108000, 0x109000, 0x10a000, 0x10b000
ML = 0x43000000
MARV = ML + N * 4
RW = UC_PROT_READ | UC_PROT_WRITE
SIZE = 0x300


def words(*args):
    return struct.pack(f"<{len(args)}I", *args)


def put(data, offset, value):
    return data[:offset] + words(value) + data[offset+4:]


def snapshot(current):
    return (words(1, 1, 1, 0, 12, 12, current) + descriptor(RGB, RGB_PIXELS) +
            descriptor(A, A_PIXELS, ALPHA_A) + descriptor(B, B_PIXELS, ALPHA_B) +
            descriptor(MARV, ML))


class Screen(Replay):
    def __init__(self, rom, elf, export=None, *, private=True):
        super().__init__(rom)
        self.export = export
        self.expected_records = None
        m = self.cpu
        self.entry = None
        self.code = [(0xfe2bf93c, 0xfe2bfa88),
                     (0xfe2f585c, 0xfe2f5896), (0xfe29ac80, 0xfe29b166),
                     (0xfe45cf58, 0xfe45cfc6), (0xfe268b14, 0xfe268b5a),
                     (0xfe3f4538, 0xfe3f4832), (0xfe1e30f4, 0xfe1e3140),
                     (0xfe594a9e, 0xfe594aba), (0xfe52fcae, 0xfe52fd28),
                     (0xfe52f8dc, 0xfe52f90a), (0xfe553830, 0xfe55389e),
                     (0xfe553944, 0xfe553980), (0xfe52fc1c, 0xfe52fc30),
                     (0xfe52f780, 0xfe52f7a4)]
        for page in (0xa000, 0xd000, 0xe000, 0x5b000):
            m.mem_map(page, 4096, RW)
        m.mem_map(RING & ~4095, 0x2000, RW)
        if elf is not None:
            self.entry, base, image = read_image(elf)
            v.require(len(image) <= 4096, "fixture too large")
            m.mem_write(base, image)
            m.mem_protect(base, 4096, UC_PROT_READ | UC_PROT_EXEC)
            self.code.append((base, base + len(image)))
        self.surfaces = A, B
        if not private:
            return
        for page in (A & ~4095, B & ~4095):
            m.mem_map(page, 4096, RW)
        m.mem_write(A, descriptor(A, A_PIXELS, ALPHA_A))
        m.mem_write(B, descriptor(B, B_PIXELS, ALPHA_B))
        m.mem_map(ML - 4096, 0x200000, RW)
        self.call(0xfe2bfa1b, (POOL, RGBA, W, H), MARV,
                  (0xfe2c09cc, (POOL, N * 4 + 44), ML))
        v.require(m.mem_read(MARV, 28) == descriptor(MARV, ML) and
                  self.load(MARV + 28) == 0x4d454d50, "private stock MARV/PMEM layout")
        m.mem_protect(ML - 4096, 0x200000, UC_PROT_READ)

    def copy(self, dst, src, n):
        self.cpu.mem_write(dst, bytes(self.cpu.mem_read(src, n)))
        return dst

    def reference(self, raw):
        # Reproduce the five calls at FE45CEB2..FE45CEFA with index 1.
        self.cpu.mem_write(NATIVE, raw)
        copy = (COPY, (NATIVE + 0xa4, MARV, 28), self.copy)
        self.call(0xfe29aef1, (NATIVE, 1, 1), 0)
        self.call(0xfe29af11, (NATIVE, 1, MARV, 0), 0, copy)
        self.cpu.mem_write(STACK + 4, words(H, 0, 0))
        self.call(0xfe29af57, (NATIVE, 1, 0, 0, W), 0)
        self.call(0xfe29b061, (NATIVE, 1, 0, 3, 255), 0)
        self.call(0xfe29b0df, (NATIVE, 1, MARV, 1, 1), 0, copy)
        return bytes(self.cpu.mem_read(NATIVE, SIZE))

    def packet(self, raw, state, accept, out=PRIVATE):
        m = self.cpu
        m.mem_write(RAW, raw)
        m.mem_write(STATE, state)
        m.mem_write(PRIVATE - 8, b"\xa5" * (SIZE + 16))
        before = m.mem_read(RAW - 16, 0x3000)
        self.call(self.entry, (out, RAW, STATE), int(accept), limit=10000)
        if accept:
            start = PRIVATE - RAW + 16
            before[start:start+SIZE] = self.reference(raw)
        v.require(before == m.mem_read(RAW - 16, 0x3000), "packet mismatch or stray write")
        return bytes(m.mem_read(PRIVATE, SIZE)) if accept else raw

    def queue(self, start):
        # Use the stock ring constructor with synthetic pool and OS primitives.
        self.cpu.mem_write(RING, bytes(0x1400))
        self.cpu.mem_write(STACK + 4, words(0xfe1e30f5, 0xfe1e3125))
        self.call(0xfe3f460d, (POOL, RING, 0x1400, 32, 0x480), RING,
                  (0xfe2c0986, (RING + 0x3c, RING + 0xe8, 0x1318, 4), 0),
                  (0xfe3f43f8, (POOL, 1), SEM))
        v.require(self.load(RING + 0x14) == 32 and self.load(RING + 0x18) == SLOTS, "ring")
        self.store(0xed94, RING)
        self.store(0xed98, EVENT)
        self.store(RING + 0x10, start)
        self.store(RING + 0x28, start)
        self.store(RING + 0x2c, 0xdeadbeef)
        return start

    def refresh(self, templates, index, pixels, *, status=0, retry=False, stalls=0, drop=False):
        m = self.cpu
        current = A if index % 2 == 0 else B
        raw = templates[current == B]
        show = any(pixels[3::4])
        v.require(len(pixels) == 4 * N, "frame length")
        # Each case starts with a fresh ring. Host writes populate read-only
        # emulated memory before entry, never while a message is outstanding.
        m.mem_write(ML, pixels)
        state = snapshot(current)
        packet = self.packet(raw, state if show else put(state, 4, 0), show)
        self.send(templates, index, pixels, packet, show, 0xa4, status, retry, stalls, drop)

    def send(self, templates, index, pixels, packet, show, marv_offset,
             status=0, retry=False, stalls=0, drop=False):
        m = self.cpu
        current, other = self.surfaces if index % 2 == 0 else self.surfaces[::-1]
        raw = templates[index % 2]
        start = self.queue((31 + index) % 32)
        end = (start + 1) % 32
        if pixels is not None:
            m.mem_write(SLOT - 4, words(1, RGB, A, B, current, 0, 1))
            self.store(0xdb9c, 1)
            m.mem_write(CONTEXT, templates[1 - index % 2])
        else:
            v.require(not show and (not index or self.load(SLOT + 12) == current), "native rotation")
        observed = []

        def handoff(cpu, pc, size, unused):
            v.require(cpu.reg_read(UC_ARM_REG_R0) == CONTEXT and
                      cpu.mem_read(CONTEXT, SIZE) == raw, "changed stock context")
            if show:
                cpu.reg_write(UC_ARM_REG_R0, PRIVATE)

        def acknowledge():
            self.store(RING + 0x2c, status)
            self.store(RING + 0x28, end)

        def publish(channel):
            v.require(self.load(RING + 0x10) == end and self.load(RING + 0x28) == start and
                      self.load(SLOTS + end * 4) == MSG, "publication order")
            v.require(m.mem_read(MSG, 16) == words(0x24, 0x13, 0x304, MSG + 16) and
                      m.mem_read(MSG + 16, SIZE) == packet, "message body")
            if show:
                ptr = self.load(MSG + 16 + marv_offset + 4)
                v.require(ptr == ML and m.mem_read(ptr, 4 * N) == pixels, "lost ML pixels")
            if self.expected_records:
                original = (self.expected_records / f"frame-{index}.dat").read_bytes()
                v.require(m.mem_read(RING, 0x1400) == original, "changed queue at publication")
            if self.export and not status and not drop:
                with (self.export / f"frame-{index}.dat").open("xb") as f:
                    f.write(m.mem_read(RING, 0x1400))
            observed.append(end)
            if not stalls and not drop:
                acknowledge()
            return 0

        take = (0xfe3f44e0, (SEM, 0), 0)
        give = (0xfe3f4480, (SEM,), 0)
        alloc = (0xfe2c09cc, (RING + 0x3c, 0x310), MSG)
        calls = [(0xfe5bb2ca, (), 0), (COPY, (CONTEXT + 12, current, 28), self.copy), take]
        if retry:
            calls.append((*alloc[:2], 0))
        calls.extend([alloc, give, (COPY, (MSG + 16, PRIVATE if show else CONTEXT, SIZE),
                                    self.copy), take, (0xfe52a31e, (0, 0x8000), 0),
                      (0xfe24d1d0, (0,), publish)])
        waits = []

        def wait(*args):
            waits.append(self.load(RING + 0x28))
            if drop and len(waits) == 3:
                raise PeerBlocked
            if not drop and len(waits) == stalls:
                acknowledge()
            return 0

        for _ in range(3 if drop else stalls):
            calls.extend([(0xfe3f43d0, (EVENT, 1, 0), wait), (0xfe3f43c8, (EVENT, 1), 0)])
        post = [(LOG, (4, 6), 0)] if status == 1 else []
        commands, expected = osd(self, current, index)
        if pixels is None:
            # The first native send also creates the destination surface.
            expected = struct.unpack_from("<II", raw, 16)
        hook = m.hook_add(UC_HOOK_CODE, handoff, begin=0xfe268b14, end=0xfe268b14)
        try:
            self.dispatch([*calls, give, *post, (LOG, (4, 3, None, current), 0), *commands])
            v.require(not drop and waits == [start] * stalls and self.load(SLOT + 12) == other
                      and not self.load(SLOT + 0x14), "premature release or lost rotation")
            completion(self, index, expected)
        except PeerBlocked:
            v.require(drop and waits == [start] * 3 and self.load(SLOT + 12) == current
                      and self.load(SLOT + 0x14) == 1, "unacknowledged frame advanced")
        finally:
            m.hook_del(hook)
        v.require(observed == [end] and m.mem_read(CONTEXT, SIZE) == raw and
                  (pixels is None or m.mem_read(ML, 4 * N) == pixels),
                  "stock packet or pixels changed")

    def dispatch(self, calls):
        self.call(0xfe45cf59, (), None, *calls, limit=8000)


class PeerBlocked(Exception):
    """Harness stop at third unsatisfied wait. No firmware timeout inferred."""

def invalid(r, raw):
    state = snapshot(A)
    count = 0
    for offset in range(0, len(state), 4):
        r.packet(raw, put(state, offset, v.word(state, offset) ^ 1), False)
        count += 1
    for offset in (0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 0x44, 0x274, 0x280, 0x284,
                   *range(0x48, 0x84, 4),
                   *range(0x84, 0x228, 60)):
        r.packet(put(raw, offset, v.word(raw, offset) ^ 1), state, False)
        count += 1
    for out in (0, RAW, RAW + 4, RAW + SIZE - 4, STATE, STATE - 4, PRIVATE + 2,
                ML + 4, RGB_PIXELS, B_PIXELS, ALPHA_A + N - 4, 0x40000000 | RAW):
        r.packet(raw, state, False, out)
        count += 1
    for ptr in (RGB_PIXELS + 256, A_PIXELS - 4096, B_PIXELS ^ 0x40000000, ALPHA_B + N - 256,
                0x7ffff000, 0x90000000, PRIVATE, ML + 1, ML + 4):
        r.packet(raw, state[:-28] + descriptor(ptr + N * 4, ptr), False)
        count += 1
    r.packet(raw, snapshot(B), False)
    print(f"PASS: {count + 1} invalid inputs suppressed, guards unchanged")


def main(out, rom_path, elf, export=None):
    rom, core, _ = inputs(out, rom_path)
    record = (out / RECORD).read_bytes()
    v.require(sha256(record).hexdigest() == RECORD_HASH, "V9 symbol record")
    templates = stock(rom)
    if export:
        export.mkdir()
    r = Screen(rom, elf, export)
    invalid(r, templates[0])
    gallery = check_active((rom, core, json.loads(record)["symbols"]))
    for index, (tab, pixels) in enumerate(gallery.items()):
        r.refresh(templates, index, pixels, retry=index == 1, stalls=2 if index == 2 else 0)
        print("PASS: private layer" if any(pixels) else "PASS: stock only", tab,
              "AB"[index % 2], sha256(pixels).hexdigest()[:16])
    r.refresh(templates, 1, gallery["shoot"], status=1)
    r.refresh(templates, 0, gallery["shoot"], drop=True)
    print("PASS: wrap, allocation retry, delayed reply, error rotation and withheld reply")
    print("OFFLINE: synthetic display ownership, kernel and peer. No scanout or reuse proof.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
