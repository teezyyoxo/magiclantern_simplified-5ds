"""Nonbootable 5DS.114 static menu replay. Stock window manager and stock packet.

The post-dispatch call, pixel storage, allocator, root fill, kernel and peer are modeled.
No ROM patch, key event, private packet or private full-frame presentation buffer.
"""
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

import test_gui_start as boot
from test_gui_start import MANAGER, ROOT, WIN, READY, SOURCE, PIXELS
from test_lcd import CONTEXT, COPY, LOG, N, SLOT, W, H, Screen, stock, words
from test_menu import check_active
from verify_v9 import RECORD, RECORD_HASH, inputs, v

X, Y, WIDTH, HEIGHT = 120, 30, 720, 480
CAP, ASSET = 16384, 0x1800000
CLIP, DIRTY = CONTEXT - 16, SLOT + 0x14
STATE = 0x10b000
CREATE, SHOW, DESTROY, REDRAW = 0xfe4887f1, 0xfe488f49, 0xfe488bf5, 0xfe48904d
GUI_INIT, DISMISS, CANCEL = 5, 8, 9
HOLD, FLUSH = 0xfe4890fd, 0xfe48910f
WAITING, OPEN, FINISHED, FAILED = 0, 1, 2, 4
BACKGROUND = bytes(range(256)) * (N * 4 // 256)
CLEAN = [way << 30 | line for way in range(4) for line in range(0, 4096, 32)]


def encode(pixels):
    """Pack opaque menu rows as (length << 4 | palette index), indexed by row."""
    palette, offsets, runs = {}, [0], []
    for y in range(Y, Y + HEIGHT):
        for color, group in groupby(struct.unpack_from(f"<{WIDTH}I", pixels, 4 * (y * W + X))):
            i = palette.setdefault(color, len(palette))
            v.require(i < 16 and color >> 24 == 255, "menu palette")
            runs.append((sum(1 for _ in group) << 4) | i)
        offsets.append(len(runs))
    stream = struct.pack(f"<{len(offsets) + len(runs)}H", *offsets, *runs)
    data = words(*palette).ljust(64, b"\0") + stream
    v.require(len(data) <= CAP, "menu storage budget")
    return data


def rect(dst, src, x, y, w, h):
    for row in range(y, y + h):
        i = 4 * (row * W + x)
        dst[i:i + w * 4] = src[i:i + w * 4]


class Window(Screen):
    sync_trace = ()

    def __init__(self, rom, elf, asset, core, symbols):
        super().__init__(rom, elf, private=False)
        self.code.extend([(0xfe13f1b6, 0xfe13f1d0),
                          (0xfe45b4e6, 0xfe45b4f8), (0xfe45ce42, 0xfe45cf58),
                          (0xfe29b324, 0xfe29b37a), (0xfe29b414, 0xfe29b43e),
                          (0xfe488724, 0xfe48873c), (0xfe4887ae, 0xfe488b24),
                          (0xfe488bb8, 0xfe488c62), (0xfe4890fc, 0xfe489152),
                          (0xfe488f48, 0xfe488f7e), (0xfe48904c, 0xfe4890de),
                          (0xfe45d168, 0xfe45d1d2), (0xfe45d026, 0xfe45d034),
                          (0xfe2bd6d0, 0xfe2bd734), (0xfe52a31e, 0xfe52a36c)])
        m = self.cpu
        # Limit code tracing to the stock and linked V9 ranges during pixel loops.
        m.hook_del(self.step_hook)
        self.step_hook = m.hook_add(UC_HOOK_CODE, self.step, begin=0xfe000000, end=0xffffffff)
        if elf is None:  # V10 runs its embedded application and snapshot.
            return
        m.mem_map(ASSET, CAP, UC_PROT_READ)
        m.mem_write(ASSET, asset)
        self.templates = boot.prepare(self, rom, core, symbols, stock(rom))
        self.initial = words(0, 0, 0, ASSET, len(asset), SLOT - 4, MANAGER, CLIP,
                             SOURCE, PIXELS, ROOT, CREATE, SHOW, DESTROY, CONTEXT + 0x68, READY,
                             *self.surfaces)
        m.mem_write(STATE, self.initial)
        self.trace = []
        self.gui_context = None
        self.startup = []

    def step(self, cpu, pc, size, data):
        if pc in (0xfe12b8f4, 0xfe13f5c6, 0xfe13f814, 0xfe13f96c, 0xfe0f15bc,
                  0xfe13f97a, 0xfe13f986):
            self.startup.append(pc)
        if pc == self.gui + 0x64 and self.stop_at_return:
            cpu.emu_stop()
            return
        if pc == 0xfe3f4498 and not self.pending:
            cpu.emu_stop()
            return
        if pc == 0xfe52a31e:
            self.trace.append((cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1)))
        elif pc == 0xfe52a350:
            self.trace.append(cpu.reg_read(UC_ARM_REG_R2))
        elif pc == 0xfe52a32e:
            self.trace.append(cpu.reg_read(UC_ARM_REG_R0))
        elif pc in (0xfe52a324, 0xfe52a33a, 0xfe52a340, 0xfe52a366, 0xfe1e310e,
                    0xfe24d1d0, 0xfe4888ec, 0xfe4888ee, 0xfe45cf58, 0xfe268b14):
            self.trace.append(pc)
            if pc == 0xfe45cf58:
                v.require(self.load(DIRTY) == 1, "no pending paint")
            if pc == 0xfe24d1d0:
                v.require(cpu.mem_read(PIXELS, 4 * N) == self.expected, "published pixels")
        if pc == 0xfe45b4b8:  # All five screen allocations completed. Model ring allocation.
            v.require(not self.blocks, "incomplete allocation")
            self.code.remove((0xfe2c09cc, 0xfe2c09fa))
        super().step(cpu, pc, size, data)

    def dispatch(self, calls):
        name, args, result, before, after = self.request
        calls.remove((0xfe52a31e, (0, 0x8000), 0))
        if name == self.gui:
            def zero(dst, size):
                self.cpu.mem_write(dst, bytes(size))
                return dst
            calls[1:1] = [(0xfe3f4518, (CONTEXT, 0x300), zero),
                          (COPY, (CONTEXT + 0x68, SOURCE, 28), self.copy),
                          (COPY, (CONTEXT + 0x68, SOURCE, 28), self.copy)]
        tail = [] if name == FLUSH else [(LOG, (4, 2), 0)]
        sequence = [*before, *calls, *tail, *after]
        if name == self.gui:
            boot.dispatch(self, sequence)
        elif name == self.entry and self.gui_context is not None:
            v.require(args == (STATE, GUI_INIT), "unexpected GUI event")
            boot.after_dispatch(self, STATE, sequence)
            v.require(self.load(STATE) == result, "initial menu phase")
        else:
            self.call(name, args, result, *sequence, limit=8000000)

    def base_fill(self, window, x, y, w, h):
        v.require(window == ROOT and self.load(MANAGER + 24) == ROOT and
                  self.cpu.mem_read(CLIP, 16) == words(x, y, w, h), "wrong root region")
        pixels = self.cpu.mem_read(PIXELS, 4 * N)
        rect(pixels, BACKGROUND, x, y, w, h)
        self.cpu.mem_write(PIXELS, bytes(pixels))
        self.store(DIRTY, 1)
        return 0

    def frame(self, index, expected, name, args, result=None, before=(), after=(),
              callbacks=1, **kwargs):
        self.request = name, args, result, before, after
        self.expected = expected
        self.trace.clear()
        v.require(self.load(DIRTY) == int(name == FLUSH), "unexpected initial dirty flag")
        self.send(self.templates, index, None, self.templates[index % 2], False, 0x68, **kwargs)
        expected_trace = [0xfe4888ec, 0xfe4888ee] * callbacks + [
            0xfe45cf58, *self.sync_trace, 0xfe268b14, (0, 0x8000), 0xfe52a340, *CLEAN,
            0xfe52a366, 0xfe1e310e, 0xfe24d1d0]
        v.require(self.trace == expected_trace, f"cache order {self.trace[:6]}")
        v.require(self.cpu.mem_read(CLIP, 16) == words(0, 0, W, H) and
                  self.load(MANAGER + 24) == 7 and
                  self.cpu.mem_read(PIXELS, 4 * N) == expected, "clip, owner or pixels")

    def signal(self, event=GUI_INIT, result=WAITING):
        self.call(self.entry, (STATE, event), result, limit=250000)


def cache(r):
    for start, length in ((PIXELS + 3, 1), (PIXELS + 31, 2), (PIXELS + 3, 0x3fff),
                          (PIXELS, 0x4000)):
        r.trace.clear()
        r.call(0xfe52a31f, (start, length), None, limit=5000)
        body = ([0xfe52a324, *range(start & ~31, start + length, 32), 0xfe52a33a]
                if length < 0x4000 else [0xfe52a340, *CLEAN, 0xfe52a366])
        v.require(r.trace == [(start, length), *body], "cache alignment or threshold")
    print("PASS: unaligned clean, line crossing, 16 KiB threshold, 4 ways x 128 sets")


def guards(r, data):
    m = r.cpu
    r.signal(CANCEL, FINISHED)
    r.signal(result=FINISHED)
    m.mem_write(STATE, r.initial)
    for event in (0, 1, 2, 3, 4, 6, 7, DISMISS):
        r.signal(event)
    cases = [(READY, 0), (DIRTY, 1), (SLOT - 4, 0), (SLOT, 0), (SLOT + 4, 0),
             (SLOT + 8, r.surfaces[0]), (SLOT + 12, 7), (0xdb9c, 0),
             (MANAGER + 12, 0), (MANAGER + 16, 0), (MANAGER + 24, WIN),
             (MANAGER + 28, 0), (MANAGER + 32, 1), (MANAGER + 36, 1),
             (MANAGER + 44, 1), (ROOT + 4, 0), (ROOT + 24, W - 1),
             (SOURCE + 4, PIXELS | 0x40000000), (CONTEXT + 0x6c, 0)]
    for addr, value in cases:
        old = r.load(addr)
        v.require(old != value, "no-op mutation")
        r.store(addr, value)
        r.signal()
        r.store(addr, old)
    # The host may substitute bad data before entry. ARM sees a read-only mapping.
    bad = [(64, 1), (66, 0), (68, 0xffff), (1024, 1), (1026, 0),
           (1026, 721 << 4), (1026, (720 << 4) | 15)]
    for off, value in bad:
        m.mem_write(ASSET + off, struct.pack("<H", value))
        r.signal(result=FAILED)
        m.mem_write(ASSET, data)
        m.mem_write(STATE, r.initial)
    for size in (0, 1024, len(data) - 1, CAP + 2):
        r.store(STATE + 16, size)
        r.signal(result=FAILED)
        m.mem_write(STATE, r.initial)
    v.require(m.mem_read(PIXELS, 4 * N) == BACKGROUND and not r.load(DIRTY) and
              r.load(MANAGER + 12) == ROOT and not r.load(ROOT + 40), "guard side effect")
    print("PASS: cancellation, unrelated events, 19 busy or stale states, 11 malformed images")


def replay(rom, elf, pixels, core, symbols):
    data = encode(pixels)
    v.require(sha256(pixels).hexdigest() ==
              "172d94f80cd688b6cde67507d11aeeb71f8d8c2261ec31bcbb887257707003a8" and
              sha256(data).hexdigest() ==
              "a40b61d0b1ae625275d70e1eeff949d9af3934b29481e891e6b3c1b31345b4c1", "Shoot data")
    r = Window(rom, elf, data, core, symbols)
    m = r.cpu
    r.signal()
    cache(r)
    before, after = boot.services(r)
    r.frame(0, BACKGROUND, r.gui, (), before=before, after=after)
    v.require(not r.load(STATE) and not r.load(STATE + 4) and
              r.load(boot.INPUT + 4) == 100 and r.load(boot.OUTPUT + 4) == 180,
              "startup or simulated pool accounting")
    m.mem_protect(boot.OUTPUT, (boot.OUT_BYTES + 4095) & ~4095, UC_PROT_READ)
    print("PASS: type 5, V9 GUI dispatch, stock screen pools, root and completion callback")
    expected = bytearray(BACKGROUND)
    rect(expected, pixels, X, Y, WIDTH, HEIGHT)
    # The first frame preserves the return site for the host post-dispatch call.
    r.frame(1, expected, r.entry, (STATE, r.event_type), OPEN,
            before=[(0xfe45e9a8, (48,), WIN)])
    v.require(r.load(STATE + 4) == 1 and r.load(ROOT + 40) == WIN and
              r.load(WIN + 44) == ROOT and r.load(WIN + 36) == STATE, "window links")
    r.signal(result=OPEN)
    print(f"PASS: automatic Shoot, {len(data)} asset bytes, one 48-byte window, no new surface")

    # Change the entire borrowed image, then request a rectangle. Check all pixels,
    # including those outside the clip inside the window, at each notification.
    areas = [(37, 53, 109, 64), (-7, -8, 18, 22), (717, 479, 60, 19), (0, 0, WIDTH, HEIGHT)]
    for i, (x, y, w, h) in enumerate(areas, 2):
        m.mem_write(PIXELS, BACKGROUND)
        part = bytearray(BACKGROUND)
        x1, y1 = max(0, x), max(0, y)
        rect(part, pixels, X + x1, Y + y1, min(WIDTH, x + w) - x1, min(HEIGHT, y + h) - y1)
        r.frame(i, part, REDRAW, (WIN, x & 0xffffffff, y & 0xffffffff, w, h), stalls=2 if i == 3 else 0)
    r.call(REDRAW, (WIN, WIDTH, 0, 2, 2), None)
    v.require(r.load(STATE + 4) == 5 and m.mem_read(PIXELS, 4 * N) == expected, "repaints")
    print("PASS: partial, clipped top left and bottom right, full, outside, delayed acknowledgement")
    # Canon invalidates the entire root while the opaque menu is still on top.
    # Force all four uncovered bands to need repainting, then flush the batch.
    only_menu = bytearray(4 * N)
    rect(only_menu, pixels, X, Y, WIDTH, HEIGHT)
    m.mem_write(PIXELS, bytes(only_menu))
    r.trace.clear()
    r.call(HOLD, (), 1)
    bands = [(0, 0, W, Y), (0, Y + HEIGHT, W, Y), (0, Y, X, HEIGHT),
             (X + WIDTH, Y, X, HEIGHT)]
    r.call(REDRAW, (ROOT, 0, 0, W, H), None,
           *((0xfe4891f6, (ROOT, *band), r.base_fill) for band in bands), limit=10000)
    v.require(r.trace == [0xfe4888ec, 0xfe4888ee] * 4 and r.load(STATE + 4) == 5 and
              m.mem_read(PIXELS, 4 * N) == expected, "occluded root redraw")
    r.frame(6, expected, FLUSH, (), callbacks=0,
            before=[(0xfe2bd786, (1,), 0)], after=[(0xfe2bd786, (0,), 0)])
    print("PASS: full Canon root redraw preserved Shoot, four clipped bands, one batch flush")
    r.frame(7, BACKGROUND, r.entry, (STATE, DISMISS), FINISHED,
            before=[(0xfe4891f6, (ROOT, X, Y, WIDTH, HEIGHT), r.base_fill)],
            after=[(0xfe45ea4c, (WIN,), 0)], callbacks=2)
    r.signal(result=FINISHED)
    r.signal(DISMISS, FINISHED)
    v.require(not r.load(STATE + 8) and not r.load(WIN) and not r.load(ROOT + 40)
              and r.load(MANAGER + 12) == ROOT and m.mem_read(ASSET, len(data)) == data,
              "destroy or image lifetime")
    print("PASS: stock root repaint and unlink, no automatic reopen")
    m.mem_write(STATE, r.initial)
    guards(r, data)
    print("OFFLINE: host post-dispatch call, allocator, root fill, kernel and peer. No scanout.")


def main(out, rom_path, elf):
    rom, core, _ = inputs(out, rom_path)
    record = (out / RECORD).read_bytes()
    v.require(sha256(record).hexdigest() == RECORD_HASH, "V9 symbol record")
    symbols = json.loads(record)["symbols"]
    pixels = check_active((rom, core, symbols))["shoot"]
    replay(rom, elf, pixels, core, symbols)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
