"""V11. Replay the actual passive boot and GUI with a silent display peer."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

from unicorn import UC_PROT_READ, UC_PROT_NONE
import test_dual
import test_identity
import test_gui_start as boot
import verify_v10 as shared
import verify_v11 as profile
from test_v10 import (Boot, DISPLAY, ALLOC, FREE, STOP_EVENT, GUI, PIXELS,
                      WIN, ROOT, READY, MANAGER, LOG, expected_pixels, stock, words, RW, v)
from test_static import (BACKGROUND, W, H, X, Y, WIDTH, HEIGHT, FINISHED, FAILED,
                         CLIP, DIRTY, REDRAW, cache)


class Passive(Boot):
    drive_limit = 16000000
    overflow = False
    interrupt = None
    background = BACKGROUND

    def protect_ring(self, mode):
        self.cpu.mem_protect(DISPLAY & ~4095, 8192, mode)

    def protect_pixels(self, mode):
        self.cpu.mem_protect(boot.INPUT, (boot.IN_BYTES + 4095) & ~4095, mode)

    def ring(self):
        return bytes(self.cpu.mem_read(DISPLAY, 0x1400))

    def step(self, cpu, pc, size, data):
        if pc == self.interrupt and self.load(self.panel + 8) == WIN:
            self.store(DISPLAY + 0x28, 17)
            self.interrupt = None
        super().step(cpu, pc, size, data)

    def open_window(self, pixels, drop):
        # Canon's own startup frame has returned. Forbid ARM writes to the
        # queue and supply no interrupt, acknowledgement or display service.
        self.trace.clear()
        self.protect_ring(UC_PROT_READ)
        before = self.ring()
        self.cpu.mem_write(PIXELS, self.background)
        sequence = [(ALLOC, (48,), WIN)]
        rejecting = self.overflow or self.interrupt is not None
        if rejecting:
            self.protect_pixels(UC_PROT_READ)
            sequence.append((FREE, (WIN,), 0))
        self.drive(None, STOP_EVENT, self.allocator(sequence))
        v.require(not self.load(DIRTY) and self.load(MANAGER + 24) == 7 and
                  self.cpu.mem_read(CLIP, 16) == words(0, 0, W, H), "owner/clip/dirty")
        if rejecting:
            v.require(not self.interrupt and not self.load(self.panel + 4) and
                      not self.load(self.panel + 8) and not self.load(ROOT + 40) and
                      self.load(MANAGER + 12) == ROOT and self.load(0x5174) == 48 and
                      self.cpu.mem_read(PIXELS, 4 * W * H) == self.background and
                      self.load(self.panel) == (FAILED if self.overflow else FINISHED),
                      "rejected opening leaked a window or changed pixels")
            return False
        v.require(self.trace == [0xfe4888ec, 0xfe4888ee] and before == self.ring()
                  and self.cpu.mem_read(PIXELS, 4 * W * H) == pixels,
                  "initial paint submitted work or changed the wrong pixels")
        return True

    def stock_refresh(self, pixels, *, drop=False):
        # One ordinary full-screen root invalidation. Composite the two
        # windows with one command pair, even without batching.
        self.protect_ring(RW)
        self.frame(1, pixels, REDRAW, (ROOT, 0, 0, W, H), callbacks=2,
                   before=[(0xfe4891f6, (ROOT, 0, 0, W, H), self.base_fill)],
                   drop=drop, stalls=0 if drop else 2)
        self.protect_ring(UC_PROT_READ)
        v.require(self.load(self.panel + 4) == 2, "missing menu during root redraw")

    def close(self, key, expected):
        before = self.ring()
        self.trace.clear()
        receive, canon = self.event(0, key)
        self.drive(None, STOP_EVENT, self.allocator([receive, (FREE, (WIN,), 0), *canon]))
        v.require(not self.trace and self.ring() == before and not self.load(DIRTY)
                  and self.cpu.mem_read(PIXELS, 4 * W * H) == expected
                  and self.load(self.panel) == FINISHED and not self.load(self.panel + 8)
                  and not self.load(WIN) and not self.load(ROOT + 40)
                  and self.load(MANAGER + 12) == ROOT and not self.load(MANAGER + 44)
                  and not self.load(GUI + 12), "key teardown")

    def event(self, kind, param):
        receive, canon = super().event(kind, param)
        if kind != 3:
            return receive, canon
        # Run FE513238 itself down to the DryOS queue. Verify the callback
        # record produced for this event before accepting the queue send.
        entry, (prop, zero, obj, size), _ = canon.pop()
        v.require(entry == 0xfe513238 and not zero and size == 3, "notification")
        if (entry, 0xfe513260) not in self.code:
            self.code.extend([(entry, 0xfe513260), (0xfe513354, 0xfe51342a),
                              (0xfe513122, 0xfe513128)])
        sem, pool, queue, wake, msg = 0x10d000, 0x10d100, 0x10d200, 0x10d300, 0x10d400
        for off, handle in [(8, sem), (16, pool), (20, queue), (32, wake)]:
            self.store(0xa3bc + off, handle)

        def get_record(handle, dst):
            self.store(dst, msg)
            return 0

        def send(handle, ptr):
            callback = 0xfe0f2b43 if param == 0x15 else 0xfe0f2a9d
            v.require(self.cpu.mem_read(ptr, 12) == words(prop, 0, obj) and
                      self.cpu.mem_read(obj, 12) == words(callback, 0x8000, 0),
                      "wrong shutdown record or callback")
            return 0

        def depth(handle, dst):
            self.store(dst, 1)
            return 0

        canon += [(0xfe2bd754, (1,), 0), (0xfe3f44e0, (sem, 0), 0),
                  (0xfe3f42e0, (pool, None), get_record), (0xfe3f4490, (queue, msg), send),
                  (0xfe3f42e8, (queue, None), depth), (0xfe3f44a8, (wake, 1), 0),
                  (0xfe3f4480, (sem,), 0), (0xfe2bd754, (0,), 0)]
        return receive, canon

    def completion(self, param, other):
        # Model later consumer dispatch separately. Run the delivered Canon
        # callback with the GUI bit pending, alone or with a second participant.
        obj = self.load(0x10d408)
        callback, mask = self.load(obj), self.load(obj + 4)
        slot = 0x4908 if param == 0x15 else 0x4910
        state, queue = 0x10d600, 0x10d700
        self.store(slot, state)
        self.cpu.mem_write(state, words(self.load(0xfe744388), 1, 0, queue, 0, 0,
                                        3, 1, mask | other))
        self.code.extend([(callback & ~1, (callback & ~1) + 10), (0xfe0fcff6, 0xfe0fd098)])
        posts = [] if other else [(0xfe3f4490, (queue, 1), 0)]
        self.call(callback, (mask,), 0, (LOG, (0, 2), 0), (LOG, (0, 3), 0),
                  (0xfe3f4440, (), 0x99), (0xfe3f4448, (0x99,), 0), *posts)
        v.require(self.load(state + 32) == other, "wrong completion mask")

    def stop(self, *, free=True):
        before = self.ring()
        self.protect_ring(UC_PROT_NONE)
        self.protect_pixels(UC_PROT_NONE)
        self.shutdown(0x15, free=free)
        self.completion(0x15, 0)
        self.shutdown(0x20, free=False)
        self.completion(0x20, 0x10)
        v.require(self.ring() == before, "shutdown changed ring")


def main(out, rom_path):
    rom, core, image = shared.inputs(out, rom_path, profile)
    raw = (out / shared.RECORD).read_bytes()
    record = json.loads(raw)
    v.require(sha256(raw).hexdigest() == profile.RECORD_HASH and
              (out / "SHA256SUMS").read_bytes() == shared.manifest(out, profile).encode(),
              "symbol record or manifest")
    data = rom, core, record["symbols"]
    for ready in (1, 64, None):
        test_dual.run(data, record["loader"], image, False, ready)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp / "autoexec.bin").write_bytes(image)
        (tmp / "application.json").write_bytes(raw)
        test_identity.run(tmp, rom)
    pixels = expected_pixels(core, record["symbols"])
    packets = stock(rom)

    def new():
        return Passive(*data, packets)

    r = new()
    cache(r)
    r.start(pixels)
    print("PASS: passive GUI returned without a second submission, stack touched",
          len(r.stack.lstrip(b"\xa5")), "of 8192 bytes")
    r.store(DISPLAY + 0x28, 17)
    r.stop()
    print("PASS: suspend/abort notifications, one free, completion masks, inaccessible ring/pixels")
    r = new()
    r.start(pixels)
    r.stock_refresh(pixels)
    r.close(6, BACKGROUND)
    r.stop(free=False)
    print("PASS: independent Canon root redraw carried menu, delayed replies, quiet MENU")
    r = new()
    r.start(pixels)
    r.store(DISPLAY + 0x28, 17)
    r.protect_pixels(UC_PROT_READ)
    r.close(11, pixels)
    r.stop(free=False)
    print("PASS: PLAY with a stuck queue, no pixel stores, no retry and no second free")
    r = new()
    r.start(pixels)
    changed = bytearray(BACKGROUND)
    off = ((Y + 10) * W + X + 2) * 4
    changed[off:off+4] = words(0xabcdef01)
    r.store(PIXELS + off, 0xabcdef01)
    r.close(0x50, changed)
    r.stop(free=False)
    print("PASS: half-press restored background and preserved newer stock pixel")
    r = new()
    r.start(pixels)
    r.store(0xdb5c, 0)
    r.store(0xed94, 0)
    r.protect_ring(UC_PROT_NONE)
    r.protect_pixels(UC_PROT_NONE)
    r.shutdown(0x20)
    r.completion(0x20, 0)
    print("PASS: direct abort after loss of both surface and queue")
    r = new()
    r.start(pixels)
    r.store(MANAGER + 44, 2)
    receive, canon = r.event(3, 0x15)
    r.trace.clear()
    r.drive(None, STOP_EVENT, r.allocator([receive, (FREE, (WIN,), 0), *canon]))
    v.require(not r.trace and r.load(MANAGER + 44) == 2 and not r.load(ROOT + 40),
              "lost pre-existing redraw nesting")
    print("PASS: suspend preserved pre-existing stock nesting")
    r = new()
    r.start(pixels)
    r.trace.clear()
    r.cpu.mem_write(PIXELS, BACKGROUND)
    r.call(0xfe4890fd, (), 1)
    for loc, bad in ((DISPLAY + 0x28, 17), (boot.SOURCE + 4, PIXELS | 0x40000000),
                     (0xdb5c, 0), (0x5bb18 + 0x6c, 0)):
        old = r.load(loc)
        r.store(loc, bad)
        r.protect_pixels(UC_PROT_READ)
        r.call(0xfe488877, (WIN, X, Y, WIDTH, HEIGHT), None, limit=10000)
        v.require(r.load(r.panel + 4) == 1 and not r.load(DIRTY), "unsafe repaint")
        r.store(loc, old)
    r.protect_pixels(RW)
    r.call(0xfe488877, (WIN, X, Y, WIDTH, HEIGHT), None, limit=8000000)
    v.require(r.load(r.panel + 4) == 2 and not r.load(DIRTY) and
              r.cpu.mem_read(PIXELS, 4 * W * H) == pixels, "passive repaint")
    r.stop()
    print("PASS: four rejected paints, valid clean repaint, shutdown during stock hold")
    for fault in [(READY, 0), (MANAGER + 32, 1), (0x517c, 0), (DISPLAY + 0x28, 17),
                  (boot.SOURCE + 4, PIXELS | 0x40000000)]:
        r = new()
        r.start(pixels, fault=fault)
        if fault[0] == DISPLAY + 0x28:
            r.protect_ring(UC_PROT_NONE)
            r.protect_pixels(UC_PROT_NONE)
            r.trace.clear()
            receive, canon = r.event(3, 0x20)
            r.drive(None, STOP_EVENT, [receive, *canon])
            r.completion(0x20, 0)
            v.require(not r.trace and not r.load(GUI + 12) and not r.load(ROOT + 40),
                      "busy at startup should leave Canon responsive")
    r = new()
    r.start(pixels, oom=True)
    r = new()
    # Six runs per row, including boundaries inside a palette run.
    pattern = bytearray(BACKGROUND)
    for y in range(HEIGHT):
        off = ((Y + y) * W + X) * 4
        pattern[off:off + WIDTH*4] = b"".join(words(y * 6 + k) * 120 for k in range(6))
    r.background = bytes(pattern)
    r.start(pixels)
    r.close(6, pattern)
    print("PASS: 2,880 background runs restored exactly")
    r = new()
    r.background = bytes((i + i // (4 * W)) % 256 for i in range(len(BACKGROUND)))
    r.overflow = True
    r.start(pixels)
    r = new()
    r.interrupt = 0xfe4888ec
    r.start(pixels)
    r.stop(free=False)
    print("PASS: five startup refusals, allocation failure, underlay overflow and late queue race")
    r = new()
    r.start(pixels)
    r.stock_refresh(pixels, drop=True)
    v.require(r.load(DISPLAY + 0x10) != r.load(DISPLAY + 0x28) and r.load(DIRTY),
              "lost Canon reply mistaken for completion")
    print("LIMIT: a lost reply to Canon's own request still blocks the stock sender")
    print("OFFLINE: modeled DryOS services, root fill, buffers and peer. No physical power test.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
