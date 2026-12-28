"""Run the packaged 5DS.114 static menu on synthetic DryOS and display services."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile

from unicorn import UC_HOOK_CODE, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1
import test_dispatch as kernel
import test_dual
import test_gui_start as boot
import test_identity
from test_gui_start import GUI, QUEUE, RING, ROOT, WIN, PIXELS, READY, MANAGER
from test_lcd import COPY, LOG, RW, CONTEXT, stock, words, SEM, MSG, SLOTS, RING as DISPLAY
from test_services import STACK
from test_static import Window, BACKGROUND, W, H, X, Y, WIDTH, HEIGHT, OPEN, FINISHED, cache
from verify import CORE, STUBS, v
from verify_v10 import ASSET_HASH, RECORD, RECORD_HASH, inputs, manifest

GUI_TOP = 0x116000
NEXT, PREV = 0x2e1054, 0x2e1000
RX = UC_PROT_READ | UC_PROT_EXEC
LED = 0xd20b089c
STOP_EVENT = 0xfe3f4498
ALLOC, FREE = 0xfe45e9a8, 0xfe45ea4c


def expected_pixels(core, s):
    start = s["shoot"] - CORE
    data = core[start:start + 10070]
    v.require(sha256(data).hexdigest() == ASSET_HASH, "embedded snapshot")
    palette = [data[i:i + 4] for i in range(0, 64, 4)]
    pixels = bytearray(BACKGROUND)
    for y in range(HEIGHT):
        lo, hi = struct.unpack_from("<HH", data, 64 + 2 * y)
        row = b"".join(palette[a & 15] * (a >> 4) for a, in
                       struct.iter_unpack("<H", data[1026+lo*2:1026+hi*2]))
        v.require(len(row) == WIDTH * 4, "snapshot width")
        off = ((Y + y) * W + X) * 4
        pixels[off:off+len(row)] = row
    return pixels


class Boot(Window):
    drive_limit = 9000000
    sync_trace = (0xfe1e310e, 0xfe24d1d0)

    def __init__(self, rom, core, symbols, packets):
        super().__init__(rom, None, None, core, symbols)
        self.s = symbols
        self.trace = []
        self.startup = []
        self.invocations = []
        self.stop_at = None
        self.fault = None
        self.templates = boot.prepare(self, rom, core, symbols, packets)
        self.store(0x517c, 1)
        self.store(0x5170, 0x106000)
        self.store(0x5178, 0x107000)
        self.code.extend([(0xfe5bb2ca, 0xfe5bb2e0), (0xfe290dd6, 0xfe290df8),
                          (ALLOC, FREE), (FREE, 0xfe45ead2), (0xfe1e314a, 0xfe1e31a4)])
        self.panel = symbols["panel"]
        self.code.extend([(0xfe12b30c, 0xfe12b3bc), (0xfe13fb34, 0xfe13fb3a),
                          (0xfe12b89a, 0xfe12b8ec), (0xfe2fe6da, 0xfe2fe860),
                          (0xfe12b53a, 0xfe12b580), (0xfe12b7e8, 0xfe12b800)])

    def start_core(self, s):
        self.cpu.emu_start(CORE, s["sync_caches"], count=100000)

    def boot(self, rom, s):
        m = self.cpu
        m.mem_map(0, 0x4000, RX)
        m.mem_map(0x5000, 0x1000, RW)
        m.mem_map(0x80000000, 0xe000, RX)
        m.mem_map(PREV, 0x1000, RW)
        m.mem_map(LED & ~4095, 4096, RW)
        for offset in (0xa0108, 0xa0114):
            source, lo, hi = struct.unpack_from("<III", rom, offset)
            m.mem_write(lo, rom[source - 0xfe000000:source - 0xfe000000 + hi - lo])
        self.code += [(CORE, s["_text_end"]), (0x80000836, 0x8000085e),
                      (0x80001722, 0x80001746), (0xfe48877c, 0xfe4887a2)]
        m.hook_add(UC_HOOK_CODE, self.step, begin=0x80000000, end=0x8000dfff)
        m.hook_add(UC_HOOK_CODE, self.step, begin=0, end=0x3fff)
        for name in ("boot_pre_init_task", "v10_post_init", "my_task_dispatch_hook",
                     "ml_gui_main_task", "v10_event", "paint", "boot_post_init_task",
                     "my_big_init_task", "start_registered_task"):
            m.hook_add(UC_HOOK_CODE, self.visit, name, begin=s[name], end=s[name])
        m.reg_write(UC_ARM_REG_SP, STACK)
        m.mem_write(s["_bss_start"], b"\xa5" * (s["_bss_end"] - s["_bss_start"]))
        self.start_core(s)
        v.require(m.reg_read(UC_ARM_REG_PC) == s["sync_caches"], "core startup")
        reloc, end = s["_reloc"], s["_bss_end"]
        v.check_relocated(rom[0xa0000:0xa0140] + rom[0xee2fc:0xee39c],
                          m.mem_read(reloc, 0x1e0), s)
        self.code.append((reloc + 0x140, reloc + 0x1e0))
        # The relocated cstart now lives in the application's BSS.
        pages = ((reloc + 0x1e0 + 4095) & ~4095) - (reloc & ~4095)
        m.mem_protect(reloc & ~4095, pages, RW | UC_PROT_EXEC)
        info = STACK - 0x7c

        def zero(dst, size):
            m.mem_write(dst, bytes(size))
            return 0

        def create(buf, entry, arg):
            v.require(struct.unpack("<8I", m.mem_read(buf, 32)) ==
                      (0x2e8000, 0xe4000, end, 0x2e0df4 - end, 0x2e0df4, 0x2e8000, 34, 119),
                      "DryOS bounds")
            return 0

        self.call((reloc + 0x140) | 1, (), None, (STUBS["bzero32"], (info, 0x78), zero),
                  (STUBS["create_init_task"], (info, s["my_init_task"], 0), create))
        v.require(self.load(s["ml_reserved_mem"]) == end - CORE, "reservation")
        args = (17, 34, 51, 68)
        init = (STUBS["init_task"] & ~1, args, 0x13579bdf)
        self.store(kernel.SLOT, 0x110701)
        self.call(s["my_init_task"], args, 0x13579bdf, init)
        v.require(self.load(kernel.SLOT) == 0x110701, "foreign slot")
        self.store(kernel.SLOT, 0)
        self.call(s["my_init_task"], args, 0x13579bdf, (0x268, (0, 15), 0), init)
        v.require(self.load(LED) == 0xc0003, "loader LED not released")
        v.require(self.load(kernel.SLOT) == s["my_task_dispatch_hook"] and
                  self.load(s["ml_used_mem"]) == end - CORE, "V10 pre-init")

        if "manager_start" in s and not getattr(self, "real_constructor", False):
            # Isolated GUI and sequencer tests omit the property factory.
            # Supply its normal completion words only for those fixtures.
            # Constructor replays start cold and must publish their own.
            self.store(0x512c, 0xfe0f15bd)
            self.store(0x5130, 8)

    def visit(self, cpu, pc, size, name):
        self.invocations.append(name)
        v.require(name not in ("boot_post_init_task", "my_big_init_task",
                               "start_registered_task"), "dormant worker")

    def switch(self):
        saved = self.code
        kernel.construct(self, NEXT, kernel.GUI, 0, GUI_TOP - 8192, 8192, 0x17)
        self.code = saved
        hook = self.load(kernel.SLOT)
        frame = self.load(NEXT + 80)
        for loc, bad in [(NEXT + 12, kernel.GUI + 4), (NEXT + 16, 1), (NEXT + 32, 4096),
                         (NEXT + 48, PREV), (NEXT + 80, frame - 8), (frame + 56, kernel.GUI),
                         (frame + 60, 0x13)]:
            old = self.load(loc)
            self.store(loc, bad)
            self.call(hook, (4, PREV, NEXT), None)
            v.require(self.load(kernel.SLOT) == hook and self.load(NEXT + 12) != self.gui,
                      "invalid GUI accepted")
            self.store(loc, old)
        self.store(kernel.CURRENT, PREV)
        self.call(0x80000837, (NEXT, 4), None,
                  (0x80006e0e, (NEXT + 80, 0, PREV + 80), 0))
        v.require(self.load(NEXT + 12) == self.gui and self.load(kernel.CURRENT) == NEXT and
                  not self.load(kernel.SLOT), "GUI switch or hook removal")

    def step(self, cpu, pc, size, data):
        if pc == 0xfe13f986 and self.fault:
            self.store(*self.fault)
        if pc == self.stop_at and not self.pending:
            cpu.emu_stop()
            return
        super().step(cpu, pc, size, data)

    def drive(self, entry, stop, sequence):
        m = self.cpu
        if entry:
            m.mem_write(GUI_TOP - 8192, b"\xa5" * 8192)
            m.reg_write(UC_ARM_REG_SP, GUI_TOP)
        else:
            m.context_restore(self.saved)
            m.mem_write(GUI_TOP - 8192, self.stack)
            entry = self.resume
        self.pending = deque(sequence)
        self.stop_at = stop
        m.emu_start(entry, 0, count=self.drive_limit)
        self.stop_at = None
        pc = m.reg_read(UC_ARM_REG_PC)
        v.require(pc == stop and not self.pending, f"stopped at {pc:#x} with {len(self.pending)} calls")
        if stop == STOP_EVENT:
            v.require(m.reg_read(UC_ARM_REG_R0) == QUEUE and
                      m.reg_read(UC_ARM_REG_R1) == m.reg_read(UC_ARM_REG_SP),
                      "did not resume Canon event receive")
        self.saved = m.context_save()
        self.stack = bytes(m.mem_read(GUI_TOP - 8192, 8192))
        self.resume = pc | int(stop == ALLOC)
        v.require(self.stack[:64] == b"\xa5" * 64, "stack guard")

    def queue(self, start):
        # FE5BB2CA submits command 3 on this same ring before XimrExe.
        self.sync_index = (self.load(DISPLAY + 0x10) + 1) % 32
        return self.sync_index

    def synchronize(self, channel):
        n = self.sync_index
        v.require(self.load(DISPLAY + 0x10) == n and self.load(DISPLAY + 0x28) == (n - 1) % 32
                  and self.load(SLOTS + n * 4) == MSG + 0x400 and
                  self.cpu.mem_read(MSG + 0x400, 12) == words(3, 1, 0), "stock sync request")
        self.store(DISPLAY + 0x2c, 0)
        self.store(DISPLAY + 0x28, n)
        return 0

    def dispatch(self, calls):
        name, args, result, before, after = self.request
        calls.remove((0xfe52a31e, (0, 0x8000), 0))
        if name == self.gui:
            def zero(dst, size):
                self.cpu.mem_write(dst, bytes(size))
                return dst
            calls[1:1] = [(0xfe3f4518, (CONTEXT, 0x300), zero),
                          (COPY, (CONTEXT + 0x68, boot.SOURCE, 28), self.copy),
                          (COPY, (CONTEXT + 0x68, boot.SOURCE, 28), self.copy)]
        take = (0xfe3f44e0, (SEM, 0), 0)
        give = (0xfe3f4480, (SEM,), 0)
        calls.insert(calls.index(take) + 1, (0xfe2c09fa, (DISPLAY + 0x3c, MSG + 0x400), 0))
        v.require(calls[0][0] == 0xfe5bb2ca, "sync boundary")
        release = [] if name == self.gui else [(0xfe2c09fa, (DISPLAY + 0x3c, MSG), 0)]
        calls[:1] = [take, *release, (0xfe2c09cc, (DISPLAY + 0x3c, 12), MSG + 0x400), give,
                     take, (0xfe24d1d0, (0,), self.synchronize), give]
        sequence = [*before, *calls, (LOG, (4, 2), 0), *after]
        sequence = self.allocator(sequence)
        if name == self.gui:
            self.drive(kernel.TRAMPOLINE, STOP_EVENT if self.fault else ALLOC,
                       [(0x80006f7c, (0,), 0), *sequence])
        elif name is None:
            self.drive(None, STOP_EVENT, sequence)
        else:
            self.call(name, args, result, *sequence, limit=self.drive_limit)

    def allocator(self, sequence):
        # Keep Canon's accounting, list lookup and allocator fallback.
        # Only the underlying kernel allocation and size queries are modeled.
        def query(pool, obj, size):
            self.store(size, 48)
            return 0

        calls = []
        for address, args, result in sequence:
            if address == ALLOC:
                v.require(args == (48,), "window size")
                calls += [(0xfe3f4280, (0x107000, 48), result),
                          (0xfe3f41d0, (0x107000, result, None), query)]
            elif address == FREE:
                calls += [(0xfe3f41d0, (0x107000, WIN, None), query),
                          (0xfe3f4290, (0x107000, WIN), 0)]
            else:
                calls.append((address, args, result))
        return calls

    def event(self, kind, param):
        ptr = RING + 16 * self.load(GUI + 0x28)
        if kind == 3:
            entry = 0xfe12b351 if param == 0x15 else 0xfe12b30d
            args = (0xfe0f2b43 if param == 0x15 else 0xfe0f2a9d, 0x8000, 0)
        else:
            entry, args = 0xfe12b397, (param, 0, 0)
        self.call(entry, args, None, (LOG, (0x85, 3), 0),
                  (0xfe3f4440, (), 0x99), (0xfe3f4448, (0x99,), 0),
                  (0xfe3f4490, (QUEUE, ptr), 0))
        v.require(self.cpu.mem_read(ptr, 8) == words(kind, param) and
                  self.load(GUI + 12) == 1, "stock event producer")

        def receive(queue, dst, wait):
            self.store(dst, ptr)
            return 0

        obj = 0x1c314 if param == 0x15 else 0x20800
        stock = (0xfe2fc618, (param, 0, 0), 0)
        if kind == 3:
            stock = (0xfe513238, (0x1000014e if param == 0x15 else 0x1000014f,
                                  0, obj, 3), 0)
        return (STOP_EVENT, (QUEUE, None, 0), receive), [(LOG, (0x84, 1), 0), stock]

    def shutdown(self, param, *, free=True):
        self.trace.clear()
        receive, canon = self.event(3, param)
        release = [(FREE, (WIN,), 0)] if free else []
        self.drive(None, STOP_EVENT, self.allocator([receive, *release, *canon]))
        v.require(not self.trace and not self.load(GUI + 12) and
                  not self.load(MANAGER + 44) and self.load(self.panel) == FINISHED and
                  self.load(0x5174) == 48,
                  "shutdown redrew, lost event or left suppression active")
        if free:
            v.require(not self.load(WIN) and not self.load(ROOT + 40) and
                      self.load(MANAGER + 12) == ROOT, "stale window")

    def dismiss(self):
        receive, canon = self.event(0, 6)
        self.frame(2, BACKGROUND, None, (),
                   before=[receive, (0xfe4891f6, (ROOT, X, Y, WIDTH, HEIGHT), self.base_fill)],
                   after=[(FREE, (WIN,), 0), *canon], callbacks=2)
        v.require(self.load(self.panel) == FINISHED and not self.load(GUI + 12) and
                  not self.load(WIN) and self.load(MANAGER + 12) == ROOT, "dismiss")

    def start(self, pixels, *, oom=False, fault=None, drop=False):
        self.switch()
        self.fault = fault
        before, after = boot.services(self)
        i = before.index((0xfe1e314a, (), 0))
        # FE1E314A constructs the actual ring once. It stays live across refreshes.
        before[i:i+1] = [
            (0xfe3f4368, (None, 0), 0x105000), (0xfe24d168, (0, 0xfe1e3141, 0), 0),
            (0xfe24d1fc, (), 0), (0xfe24d26c, (), 0),
            (0xfe2c0986, (DISPLAY + 0x3c, DISPLAY + 0xe8, 0x1318, 4), 0),
            (0xfe3f43f8, (0xfe1e31d8, 1), SEM),
            (0xfe3f43d0, (0x105000, 1, 0), 0), (0xfe3f43c8, (0x105000, 1), 0)]
        self.frame(0, BACKGROUND, self.gui, (), before=before, after=after)
        v.require(self.startup == [0xfe12b8f4, 0xfe13f5c6, 0xfe13f814, 0xfe13f96c,
                                   0xfe0f15bc, 0xfe13f97a, 0xfe13f986], "Canon callback order")
        if fault or oom:
            if oom:
                self.drive(None, STOP_EVENT, [
                    (0xfe3f4280, (0x107000, 48), 0), (0xfe3f41c8, (0x107000, None), 0),
                    (LOG, (4, 2), 0), (0xfe3f4510, (12,), 0), (LOG, (4, 6), 0)])
            v.require(not self.load(self.panel + 4) and not self.load(self.panel + 8) and
                      not self.load(ROOT + 40) and not self.load(WIN) and
                      self.cpu.mem_read(PIXELS, 4 * W * H) == BACKGROUND and
                      self.load(self.s["attempted"]) == 1, "failed stock fallback")
            return
        self.cpu.mem_protect(boot.OUTPUT, (boot.OUT_BYTES + 4095) & ~4095, UC_PROT_READ)
        if not self.open_window(pixels, drop):
            return
        v.require(self.load(self.panel) == OPEN and self.load(self.panel + 4) == 1 and
                  self.load(self.panel + 8) == WIN and self.load(MANAGER + 12) == WIN,
                  "menu did not open")
        v.require(self.invocations[-3:] == ["ml_gui_main_task", "v10_event", "paint"] and
                  self.load(0x5174) == 96, "actual activation or allocation count")

    def open_window(self, pixels, drop):
        self.frame(1, pixels, None, (), before=[(ALLOC, (48,), WIN)], drop=drop)
        return True

    def repaint(self, pixels):
        # A stale alias or an outstanding command must prevent CPU stores.
        m = self.cpu
        m.mem_write(PIXELS, BACKGROUND)
        self.call(0xfe4890fd, (), 1)
        args = (WIN, 0, 0, WIDTH, HEIGHT)
        for loc, bad in ((DISPLAY + 0x28, 17), (boot.SOURCE + 4, PIXELS | 0x40000000),
                         (0xdb5c, 0), (0x5bb18 + 0x6c, 0)):
            old = self.load(loc)
            self.store(loc, bad)
            self.call(0xfe48904d, args, None, limit=10000)
            v.require(self.load(self.panel + 4) == 1 and not self.load(0xdb70) and
                      m.mem_read(PIXELS, 4 * W * H) == BACKGROUND, "unexpected pixel write")
            self.store(loc, old)
        self.call(0xfe489105, (), 0)
        self.call(0xfe4890fd, (), 1)
        self.call(0xfe48904d, args, None, limit=8000000)
        v.require(self.load(self.panel + 4) == 2 and self.load(0xdb70) == 1 and
                  m.mem_read(PIXELS, 4 * W * H) == pixels, "eligible repaint")


def main(out, rom_path):
    rom, core, image = inputs(out, rom_path)
    raw = (out / RECORD).read_bytes()
    record = json.loads(raw)
    v.require(sha256(raw).hexdigest() == RECORD_HASH and
              (out / "SHA256SUMS").read_bytes() == manifest(out).encode(), "symbol record or manifest")
    data = rom, core, record["symbols"]
    for ready in (1, 64, None):
        test_dual.run(data, record["loader"], image, False, ready)
    pixels = expected_pixels(core, record["symbols"])
    packets = stock(rom)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp / "autoexec.bin").write_bytes(image)
        (tmp / "application.json").write_bytes(raw)
        test_identity.run(tmp, rom)
    r = Boot(*data, packets)
    cache(r)
    r.start(pixels)
    print("PASS: packaged GUI, original callback and stock sync + XIMR, stack touched",
          len(r.stack.lstrip(b"\xa5")), "of 8192 bytes")
    r.shutdown(0x15)
    r.shutdown(0x20, free=False)
    print("PASS: GUI suspend then abort, no new frame and one release")
    r = Boot(*data, packets)
    r.start(pixels)
    r.dismiss()
    r.shutdown(0x20, free=False)
    print("PASS: MENU repaint, release and key forwarding, then abort")
    r = Boot(*data, packets)
    r.start(pixels)
    r.repaint(pixels)
    r.shutdown(0x20)
    print("PASS: four suppressed paints, eligible repaint, quiet abort while held")
    r = Boot(*data, packets)
    r.start(pixels)
    r.store(0xdb5c, 0)
    r.store(0xed94, 0)
    r.shutdown(0x20)
    print("PASS: missing surface and display queue at abort")
    for fault in [(READY, 0), (MANAGER + 32, 1), (0x517c, 0), (DISPLAY + 0x28, 17),
                  (boot.SOURCE + 4, PIXELS | 0x40000000)]:
        r = Boot(*data, packets)
        r.start(pixels, fault=fault)
    r = Boot(*data, packets)
    r.start(pixels, oom=True)
    print("PASS: five startup rejections and window allocation exhaustion")
    r = Boot(*data, packets)
    r.start(pixels, drop=True)
    v.require(r.load(DISPLAY + 0x10) != r.load(DISPLAY + 0x28) and
              r.load(0xdb70) == 1, "lost reply mistaken for completion")
    print("PASS: withheld peer reply still blocks the stock sender at the harness stop")
    print("OFFLINE: modeled DryOS, memory, root fill, hardware and peer responses.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
