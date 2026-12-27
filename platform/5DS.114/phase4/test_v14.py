"""EOS 5DS 1.1.4 V14. Shutdown interleavings on the packaged GUI task."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import sys

from unicorn import UC_PROT_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP,
                               UC_ARM_REG_R0)
import test_v12 as base
import verify_v14 as profile
from test_display import preview
from test_gui_start import QUEUE, PIXELS
from test_lcd import EVENT
from test_static import DIRTY, W, H
from test_v10 import DISPLAY, GUI, LOG, WIN, ROOT, RW, expected_pixels, stock, words, v
from test_v13 import Power, LOCK, BEGIN, INFO, MUTEX, CTRL, REQUEST, EXECUTE, RECV, Blocked

READY, TX, SIGNAL = 0xd0034020, 0xd0034014, 0xd40100a8
CLOCK, TIMERS, NODE = 0x5c98, 0x5ccc, CTRL+0x500
RETURN = 0xfe0f2c70
OWNER_SEM = CTRL + 0x5000
DONE_SEM = OWNER_SEM + 24


class Guard(Power):
    poll_expected = True
    use_timer = False
    race = None
    nested = None
    protected = False

    def transport(self):
        super().transport()
        # Install each role's real line, handler and argument via 80008694.
        self.cpu.mem_map(0x1a000, 4096, RW)
        self.cpu.mem_map(0xd4013000, 4096, RW)
        self.cpu.mem_map(OWNER_SEM, 4096, RW)
        self.code.append((0x80004da4, 0x80004dd6))
        self.store(0x46b4, 0xa9)
        self.store(0x5d38, OWNER_SEM - 24*(0xa8-1))
        self.store(OWNER_SEM+8, 1)
        self.store(0xb058, 1)
        self.code += [(0x80008694, 0x800086da), (0x800086e2, 0x800086e6),
                      (0x80006ffc, 0x80007000), (0x1774, 0x17a2), (0x1d2c, 0x1d30),
                      (0xfe2fbe18, 0xfe2fbe3a), (0xfe27d9f0, 0xfe27da06)]
        self.role = int(self.abort)
        irq = 0xca if self.role else 0x8a
        if self.role:
            if not any(lo <= 0xd20b0820 <= hi for lo, hi, _ in self.cpu.mem_regions()):
                self.cpu.mem_map(0xd20b0000, 4096, RW)
            self.code.append((0x800086da, 0x800086e2))
            self.store(0xaf48+0x44, 0x1000)
            self.store(0xaf48+0x30, 0)
        self.call(0x80008695, (self.role,), 0, (0x8000702c, (0x3f, 1), 0),
                  (0x1d24, (irq,), 0))
        self.irq_entry = 0x1a770 + 8*irq
        v.require(self.load(self.irq_entry) == 0x8000864d and
                  self.load(0xb050) == 0xd4013020 + 16*self.role, "wrong transfer IRQ")
        self.writes = []
        for addr in (TX, SIGNAL):
            self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.output, begin=addr, end=addr+3)

    def output(self, cpu, access, addr, size, value, data):
        self.writes.append((addr, value))

    def prepare(self, rom, abort=False):
        self.abort = abort
        super().prepare(rom, abort)
        self.code += [(0xfe0f2c36, 0xfe0f2c70), (0xfe0fcfbe, 0xfe0fcff6),
                      (0xfe0f2a80, 0xfe0f2a9c)]
        self.store(CLOCK, 1000)

    def arm_timer(self):
        # Single-element Canon timer pool and empty expiry list. Run the
        # stock insertion, hash and expiry code. No host timer callback.
        self.code += [(0xfe46d806, 0xfe46d946), (0xfe46d9ca, 0xfe46da3e),
                      (0xfe324faa, 0xfe324ff8)]
        free = 0x5cbc
        self.cpu.mem_write(free, words(NODE, NODE))
        self.cpu.mem_write(NODE, words(free, free))
        self.cpu.mem_write(TIMERS, words(TIMERS, TIMERS))
        self.store(0x5c94, 3)

    def call(self, name, args, expected, *calls, **kwargs):
        if name == 0xfe0f2aa7 and self.use_timer:
            self.arm_timer()
            v.require(calls[-1][0] == 0xfe46d90c, "missing abort timer")
            super().call(name, args, expected, *calls[:-1], *LOCK, *LOCK, **kwargs)
            v.require(self.load(NODE+20) == (self.load(CLOCK)+410) & 0xffffffff and
                      self.load(NODE+24) == 0xfe0f2a81 and self.load(TIMERS) == NODE,
                      "timer deadline or function")
            return
        return super().call(name, args, expected, *calls, **kwargs)

    def tick(self):
        # Each of the first eight sleeps spans five ticks. Advance the
        # last 10 ms through FE46D9CA inside the ninth kernel wait.
        self.race = (0x1ba8, 8, 0xfe46d9cb, 10000000,
                     [*LOCK, *self.notify(1), (0xfe3f3e0c, (0x8c, 22), 0),
                      LOCK[0], (0xfe3f3daa, (0x99,), 0)])

    def step(self, cpu, pc, size, data):
        if self.protected:
            if pc == 0x1b40:
                v.require(not cpu.reg_read(UC_ARM_REG_CPSR) & 128, "leaked IRQ mask")
                self.protected = False
            elif pc in (0xfe3f4440, 0xfe3f4448, 0x186e, 0x1872) or (
                    0x1ada <= pc < 0x1aee or 0xfe333994 <= pc < 0xfe3339b8):
                return
            elif pc in (0xfe0f2b42, 0xfe0f2a9c, 0xfe0fd044, 0xfe0fd062):
                v.require(cpu.reg_read(UC_ARM_REG_CPSR) & 128, "unprotected claim")
        # This address also runs as ordinary code on a state 2 owner update.
        if pc == RETURN and self.nested is not None:
            v.require(not self.pending, "unfinished interrupt")
            context, self.pending = self.nested
            self.nested = None
            cpu.context_restore(context)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_PC) |
                          ((cpu.reg_read(UC_ARM_REG_CPSR) >> 5) & 1))
            return
        if self.race and pc == self.race[0] and self.observed == self.race[1]:
            _, _, entry, arg, calls = self.race
            self.race = None
            self.nested = cpu.context_save(), self.pending
            self.pending = deque(calls)
            cpu.reg_write(UC_ARM_REG_SP, 0x11a000)
            cpu.reg_write(UC_ARM_REG_LR, RETURN | 1)
            cpu.reg_write(UC_ARM_REG_R0, arg)
            cpu.reg_write(UC_ARM_REG_PC, entry)
            return
        super().step(cpu, pc, size, data)

    def sync_wait(self, *_):
        if self.observed == self.at+1:
            raise base.SyncStalled

    def add_wait(self, steps, original):
        if not self.at:
            return super().add_wait(steps, original)
        i = self.planned
        self.planned += 1

        def waiting(handle, mask, flags, dst, timeout):
            v.require(self.cpu.mem_read(timeout, 8) == words(0, 50000000) and
                      self.load(DISPLAY+0x24) == self.s["gui_wait"], "wrong timeout")
            if not self.observed:
                self.store(GUI+12, 1)
                self.store(GUI+0x28, self.producer_slot)
                self.frozen = self.ring()
            self.observed += 1
            v.require(self.ring() == self.frozen and not self.writes, "unexpected completion")
            self.store(CLOCK, (self.load(CLOCK)+50) & 0xffffffff)
            self.change()
            if self.observed >= self.at-1:
                original(handle, mask, 50)
            return -2

        def poll(q, dst, flags, timeout):
            v.require(self.observed == self.at, "unexpected dequeue")
            self.store(dst, self.event_ptr)
            return 0

        for _ in range(self.at-1 if not i else 1):
            steps.append((0x1ba8, (EVENT >> 1, 1, 0, None, None), waiting))
        if i == 1 and self.poll_expected:
            steps += [(0x1b68, (QUEUE >> 1, None, 0, 0x8000cb1c), poll), *self.route]

    def change(self):
        if self.case == "busy" and self.observed == 6:
            self.store(READY, 16)
        if self.case == "owned" and self.observed == 7:
            self.store(OWNER_SEM+8, 1)
        if self.case == "replacement" and self.observed == 3:
            self.store(REQUEST+8, 0x200)

    def cancel(self, at, count):
        self.race = (at, count, 0xfe0f2b4d, 4,
                     [BEGIN, INFO, (0xfe52a552, (0x8c,), 0), (LOG, (0, 5), 0),
                      (0xfe3f3f5a, (self.q, 0), 0), (0xfe5eccce, (), 0),
                      (0xfe5dfbc0, (0, 0), 0), INFO])

    def late_cancel(self, pixels):
        # Cancel in the second wait, then let the real display sender
        # observe progress. Normal dispatch receives the retired record.
        self.at = self.param = 0
        self.cancel(0x1ba8, 1)
        self.scenario = "timeout"
        self.stock_refresh(pixels)
        self.scenario = False
        v.require(not self.race and not self.load(0x4908) and self.load(GUI+12) == 1 and
                  self.load(DISPLAY+0x24) == base.ORIGINAL, "missing cancel or recovery")

        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        self.drive(None, RECV, [(RECV, (QUEUE, None, 0), receive)])
        v.require(not self.load(GUI+12) and self.load(WIN) and not self.fifo and
                  not self.load(self.s["watch"]), "stale event or lost window")
        print("PASS: cancelled during a late display reply, no stale CtrlSrv call")

    def direct_route(self, unlock):
        notify = self.notify(int(self.abort))
        return [*notify[:2], notify[-1], unlock]

    def stall(self, pixels, mode, case="normal", *, reject=False, remaining=0):
        self.case = case
        self.at = 10 if self.abort else 4

        def take(handle, timeout):
            v.require(self.cpu.mem_read(timeout, 8) == words(0, 1000000), "mutex timeout")
            if case == "late-busy":
                self.store(READY, 0)
            self.protected = case != "mutex"
            self.cpu.reg_write(UC_ARM_REG_CPSR, self.cpu.reg_read(UC_ARM_REG_CPSR) & ~128)
            return -2 if case == "mutex" else 0

        lock = (0x1b48, (MUTEX >> 1, None), take)
        unlock = (0x1b40, (MUTEX >> 1,), 0)
        self.route = [lock, *self.direct_route(unlock)]
        expected = True
        if case == "timer":
            self.at = 9
            self.route = []
            self.tick()
        if case == "busy":
            self.store(READY, 0)
            self.at = 6
        if case == "owned":
            self.store(OWNER_SEM+8, 0)
            self.at = 7
        faults = {"lost-ready": (READY, 0), "foreign-irq": (self.irq_entry, 0),
                  "stale": (DONE_SEM+8, 1), "waiter": (DONE_SEM+8, 0xffffffff),
                  "invalid": (OWNER_SEM+20, 1)}
        if case in faults:
            self.store(*faults[case])
            self.at = 16
            self.route = self.ctrl_service()
            expected = False
        if case in ("dialog", "logging"):
            if case == "dialog":
                self.store(CTRL+8, CTRL+24)
            else:
                self.store(0x549c, CTRL+0x100)
                self.store(CTRL+0x10c, 1)
            self.route = [lock, unlock, *self.ctrl_service()]
            expected = False
        if case == "late-busy" or reject:
            self.route = self.ctrl_service() if reject and self.abort else [lock, unlock, *self.ctrl_service()]
            expected = False
        if case == "mutex":
            self.route = [lock, *self.ctrl_service()]
            expected = False
        if case == "replacement":
            self.at = 3
            self.route = []
            expected = False
        if case == "cancel":
            self.cancel(0x1b48, self.at)
            self.route = [lock, unlock]
            expected = False
        self.scenario = mode
        self.trace.clear()
        try:
            self.stock_refresh(pixels, drop=True)
            v.require(mode != "sync", "advanced sync")
        except base.SyncStalled:
            v.require(mode == "sync" and 0xfe268b14 not in self.trace, "XIMR after sync")
        self.stop_at = None
        self.scenario = False
        self.protect_ring(UC_PROT_READ)
        v.require(self.observed == self.at+1 and not self.protected and not self.race and self.nested is None and
                  self.load(DIRTY) and self.ring() == self.frozen and self.load(ROOT+40) == WIN and
                  self.load(self.s["stop_pending"]) and self.load(GUI+12) == remaining and
                  bool(self.fifo) == expected and not self.writes, "wrong termination state")
        if case == "cancel":
            v.require(not self.load(0x4908) and not self.load(0x4918), "cancel did not finish")
        print("PASS", case, "abort" if self.abort else "shutdown", mode, "poll", self.at)

    def transmit(self, steps, lost):
        # Continue through the real semaphore wrappers and their timeout
        # conversions. Model the kernel below 1CE0 and 1CD8.
        self.code += [(0x80007004, 0x80007008), (0x8000700c, 0x80007010),
                      (0x19b6, 0x1a60)]
        self.credit = 0

        def take(sem, timeout):
            v.require(self.cpu.mem_read(timeout, 8) == words(30, 0), "wrong transfer timeout")
            if sem == 0xa8:
                return 0
            v.require(sem == 0xa9 and self.writes == [(TX, 0x0100180f),
                      (SIGNAL, 0x1000 if self.role else 0x100)], "duplicate or missing TX")
            if not self.handoffs:
                self.handoffs.append(self.load(TX))
            if self.credit:
                self.credit -= 1
                return 0
            raise Blocked

        def give(sem):
            v.require(sem == 0xa9 and not self.credit, "wrong or duplicate TX interrupt")
            self.credit += 1
            return 0

        irq = self.load(self.irq_entry)
        wake = [(0x8000702c, (0x3f, 1), 0), (0x8000702c, (0x3e, 1), 0),
                (0x1cd8, (0xa9,), give)]
        wait = (0x1ce0, (0xa9, None), take)
        tail = [(0x1cd8, (0xa8,), 0), (0x80006d06, (0x3e,), 0), *self.destroy()]
        early = self.case == "early"
        if early:
            self.race = (0x800062e6, self.observed, irq, 0, wake)
        try:
            self.resume_task(RECV, [*steps, (0x8000702c, (0x3e, 1, None, 0x180f), 0),
                                   (0x80006fdc, (0x3e,), 0), (0x1ce0, (0xa8, None), take),
                                   (0x8000702c, (0x3e, 1, None, 0x0100180f), 0),
                                   (0x8000702c, (0x3e, 1, None, 0x0100180f), 0),
                                   wait, *(tail if early else [])])
        except Blocked:
            v.require(not early and not self.pending, "lost early TX wake")
            self.save_task()
        else:
            v.require(early and not self.credit and not self.race, "missing transfer wait")
            return
        if lost:
            self.timeout()
            return
        self.call(irq, (), None, *wake)
        self.resume_task(0x1ce0, [wait, *tail])
        v.require(not self.credit and len(self.writes) == 2, "transfer ownership")

    def timeout(self):
        # Follow Canon's installed assertion handler in task context. All
        # logging, persistence and task termination services are simulated.
        self.store(0x5c78, 0xfe0eef6b)
        self.store(0x4548, 0)
        self.code += [(0x80007024, 0x80007028), (0xfe54d084, 0xfe54d09a),
                      (0xfe0eef6a, 0xfe0ef03a), (0xfe3f4164, 0xfe3f4168),
                      (0x1876, 0x1886), (0xfe3f4430, 0xfe3f4434),
                      (0x2164, 0x2180), (0xfe3f4200, 0xfe3f4204), (0x20ec, 0x2138)]
        task = (0x1c80, (), 0x98)
        log = (LOG, (0x8b, 6), 0)

        def stop(*_):
            raise Blocked
        try:
            self.resume_task(0x1ce0, [(0x1ce0, (0xa9, None), -2),
                            (0x8000702c, (0x3e, 6), 0), task, (0xfe3f4438, (0x130, None), 0),
                            (0xfe465788, (None, None, None, 0x24c), 0), log, log, log,
                            (0xfe465ce2, (0x80030002, None, 4), 0),
                            (0xfe52ba7a, (None,), 0), (0xfe595676, (None, None), 0), log,
                            (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0), task, task,
                            (0x1c78, (0x98,), stop)])
        except Blocked:
            v.require(not self.pending and self.ring() == self.frozen and self.load(0x4548) == 1
                      and len(self.writes) == 2 and not self.credit, "unexpected error handling")
            return
        raise AssertionError("missing assertion task exit")


def snapshot(r, pixels, dest, name, tag="v14"):
    frame = bytes(r.cpu.mem_read(PIXELS, 4*W*H))
    v.require(frame == pixels, "changed CPU surface")
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / (tag + "-" + name + ".png")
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
    packets = stock(rom)
    pixels = expected_pixels(core, s)

    def new(abort=False, timer=False, zero=False):
        r = Guard(rom, core, s, packets)
        r.start(pixels)
        r.prepare(rom, abort)
        r.use_timer = timer
        if zero:
            r.store(0x4920, 0)
        r.begin()
        return r

    for case, mode in [("busy", "timeout"), ("timer", "sync")]:
        r = new(case == "timer", case == "timer", mode == "sync")
        r.stall(pixels, mode, case)
        if dest and case == "busy":
            snapshot(r, pixels, dest, "shoot")
        r.finish()
        if dest and case == "timer":
            snapshot(r, pixels, dest, "abort")
        print("PASS: one transfer and sequencer exit", case)
    if not dest:
        for case in ("normal", "early", "owned", "wrap", "timer", "lost"):
            r = new(case in ("wrap", "timer"), case == "timer")
            if case == "wrap":
                # Suppress timer delivery and force a clock wrap.
                r.store(CLOCK, 0xffffff00)
            r.stall(pixels, "sync" if case in ("normal", "wrap") else "timeout", case)
            r.finish(lost=case == "lost")
            if case == "lost":
                print("LIMIT: the installed assertion handler requests sender task termination")
            else:
                print("PASS: one transfer and sequencer exit", case)
        for case in ("cancel", "replacement", "mutex", "dialog", "logging", "late-busy",
                     "lost-ready", "foreign-irq", "invalid", "waiter", "stale"):
            r = new()
            r.stall(pixels, "timeout", case)
            v.require(not r.handoffs and not r.fifo, "unexpected shortcut")
        new().late_cancel(pixels)
        r = new()
        r.stock_waits()
        r.recover(pixels)
    print("OFFLINE: modeled scheduling, kernel, media, persistence, registers and IRQ delivery.")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
