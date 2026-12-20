"""Replay the linked 5DS redraw task against protected Canon screen metadata."""
from hashlib import sha256
from pathlib import Path
import struct
import sys
import zlib

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_PROT_READ, UC_PROT_WRITE
from test_screen import A, B, H, N, RGB, RGB_PIXELS, SLOT, W, descriptor
from test_fonts import replay as load_fonts
from test_services import REGS
from test_tasks import Batch, LOCK, SLEEP, UNLOCK
from test_worker import GIVE, NAME, SEM, TAKE, context, inputs, private_heap, v

TASK = "redraw_task"
FRAME = 0x02001000
SIZE = N * 4
MARGIN = 30 * W + 120


class Display(Batch):
    locked = False
    fault = None
    owns = False

    def boot(self, data):
        super().boot(data)
        self.s = data[2]
        m = self.cpu
        # Only descriptor pages are mapped. Keep them read-only, including
        # the final partial page shared with each Canon pixel plane.
        for ptr in (RGB, A, B):
            m.mem_map(ptr & ~4095, 4096, UC_PROT_READ)
        m.mem_write(RGB, descriptor(RGB, RGB_PIXELS))
        m.mem_write(SLOT - 4, struct.pack("<5I", 1, RGB, A, B, A))
        m.mem_protect(0xd000, 4096, UC_PROT_READ)
        m.mem_map(FRAME, (SIZE + 4095) & ~4095, UC_PROT_READ | UC_PROT_WRITE)
        self.guard = b"\xa5" * 64
        m.mem_write(FRAME + SIZE, self.guard)
        self.dirty = self.s["ml_refresh_display_needed"]
        self.valid = self.s["eos5ds_frame_valid"]
        self.frame = self.s["eos5ds_frame"]
        self.canvas = next(addr for addr, n in self.allocations if n == N)
        self.store(self.dirty, 0)
        self.screen(True)
        # Avoid per-instruction Python hooks for millions of pixel operations.
        # Preserve the task entry and all service boundaries.
        m.hook_del(self.step_hook)
        for start, end in ((0, 0xffff), (0x80000000, 0xffffffff)):
            m.hook_add(UC_HOOK_CODE, self.step, begin=start, end=end)
        for addr in (self.batch[TASK].entry, self.batch["notifybox_task"].entry,
                     self.batch["menu_task"].entry, self.batch["menu_redraw_task"].entry,
                     self.s["__mem_malloc"], self.s["__mem_free"],
                     self.s["memset"], self.s["ml_assert_handler"]):
            m.hook_add(UC_HOOK_CODE, self.step, begin=addr, end=addr)
        m.ctl_flush_tb()

    def respond(self, pc, a, b, c, d):
        if not hasattr(self, "frame"):
            return super().respond(pc, a, b, c, d)
        if pc == self.s["__mem_malloc"]:
            v.require(self.active and not self.locked and not self.owns and a == SIZE and b == 8,
                      "private frame allocation")
            if self.fault == "memory":
                return 0
            self.owns = True
            return FRAME
        if pc == self.s["__mem_free"]:
            v.require(a == FRAME and self.owns and not self.locked and
                      not self.load(self.valid) and not self.load(self.frame), "frame retirement")
            self.owns = False
            self.cpu.mem_write(FRAME, b"\xaa" * 32)
            return 0
        if pc in (LOCK, UNLOCK):
            v.require(a == 0x120 and self.locked == (pc == UNLOCK), "display lock balance")
            if pc == LOCK:
                v.require(b == 20, "unbounded display lock")
                if self.fault == "busy":
                    return 9
            self.locked = pc == LOCK
            return 0
        if pc == self.s["memset"]:
            v.require(self.canvas <= a and a + c <= self.canvas + N, "canvas write")
        return super().respond(pc, a, b, c, d)

    def tick(self, fault=None):
        self.fault = fault
        self.advance(TASK, limit=18000000)
        if not self.batch[TASK].exited:
            self.check_wait(TASK, 500 if fault == "memory" else 50)
        v.require(not self.locked and self.cpu.mem_read(FRAME + SIZE, 64) == self.guard,
                  "frame guard or lock")
        self.fault = None

    def invoke(self, name, *args):
        self.call(self.s[name], args, None, limit=50000)
        return self.cpu.reg_read(REGS[0])

    def during(self, addr, value):
        def inject(cpu, kind, target, size, word, unused):
            v.require(self.locked and not self.load(self.valid), "unprotected frame update")
            self.store(addr, value)
        mid = FRAME + SIZE // 2
        hook = self.cpu.hook_add(UC_HOOK_MEM_WRITE, inject, begin=mid, end=mid)
        self.tick()
        self.cpu.hook_del(hook)
        v.require(self.load(addr) == value and not self.load(self.valid), "mid-frame change")


def check_budget(data):
    # Use linked ML guard accounting after task release. No shooting
    # allocator or other backend may be queried, even on allocation failure.
    r = context(*data)
    s = data[2]
    private_heap(r, 0x800000, 0xa0000, 0x201)
    r.cpu.mem_map(FRAME, SIZE + 4096, UC_PROT_READ | UC_PROT_WRITE)
    r.store(s["mem_sem"], SEM)
    r.store(s["ml_started"], 1)
    take, give = (TAKE, (SEM, 0), 0), (GIVE, (SEM,), 0)
    request = (SIZE, 8, NAME, 1)
    ample = SIZE + 0x200000

    def report(total, free):
        r.store(total, ample)
        r.store(free, available)
        return 0

    def region(ptr):
        r.store(ptr, largest)
        return 0

    info = (0xfe3f41d8, (None, None), report)
    contiguous = (0xfe3f41e0, (None,), region)
    for available, largest, result in ((SIZE + 0x100000, ample, None),
                                       (ample, SIZE - 1, None), (ample, ample, 0),
                                       (ample, ample, FRAME)):
        calls = [take, info]
        if available == ample:
            calls.append(contiguous)
        if result is not None:
            calls.append((0xfe3f4510, (SIZE + 32,), result))
        r.call(s["__mem_malloc"], request, FRAME + 16 if result else 0, *calls, give, limit=30000)
        v.require(r.load(s["alloc_total"]) == (SIZE if result else 0), "private frame budget")
    r.call(s["__mem_free"], (FRAME + 16,), None, take, (0xfe3f4520, (FRAME,), 0), give,
           limit=10000)
    v.require(not r.load(s["alloc_total"]) and not r.load(s["alloc_total_with_memcheck"]),
              "frame accounting after free")
    print("PASS: persistent memory reserve, fragmented pool, null allocation and guarded free")


def install_fonts(data, r):
    # Reuse the linked font loader's verified RBF objects, outside the task
    # batch's synthetic heap. They remain read-only during glyph rendering.
    base = 0x3000000
    fonts = load_fonts(data, base=base)
    m = r.cpu
    m.mem_map(base, 0x50000, UC_PROT_READ)
    # The menu also uses named width/height fields to position its rows.
    metrics = ("font_canon", "font_small", "font_med", "font_med_large", "font_large")
    spans = [(base, 0x50000), (r.s["font_dynamic"], 8 * 12), (r.s["dyn_fonts"], 4)]
    for ptr, n in spans + [(r.s[name], 12) for name in metrics]:
        m.mem_write(ptr, bytes(fonts.cpu.mem_read(ptr, n)))


def check_notification(data, r):
    install_fonts(data, r)
    m = r.cpu
    text = b"Magic Lantern   |   EOS 5DS"
    msg = 0x10b000
    m.mem_write(msg, text + b"\0")
    name = "notifybox_task"
    r.advance(name)
    r.check_wait(name, 500)
    r.invoke("NotifyBox", 100, msg)
    r.advance(name, limit=1000000)
    v.require(r.batch[name].wait[:2] == (SLEEP, 50) and r.load(r.dirty),
              "notification did not draw")
    r.tick()
    pixels = bytes(m.mem_read(FRAME, SIZE))
    v.require(sha256(pixels).hexdigest() ==
              "48de3536efab1e38a6fd72deff674424d8e3732fca2fa8ed0654e61f5bce12d0",
              "notification pixels")
    print("PASS: linked notification task, bundled font glyphs and full-frame digest")
    v.require(r.load(r.valid) and not r.load(r.dirty), "notification frame")
    return pixels


def run(data):
    check_budget(data)
    r = context(*data, replay_type=Display)
    r.boot(data)
    m = r.cpu
    for bad in (0, 3, 0x100000, 0x40000100, 0xc0000000, RGB + 1):
        r.store(SLOT, bad)
        v.require(not r.invoke("eos5ds_screen"), "invalid descriptor address")
    r.store(SLOT, RGB)
    for offset, value in enumerate((0, RGB_PIXELS + 4, 1, 0x1000102, W + 1, 539, 0)):
        r.store(RGB + 4 * offset, value)
        v.require(not r.invoke("eos5ds_screen"), "invalid MARV field")
        m.mem_write(RGB, descriptor(RGB, RGB_PIXELS))
    v.require(r.invoke("eos5ds_screen") == RGB, "stock surface")
    r.tick()
    v.require(not r.owns, "idle redraw allocated")
    for fn in ("bmp_vram", "bmp_vram_real", "bmp_vram_idle"):
        v.require(r.invoke(fn) == r.canvas + MARGIN, "indexed viewport")
    v.require(not r.invoke("BMP_VRAM_START", RGB_PIXELS), "Canon address accepted")
    r.invoke("bmp_idle_copy", 1, 1)
    r.invoke("clrscr")
    r.invoke("bmp_fill", 8, -122, -31, 3, 2)
    r.invoke("bmp_fill", 1, 0, 0, 2, 1)
    r.invoke("bmp_fill", 2, 839, 509, 10, 10)
    r.invoke("bmp_fill", 4, 840, 510, 1, 1)
    viewport = r.canvas + MARGIN
    for x, y in ((840, 0), (-121, 0), (0, -31), (0, 510)):
        r.invoke("bmp_putpixel_fast", viewport, x, y, 1)
    r.invoke("bmp_putpixel_fast", RGB_PIXELS, 1, 1, 8)
    r.invoke("bmp_putpixel", 4, 3, 6)
    expected = bytearray(SIZE)
    struct.pack_into("<I", expected, (MARGIN + 3 * W + 4) * 4, 0xff009900)
    for i, color in ((0, 0xffea0001), (MARGIN, 0xffebebeb), (MARGIN + 1, 0xffebebeb),
                     (N - 1, 0xff000000)):
        struct.pack_into("<I", expected, i * 4, color)
    r.screen(False)
    r.tick()
    r.screen(True)
    r.store(SLOT - 4, 0)
    r.tick()
    v.require(not r.owns and r.load(r.dirty), "off or released screen")
    r.store(SLOT - 4, 1)
    r.tick("memory")
    v.require(not r.owns and r.load(r.dirty), "memory failure")
    r.tick("busy")
    v.require(not r.load(r.valid) and r.load(r.dirty), "busy drawing lock")
    r.tick()
    v.require(r.load(r.valid) and not r.load(r.dirty) and r.load(r.frame) == FRAME and
              m.mem_read(FRAME, SIZE) == expected, "all 518400 pixels")
    r.invoke("refresh_yuv_from_rgb")
    r.during(r.dirty, 1)
    r.tick()
    v.require(r.load(r.valid) and not r.load(r.dirty), "redraw retry")
    r.invoke("rgba_buffer_clear")
    r.tick()
    v.require(r.load(r.valid) and not any(m.mem_read(FRAME, SIZE)), "full transparent clear")
    pixels = check_notification(data, r)
    r.invoke("refresh_yuv_from_rgb")
    r.during(SLOT - 4, 0)
    r.tick()
    v.require(not r.owns and r.load(r.dirty), "lost surface")
    r.store(SLOT - 4, 1)
    r.tick()
    replacement = RGB + 0x1000000
    m.mem_map(replacement & ~4095, 4096, UC_PROT_READ)
    m.mem_write(replacement, descriptor(replacement, replacement - SIZE))
    r.invoke("refresh_yuv_from_rgb")
    r.during(SLOT, replacement)
    r.tick()
    v.require(r.load(r.s["rgb_vram_info"]) == replacement and r.load(r.valid) and
              m.mem_read(FRAME, SIZE) == pixels, "replacement surface did not recover")
    r.screen(False)
    r.tick()
    v.require(not r.owns and not r.load(r.valid) and r.load(r.dirty), "display off release")
    r.screen(True)
    r.during(r.s["ml_shutdown_requested"], 1)
    r.advance("notifybox_task")
    v.require(r.batch["notifybox_task"].exited, "active notification shutdown")
    if not r.batch[TASK].exited:
        r.tick()
    v.require(r.batch[TASK].exited and not r.owns and not r.load(r.frame), "shutdown cleanup")
    print("PASS: protected Canon surfaces, 960x540 private RGBA, clipping, clear and dirty retry")
    print("PASS: allocation and lock failure, screen loss, replacement, off and mid-frame shutdown")
    return pixels


def preview(path, pixels):
    # Serialize the linked renderer's little-endian ARGB words as RGBA PNG.
    def chunk(tag, content):
        return (struct.pack(">I", len(content)) + tag + content +
                struct.pack(">I", zlib.crc32(tag + content)))

    rgba = bytearray(pixels)
    rgba[::4], rgba[2::4] = pixels[2::4], pixels[::4]
    rows = b"".join(b"\0" + rgba[i:i + W * 4] for i in range(0, SIZE, W * 4))
    with path.open("xb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(rows)))
        f.write(chunk(b"IEND", b""))


if __name__ == "__main__":
    pixels = run(inputs())
    if len(sys.argv) == 5 and sys.argv[3] == "--preview":
        preview(Path(sys.argv[4]), pixels)
