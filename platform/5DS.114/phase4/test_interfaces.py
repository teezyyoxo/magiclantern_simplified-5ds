"""Exercise queue-driven menu entry and return without a camera."""
import struct
from unicorn.arm_const import UC_ARM_REG_SP
from test_menu import Menu, UI
from test_services import BUF, FAIL, OUT, PATH, Replay, STACK, STOP
from test_tasks import RX
from test_worker import SYMBOLS, context, inputs, v


class Queued(Menu):
    event = 0x10b000
    gui = SYMBOLS["gui_main_struct"]

    resume = None

    def step(self, cpu, pc, size, unused):
        if pc == RX and not self.active and not self.waiting:
            self.resume = cpu.context_save()
            cpu.emu_stop()
            return
        super().step(cpu, pc, size, unused)

    def respond(self, pc, a, b, c, d):
        if pc == SYMBOLS["gui_init_end"] & ~1:
            return 0
        if pc == RX and not self.active:
            v.require(a == 0x102 and not c, "GUI receive")
            self.store(b, self.event)
            self.waiting = False
            return 0
        if pc == self.load(0xfe743808) & ~1:
            v.require(a == self.event, "Canon event pointer")
            self.forwarded.append(self.load(a + 4))
            return 0
        return super().respond(pc, a, b, c, d)

    def deliver(self, kind, key):
        self.cpu.mem_write(self.event, struct.pack("<4I", kind, key, 0, 0))
        self.store(self.gui + 0x30, 0x102)
        self.store(self.gui + 0x0c, 1)
        self.waiting = True
        if self.resume:
            self.cpu.context_restore(self.resume)
            self.resume = None
            start = RX
        else:
            # Keep GUI locals separate from the worker and test calls.
            self.cpu.reg_write(UC_ARM_REG_SP, STACK - 0x3000)
            start = self.s["ml_gui_main_task"]
        self.cpu.emu_start(start, STOP, count=50000)
        v.require(self.resume and not self.waiting and not self.load(self.gui + 0x0c),
                  "single GUI event")


def run(data):
    r = context(*data, replay_type=Queued)
    r.forwarded = []
    r.start(data)
    r.deliver(0, 0x0d)
    r.advance(UI)
    r.paint()
    r.tick()
    v.require(r.shown() and any(r.pixels()) and not r.forwarded, "queue open")
    r.deliver(0, 0x0d)
    r.advance(UI)
    r.paint()
    r.tick()
    v.require(not r.shown() and not any(r.pixels()) and not r.forwarded, "queue close")
    r.deliver(0xffffffff, 1)
    r.deliver(0, 0xffffffff)
    r.deliver(0, 0x0b)
    v.require(r.forwarded == [0x0b], "only playback reached Canon")
    print("PASS: GUI queue open, private frame, close, invalid event filtering and playback")


def scratch(rom):
    # Bytes can reach OUT only via the two emulated I/O wrapper calls.
    # The scratch object is Python memory only, with no filesystem backend.
    r = Replay(rom)
    payload = bytes(range(256)) * 3 + b"\xff"
    fd, size = 7, len(payload)
    for drive in (b"A", b"B"):
        for fault in ("none", "short write", "write", "close", "short read", "read", "corrupt"):
            pending = bytearray()
            r.cpu.mem_write(PATH, drive + b":/TEST.DAT\0")
            r.cpu.mem_write(BUF, payload)
            r.cpu.mem_write(OUT, b"\xcc" * size)

            def write(handle, src, count):
                if fault == "write":
                    return FAIL
                pending.extend(r.cpu.mem_read(src, count - (fault == "short write")))
                return len(pending)

            def read(handle, dest, count):
                if fault == "read":
                    return FAIL
                out = bytearray(saved[:count - (fault == "short read")])
                if fault == "corrupt":
                    out[-1] ^= 1
                r.cpu.mem_write(dest, bytes(out))
                return len(out)

            r.call("_FIO_CreateFile", (PATH,), fd, (0xfe1e235a, (PATH,), fd))
            args = (fd, BUF, size)
            length = FAIL if fault == "write" else size - (fault == "short write")
            r.call("_FIO_WriteFile", args, length, (0xfe1e24f4, args, write))
            close = FAIL if fault == "close" else 0
            r.call("FIO_CloseFile", (fd,), close, (0xfe1e2454, (fd,), close))
            if close or length != size:
                v.require(len(pending) == (0 if length == FAIL else length), "partial write")
                continue
            saved = bytes(pending)
            r.cpu.mem_write(BUF, bytes(size))
            r.call("_FIO_OpenFile", (PATH, 0), fd, (0xfe1e2216, (PATH, 0, 0x180), fd))
            args = (fd, OUT, size)
            length = FAIL if fault == "read" else size - (fault == "short read")
            r.call("_FIO_ReadFile", args, length, (0xfe1e24ba, args, read))
            r.call("FIO_CloseFile", (fd,), 0, (0xfe1e2454, (fd,), 0))
            valid = length == size and r.cpu.mem_read(OUT, size) == payload
            v.require(valid == (fault == "none"), "scratch contents")
    print("PASS: two RAM-only close/reopen round trips and twelve fault cases")


if __name__ == "__main__":
    data = inputs()
    run(data)
    scratch(data[0])
