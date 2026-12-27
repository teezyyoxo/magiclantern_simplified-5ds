"""5DS.114 V13. Drive the Canon termination sequencers with a silent IPC peer."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import sys

from unicorn import UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_PC
import test_v12 as base
import verify_v13 as profile
from test_display import preview
from test_gui_start import QUEUE, RING, PIXELS
from test_lcd import EVENT
from test_services import STACK, STOP
from test_static import W, H, DIRTY
from test_v10 import (DISPLAY, FREE, GUI, WIN, ROOT, LOG, expected_pixels, stock, words, RW, v)
from test_v12 import Cooperative, LOCK, SyncStalled

CTRL, FM, REQUEST, EXECUTE, PM = range(0x3000000, 0x3005000, 4096)
MUTEX, FM_TASK, PM_TASK, TOKEN = 0x120, 0x122, 0x124, 0x126
RECV, POST, STAGE = 0xfe3f4498, 0xfe3f4490, 0xfe3f4418
INFO = (LOG, (0x8c, 22), 0)
BEGIN = (LOG, (0x8c, 3), 0)
ADAPTER = (LOG, (0x36, 3), 0)
SHUTDOWN, ABORT = 0x80010001, 0x80010002


class Blocked(Exception):
    """Synthetic DryOS receive on an empty queue."""


class Power(Cooperative):
    def setup_power(self, rom, abort):
        self.cpu.mem_map(CTRL, 0x5000, RW)
        # Use the stock three sequencer tables, including row order and callbacks.
        self.cpu.mem_write(0x4908, rom[0xeab028:0xeab0bc])
        for a, val in [(0xda6c, MUTEX), (0xda74, CTRL), (0xd2a0, CTRL), (0xd2b4, 23),
                       (CTRL, 0xfe6dd797), (0x4914, TOKEN), (0x50b0, FM), (FM+4, FM_TASK),
                       (FM+0x138, 1), (0x511c, PM), (PM+4, PM_TASK),
                       (PM+28, ABORT if abort else SHUTDOWN), (0x4928 if abort else 0x4924, 1)]:
            self.store(a, val)

    def prepare(self, rom, abort=False):
        self.code += [(0xfe000000 + a, 0xfe000000 + b) for a, b in [
            (0xf2a26, 0xf2a80), (0xf2a9c, 0xf2c36), (0xf2d8a, 0xf2e08),
            (0xf305c, 0xf31a8), (0xfce88, 0xfcfbe), (0xfcff6, 0xfd098),
            (0x5b9a8a, 0x5b9aba), (0x5b96a6, 0x5b96be),
            (0x5def9c, 0x5defe6), (0x5def4e, 0x5def92), (0x5ec9ae, 0x5eccce),
            (0x4661f4, 0x466226), (0x465a94, 0x465ab8), (0x5a7fe8, 0x5a801c), (0x5a8286, 0x5a83ba),
            (0x3f4278, 0x3f427c)]]
        self.code += [(0x8000351e, 0x80003572), (0x80004270, 0x80004290)]
        self.setup_power(rom, abort)
        self.transport()
        self.abort = abort
        self.fifo = deque()
        self.handoffs = []
        self.media = None
        self.protect_ring(RW)
        self.native()
        self.code += [(0xfe3f4328, 0xfe3f432c), (0xfe3f4330, 0xfe3f4334),
                      (0x32bc, 0x332c), (0x338a, 0x33ec)]
        self.keys = ()
        self.param = 0x20 if abort else 0x15
        self.observed = self.planned = 0
        self.prepare_refresh()

    def prepare_refresh(self):
        receive, canon = self.event(0, 8)
        self.trigger = receive, canon[0]
        self.slot = self.load(GUI + 0x28)
        self.event_ptr = RING + self.slot * 16
        self.store(GUI + 12, 0)

    def create(self, seq):
        self.seq = seq
        self.q = seq + 0x40
        priority = 0x11 if self.abort else 0x15
        return [(LOG, (0, 3), 0), (0xfe3f4510, (36,), seq),
                (0xfe3f4460, (0xfee957fe, 10), self.q),
                (0xfe3f4478, (0xfee957fe, priority, 0x1000, 0xfe0fce89, seq), 0x130)]

    def producer(self):
        return [(LOG, (0x85, 3), 0), *LOCK, (POST, (QUEUE, self.event_ptr), 0)]

    def notify(self, index):
        def post(q, value):
            v.require(not self.load(self.seq + 32) and not self.fifo, "duplicate stage")
            self.fifo.append(value)
            return 0
        return [(LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK, (POST, (self.q, index), post)]

    def stage(self, index):
        def receive(q, dst, timeout):
            v.require(self.fifo and self.fifo.popleft() == index and
                      self.load(self.seq + 28) == index, "stage order")
            self.store(dst, index)
            return 0
        return [(RECV, (self.q, None, 0), receive), (LOG, (0, 5), 0), *LOCK, BEGIN]

    def destroy(self):
        return [(LOG, (0, 5), 0), (0xfe3f4468, (self.q,), 0), (0xfe3f4520, (self.seq,), 0)]

    def suspend(self):
        def capture(task, obj, msg, cb, bit):
            v.require(self.media is None, "duplicate media suspend")
            self.media = cb, bit
            return 0
        mode, cb = (6, 0xfe0f2a9d) if self.abort else (3, 0xfe0f2a27)
        return [(LOG, (0x24, 22), 0), (0xfe3f4ffa, (2,), 0), (0xfe46eb1e, (2, mode), 0),
                (0xfe4f5b2a, (0x15, 5000), 0), (0xfe3f43b8, (FM_TASK, 0x15), 0),
                (STAGE, (FM_TASK, FM, 4, cb, 0x80), capture)]

    def media_done(self):
        v.require(not self.handoffs and not self.fifo and self.load(self.seq + 32) == 0x80
                  and self.media is not None, "file manager was skipped")
        cb, mask = self.media
        self.media = None
        self.call(cb, (mask,), 0, *self.notify(0 if self.abort else 2))

    def pause(self, steps, mask):
        def empty(*_):
            v.require(not self.fifo and not self.handoffs and self.load(self.seq+32) == mask,
                      "sequencer did not block")
            raise Blocked
        try:
            self.call(0xfe0fce89, (self.seq,), None, *steps, (RECV, (self.q, None, 0), empty))
        except Blocked:
            self.save_task()
            return
        raise AssertionError("missing task wait")

    def begin(self):
        if self.abort:
            self.call(0xfe0f2aa7, (0,), 1, INFO, *self.create(EXECUTE),
                      (0xfe52a4cc, (0x8c,), 0), *self.suspend(),
                      (0xfe46d90c, (400, 0xfe0f2a81, 0xfe0f2a81, 0), 0))
            self.media_done()
            self.pause([*self.stage(0), *self.producer()], 0x8000)
        else:
            self.call(0xfe0f2b4d, (0,), 1, BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0),
                      *self.create(REQUEST), *self.producer())
        v.require(self.load(GUI+12) == 1 and self.load(self.seq+32) == 0x8000 and
                  self.cpu.mem_read(self.event_ptr, 8) == words(3, self.param), "GUI request")
        # Publish the already constructed event only during the first display wait.
        self.producer_slot = self.load(GUI + 0x28)
        self.store(GUI + 0x28, self.slot)

    def sync_wait(self, *_):
        if self.observed == 5:
            raise SyncStalled

    def add_wait(self, steps, original):
        i = self.planned
        self.planned += 1

        def waiting(handle, mask, flags, dst, timeout):
            v.require(self.cpu.mem_read(timeout, 8) == words(0, 50000000) and
                      self.load(DISPLAY+0x24) == self.s["gui_wait"], "wrong wait")
            if not self.observed:
                self.store(GUI+12, 1)
                self.store(GUI+0x28, self.producer_slot)
                self.frozen = self.ring()
            v.require(self.ring() == self.frozen, "display was acknowledged")
            self.observed += 1
            if not self.at or self.observed >= 3:
                original(handle, mask, 50)
            return -2

        def poll(q, dst, flags, timeout):
            v.require(self.observed == self.at, "unexpected dequeue")
            self.store(dst, self.event_ptr)
            return 0

        for j in range(3 if not i and self.at else 1):
            steps.append((0x1ba8, (EVENT >> 1, 1, 0, None, None), waiting))
            if (i + 3 if i else j + 1) == self.at:
                steps += [(0x1b68, (QUEUE >> 1, None, 0, 0x8000cb1c), poll), *self.route]

    def stall(self, pixels, mode, fault=None):
        self.at = 4

        def take(handle, timeout):
            v.require(self.cpu.mem_read(timeout, 8) == words(0, 1000000), "mutex wait bound")
            return -2 if fault == "mutex" else 0

        self.route = [(0x1b48, (MUTEX >> 1, None), take), *self.notify(int(self.abort)),
                      (0x1b40, (MUTEX >> 1,), 0)]
        if fault:
            extra = []
            if fault == "mutex":
                extra = [self.route[0]]
            elif fault == "dialog":
                self.store(CTRL+8, CTRL+24)
                extra = [self.route[0], self.route[-1]]
            else:
                self.at = 1
                self.store(*fault)
            self.route = [*extra, *self.ctrl_service()]
        self.scenario = mode
        self.trace.clear()
        try:
            self.stock_refresh(pixels, drop=True)
            v.require(mode != "sync", "sync advanced")
        except SyncStalled:
            v.require(mode == "sync" and 0xfe268b14 not in self.trace, "XIMR after sync stall")
        self.scenario = False
        self.stop_at = None
        self.protect_ring(UC_PROT_READ)
        v.require(self.observed == 5 and self.load(DIRTY) and self.ring() == self.frozen and
                  self.load(ROOT+40) == WIN and not self.load(GUI+12) and
                  self.load(self.s["stop_pending"]) == 1 and bool(self.fifo) == (not fault),
                  "unexpected GUI progress")


    def stock_waits(self):
        # Independent control. Stop the real TurnOffDisplay helper and
        # GUILockTask on their distinct zero-timeout (infinite) takes.
        log = (LOG, (0xee, 3), 0)
        dev = (LOG, (0x51, 3), 0)
        take = 0xfe3f44e0
        device = CTRL + 0x100
        for address, value in [(0x4bfc, 0x160), (0x4c08, 0x162), (0x4c0c, 0x164),
                               (0x4be8, 1), (0x4bf8, 0), (0xa4b4, device), (device+4, 0x166),
                               (device+16, 0x168)]:
            self.store(address, value)
        self.code += [(0xfe462600, 0xfe46263c), (0xfe4619ca, 0xfe461a08),
                      (0xfe461a46, 0xfe461ad4), (0xfe461ebc, 0xfe461ef4),
                      (0xfe594cca, 0xfe594ce2), (0xfe52f7dc, 0xfe52f814),
                      (0xfe553830, 0xfe5538a0), (0xfe553944, 0xfe553960)]
        commands = []

        def post(q, value, timeout):
            commands.append(value)
            return 0

        def receive(q, dst, timeout):
            self.store(dst, commands.pop())
            return 0

        def length(q, dst):
            self.store(dst, len(commands))
            return 0

        def wait(*_):
            raise Blocked

        def check(entry, sem, *calls):
            try:
                self.call(entry, (), None, *calls, (take, (sem, 0), wait))
            except Blocked:
                v.require(not self.pending, "early wait")
                return
            raise AssertionError("stock wait missing")

        check(0xfe462601, 0x164, log, (0xfe3f42e8, (0x160, None), length),
              (take, (0x162, 0), 0), (0xfe3f4480, (0x162,), 0), (0xfe3f4390, (0x160, 3, 0), post))
        check(0xfe461a47, 0x168, (RECV, (0x160, None, 0), receive), log, (0xfe462cd6, (), 1),
              log, dev, dev, (STAGE, (0x166, device, 0, 0xfe52f761, 0), 0), dev)
        print("PASS: stock display-off waits for GUI lock and device completion")

    def ctrl_service(self):
        return [(LOG, (0x84, 1), 0), (0xfe513238, (0x1000014e, 0, 0x1c314, 3), 0)]

    def recover(self, pixels):
        self.at = self.param = 0
        self.scenario = "timeout"
        self.stock_refresh(pixels)
        self.scenario = False
        v.require(self.observed == 2 and self.load(GUI+12) == 1 and self.load(WIN) and
                  self.load(DISPLAY+0x24) == base.ORIGINAL and not self.fifo, "early completion")

        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        self.drive(None, RECV, self.allocator([(RECV, (QUEUE, None, 0), receive),
                                               (FREE, (WIN,), 0), *self.ctrl_service()]))
        v.require(not self.load(WIN) and not self.load(GUI+12), "lost event on recovery")
        print("PASS: real consumer advance during second wait preserved normal dispatch")

    def transport(self):
        # Mossy and display use different registers and completion objects.
        # Map these addresses only inside Unicorn. No hardware access.
        for addr in (0xd0034000, 0xd4010000):
            self.cpu.mem_map(addr, 4096, RW)
        self.code.extend((0x80000000+a, 0x80000000+b) for a, b in [
            (0x6360, 0x63ce), (0x66c8, 0x680a), (0x6252, 0x6310), (0x88ca, 0x8908),
            (0x864c, 0x8680), (0x68b0, 0x68f6)])
        self.store(0xb058, 0x100)
        self.store(0xb050, 0xd40100a8)
        self.store(0xd0034020, 16)
        self.store(0xaf48+4, 0x150)
        self.store(0xaf48+8, 0x152)
        self.store(0xaf48+0x18, self.load(0x800040e8))
        self.store(0xaf48+0x44, 0x100)
        self.store(0xaf48+0x30, 1)

    def resume_task(self, entry, steps):
        self.pending = deque(steps)
        self.cpu.context_restore(self.paused)
        self.cpu.mem_write(STACK-4096, self.paused_stack)
        self.cpu.emu_start(entry, STOP, count=1000)

    def transmit(self, steps, lost):
        def wait_tx(*_):
            v.require(self.load(0xd0034014) == 0x0100180f and self.load(0xd40100a8) == 0x100
                      and self.ring() == self.frozen, "missing shutdown command")
            self.handoffs.append(self.load(0xd0034014))
            raise Blocked

        try:
            self.resume_task(RECV, [*steps, (0x8000702c, (0x3e, 1, None, 0x180f), 0),
                              (0x80006fdc, (0x3e,), 0), (0x8000700c, (0x150, 30000), 0),
                              (0x8000702c, (0x3e, 1, None, 0x0100180f), 0),
                              (0x8000702c, (0x3e, 1, None, 0x0100180f), 0),
                              (0x8000700c, (0x152, 30000), wait_tx)])
        except Blocked:
            self.save_task()
        else:
            raise AssertionError("missing transport wait")
        if lost:
            # The local TX timeout reaches a stock assertion. Never turn
            # that into a success or synthesize a display completion.
            def fault(*_):
                raise Blocked
            try:
                self.resume_task(0x8000700c, [(0x8000700c, (0x152, 30000), 9),
                                             (0x8000702c, (0x3e, 6), 0),
                                             (0x80007024, (None, None, 0x24c), fault)])
            except Blocked:
                v.require(not self.pending and self.ring() == self.frozen, "wrong fault")
                return
            raise AssertionError("missing IPC fault")

        # Deliver just Canon's INT_LM_SM interrupt, never the display event.
        self.call(0x8000864d, (), None, (0x8000702c, (0x3f, 1), 0),
                  (0x8000702c, (0x3e, 1), 0), (0x80007004, (0x152,), 0))
        self.resume_task(0x8000700c, [(0x8000700c, (0x152, 30000), 0),
                                     (0x80007004, (0x150,), 0), (0x80006d06, (0x3e,), 0),
                                     *self.destroy()])

    def save_task(self):
        self.paused = self.cpu.context_save()
        self.paused_stack = bytes(self.cpu.mem_read(STACK-4096, 4104))


    def property_done(self):
        prop = ABORT if self.abort else SHUTDOWN
        return (STAGE, (PM_TASK, PM, 5, TOKEN, prop), 0)

    def property_steps(self):
        return [self.property_done()]

    def peripherals(self):
        steps = [INFO]
        for group in (0x5000000, 0x2000000, 0x10000000):
            steps.extend([(0xfe46c852, (group,), 0), (0xfe46c916, (group,), 0)])
        return [*steps, (0xfe120b32, (), 0)]

    def run_request_task(self, change):
        self.call(0xfe0fce89, (REQUEST,), None,
                  *self.stage(0), ADAPTER, *self.notify(1),
                  *self.stage(1), (LOG, (0x25, 5), 0), *self.notify(2),
                  *self.stage(2), *self.property_steps(), *change, *self.destroy())
        v.require(not self.handoffs and not self.fifo, "request triggered poweroff")

    def finish(self, lost=False, *, window_open=True):
        if not self.abort:
            # Separate the outgoing request from the external execute event.
            self.run_request_task([(0xfe465ce2, (SHUTDOWN, None, 4), 0)])
            self.call(0xfe0f2b4d, (3,), 1, BEGIN, INFO, *self.create(EXECUTE), *self.notify(0))
            self.pause([*self.stage(0), ADAPTER, *self.notify(1), *self.stage(1),
                        *self.suspend()], 0x80)
            self.media_done()

        self.finish_transfer(lost, window_open)

    def finish_transfer(self, lost, window_open):
        # Resume the suspended task at its kernel receive. Keep its actual
        # registers, stack and heap, including changes by the independent task.
        steps = [*self.stage(1 if self.abort else 2), (0xfe465ce2, (0x80020001, None, 4), 0)]
        self.transmit([*steps, *self.peripherals(), (0xfe465788, (), 0), INFO,
                       *self.property_steps(), (0x8000702c, (0x40, 1), 0),
                       (0x8000702c, (0x3f, 1), 0)], lost)
        if lost:
            print("LIMIT: loss of the independent TX interrupt reaches Canon IPCCom assertion")
            return
        v.require(self.cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending and not self.fifo
                  and self.handoffs == [0x0100180f] and self.ring() == self.frozen
                  and bool(self.load(WIN)) == window_open,
                  "unfinished termination or premature display teardown")


def snapshot(r, pixels, dest, name):
    frame = bytes(r.cpu.mem_read(PIXELS, 4*W*H))
    v.require(frame == pixels, "changed surface")
    if dest:
        dest.mkdir(parents=True, exist_ok=True)
        path = dest / ("v13-" + name + ".png")
        preview(path, frame)
        print(path.name, "surface", sha256(frame).hexdigest(), "PNG", sha256(path.read_bytes()).hexdigest())


def main(out, rom_path, dest=None):
    if dest:
        import test_static
        import test_v10
        import test_v11
        bg = bytes.fromhex("121212ff") * (W*H)
        test_static.BACKGROUND = test_v10.BACKGROUND = test_v11.BACKGROUND = bg
        base.Passive.background = bg
    else:
        base.main(out, rom_path, profile)
    rom, core, s, _, _ = base.bundle(out, rom_path, profile)
    pixels = expected_pixels(core, s)
    packets = stock(rom)

    def new(abort=False, zero=False):
        r = Power(rom, core, s, packets)
        r.start(pixels)
        r.prepare(rom, abort)
        if zero:
            r.store(0x4920, 0)
        r.begin()
        return r

    for abort in (False, True):
        for mode in ("timeout", "sync"):
            r = new(abort, mode == "sync")
            r.stall(pixels, mode)
            snapshot(r, pixels, dest if not abort and mode == "timeout" else None, "shoot")
            r.finish()
            snapshot(r, pixels, dest if abort and mode == "sync" else None, "abort")
            print("PASS", "abort" if abort else "shutdown", "sync" if mode == "sync" else "XIMR",
                  "silent, media gated, 0100180f sent, independent TX done, stock task exited")
    if not dest:
        r = new()
        r.stock_waits()
        r.recover(pixels)
        for fault in [(0x7008, 1), (0xd2b4, 12), (REQUEST+16, 0), (REQUEST+32, 0x4000),
                      (0x4920, 0), "mutex", "dialog"]:
            r = new()
            r.stall(pixels, "timeout", fault)
            v.require(not r.handoffs and not r.fifo, "unsafe GUI completion")
        print("PASS: recording, timer, cancel, stage, flag, lock and dialog go to CtrlSrv")
        r = new()
        r.stall(pixels, "timeout")
        r.finish(lost=True)
    print("OFFLINE: synthetic kernel, property changes, media, transfer hardware and IRQ. No power rails.")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
