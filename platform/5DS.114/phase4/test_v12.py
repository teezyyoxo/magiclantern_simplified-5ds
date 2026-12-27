"""5DS.114 V12 packaged GUI replay with an interrupted Canon refresh."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

from unicorn import UC_PROT_NONE, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP
import test_dual
import test_identity
import verify_v10 as shared
import verify_v12 as profile
from test_gui_start import QUEUE
from test_lcd import EVENT, MSG, SLOTS
from test_v10 import (DISPLAY, FREE, STOP_EVENT, GUI, WIN, ROOT, READY,
                      LOG, expected_pixels, stock, words, RW, v)
from test_static import W, H, FINISHED, DIRTY, REDRAW
from test_v11 import Passive

ORIGINAL = 0xfe1e3125
LOCK = [(0xfe3f4440, (), 0x99), (0xfe3f4448, (0x99,), 0)]


def bundle(out, rom_path, profile=profile):
    rom, core, image = shared.inputs(out, rom_path, profile)
    raw = (out / shared.RECORD).read_bytes()
    record = json.loads(raw)
    v.require(sha256(raw).hexdigest() == profile.RECORD_HASH and
              (out / "SHA256SUMS").read_bytes() == shared.manifest(out, profile).encode(),
              "V12 manifest")
    return rom, core, record["symbols"], record["loader"], image


class SyncStalled(Exception):
    """Stop the harness, leaving the peer-owned command outstanding."""


class Cooperative(Passive):
    scenario = False
    redraw = False

    def __init__(self, *args):
        super().__init__(*args)
        self.cpu.mem_map(0xb000, 4096, RW)

    def synchronize(self, channel):
        if self.scenario != "sync":
            return super().synchronize(channel)
        n = self.sync_index
        v.require(self.load(DISPLAY + 0x10) == n and self.load(DISPLAY + 0x28) == (n-1) % 32
                  and self.load(SLOTS + n * 4) == MSG + 0x400 and
                  self.cpu.mem_read(MSG + 0x400, 12) == words(3, 1, 0), "missing sync")
        return 0

    def sync_wait(self, *_):
        if self.observed == 3:
            raise SyncStalled

    def native(self):
        # Run the real DryOS veneers and conversion into seconds/nanoseconds.
        # Mock only the inner kernel calls. The notification pool shares a
        # poll veneer with the GUI queue and has a separate fixture.
        self.code.extend([(0x2da4, 0x2e26), (0x2f64, 0x2f80), (0x30d8, 0x3120),
                          (0x2ed4, 0x2f04), (0xfe3f43c8, 0xfe3f43cc),
                          (0xfe3f43d0, 0xfe3f43d4)])

    def step(self, cpu, pc, size, data):
        if self.scenario == "foreign" and pc == 0xfe3f482e:
            self.saved_task = self.load(0x44f4)
            self.store(0x44f4, 0x2e1000)
        if self.scenario == "foreign" and pc == 0xfe3f4830:
            self.store(0x44f4, self.saved_task)
        if self.scenario and pc == 0xfe3f42e0 and cpu.reg_read(UC_ARM_REG_R0) == QUEUE:
            return
        if self.redraw and pc == 0xfe2fc618:
            # Model one ordinary key handler requesting a root redraw.
            # Everything from FE48904C through the pending wait is native.
            v.require(cpu.reg_read(UC_ARM_REG_R0) == 8 and
                      self.load(DISPLAY + 0x24) == self.s["gui_wait"], "dispatch scope")
            self.redraw = False
            for reg, val in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                 UC_ARM_REG_R3), (ROOT, 0, 0, W)):
                cpu.reg_write(reg, val)
            self.store(cpu.reg_read(UC_ARM_REG_SP), H)
            cpu.reg_write(UC_ARM_REG_PC, REDRAW)
            return
        super().step(cpu, pc, size, data)

    def call(self, name, args, expected, *calls, **kwargs):
        if name != REDRAW or not self.scenario:
            return super().call(name, args, expected, *calls, **kwargs)
        self.redraw = True
        receive, log = self.trigger
        steps = [receive, *LOCK, log]
        for addr, params, result in calls:
            if self.scenario == "sync" and result == self.synchronize:
                steps.append((addr, params, result))
                for _ in range(3):
                    self.add_wait(steps, self.sync_wait)
            elif self.scenario == "foreign":
                steps.append((addr, params, result))
            elif addr == 0xfe3f43d0:
                self.add_wait(steps, result)
            elif addr != 0xfe3f43c8:
                steps.append((addr, params, result))
        steps.extend(LOCK)
        if self.param:
            steps += self.allocator([(FREE, (WIN,), 0)])
        for key in self.keys:
            steps.extend([*LOCK, (LOG, (0x84, 1), 0), (0xfe2fc618, (key, 0, 0), 0), *LOCK])
        self.drive(None, STOP_EVENT, steps)

    def add_wait(self, steps, original):
        i = self.planned
        self.planned += 1

        def waiting(handle, mask, flags, dst, timeout):
            v.require(self.cpu.mem_read(timeout, 8) == words(0, 50000000),
                      "wrong event wait timeout")
            v.require(self.load(DISPLAY + 0x24) == self.s["gui_wait"] and
                      self.load(DISPLAY + 0x10) != self.load(DISPLAY + 0x28),
                      "expected outstanding GUI request")
            if not i:
                self.store(GUI + 12, len(self.posted))
                self.store(GUI + 0x28, self.producer)
                self.frozen = self.ring()
            else:
                v.require(self.ring() == self.frozen and self.load(WIN) and
                          self.load(self.s["used"]) == (len(self.keys) if self.param else 0) and
                          self.load(self.s["stop_pending"]) == bool(self.param),
                          "changed packet, callback, window or deferred input")
            if 0 < i <= len(self.lifecycle):
                # Model a consumer copying the completed queue item.
                self.notifications.append(bytes(self.cpu.mem_read(0x10d400, 12)))
            self.observed += 1
            original(handle, mask, 50)
            if i == 1 and self.scenario == "signal":
                self.store(dst, 1)
                return 0
            return -2

        steps.append((0x1ba8, (EVENT >> 1, 1, 0, None, None), waiting))
        if i == 1 and self.scenario == "signal":
            steps.append((0x1ba0, (EVENT >> 1, 0xfffffffe, 4), 0))
        if i < len(self.lifecycle):
            begin = 0 if not i else len(self.keys) + i
            end = len(self.keys) + i + 1
            for poll, _ in self.posted[begin:end]:
                steps.append((0x1b68, (QUEUE >> 1, None, 0, 0x8000cb1c), poll))
            steps.extend(self.posted[end-1][1])

    def exercise(self, pixels, param=0x15, keys=(), drop=False, mode="timeout", both=False):
        self.protect_ring(RW)
        self.keys = keys
        self.param = param
        self.lifecycle = ([param] if param else []) + ([0x20] if both else [])
        self.notifications = []
        receive, canon = self.event(0, 8)
        self.trigger = receive, canon[0]
        self.posted = []
        slot = self.load(GUI + 0x28)
        # Stock producers prepare the records. The harness publishes them
        # to the synthetic DryOS queue during the first timed wait.
        inputs = [(0, k) for k in keys] + [(3, p) for p in self.lifecycle]
        for kind, value in inputs:
            self.store(GUI + 12, 0)
            receipt, handler = self.event(kind, value)

            def poll(queue, dst, flags, timeout, receive=receipt[2]):
                return receive(queue, dst, 0)
            self.posted.append((poll, handler))
        self.producer = self.load(GUI + 0x28)
        self.store(GUI + 0x28, slot)
        self.store(GUI + 12, 1)
        self.observed = self.planned = 0
        if mode != "foreign":
            self.native()
        self.scenario = mode
        try:
            self.stock_refresh(pixels, drop=drop)
            v.require(mode != "sync", "synchronization advanced without acknowledgement")
        except SyncStalled:
            v.require(mode == "sync" and drop and 0xfe268b14 not in self.trace,
                      "sync advanced to XIMR")
        self.scenario = False
        if drop:
            v.require(self.observed == 3 and self.load(DIRTY) and self.ring() == self.frozen
                      and self.load(ROOT + 40) == WIN, "false completion or teardown")
        else:
            v.require(self.observed == (0 if mode == "foreign" else 2) and not self.load(DIRTY)
                      and self.load(DISPLAY + 0x24) == ORIGINAL and not self.load(self.s["owner"])
                      and not self.load(self.s["used"]) and not self.load(GUI + 12),
                      "missed restoration, input or completion")
            if param:
                v.require(not self.load(WIN) and self.load(self.panel) == FINISHED,
                          "deferred removal")
        finished = self.ring()
        v.require(len(self.notifications) == len(self.lifecycle), "missing notification")
        for record, kind in zip(self.notifications, self.lifecycle):
            self.cpu.mem_write(0x10d400, record)
            self.completion(kind, 0)
            v.require(self.ring() == (self.frozen if drop else finished),
                      "callback touched display state")


def before_ready(r, *, queued=1):
    # Both original producers use their direct callback path if GUI
    # initialization has not set the ready bit yet.
    v.require(not r.load(READY), "expected pre-init state")
    r.protect_ring(UC_PROT_NONE)
    r.protect_pixels(UC_PROT_NONE)
    state, queue = 0x10d600, 0x10d700
    r.code.append((0xfe0fcff6, 0xfe0fd098))
    for entry, callback, slot in [(0xfe12b351, 0xfe0f2b43, 0x4908),
                                  (0xfe12b30d, 0xfe0f2a9d, 0x4910)]:
        r.code.append((callback & ~1, (callback & ~1) + 10))
        r.store(slot, state)
        r.cpu.mem_write(state, words(r.load(0xfe744388), 1, 0, queue, 0, 0, 3, 1, 0x8000))
        r.call(entry, (callback, 0x8000, 0), 0, (LOG, (0x85, 3), 0),
               (LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK, (0xfe3f4490, (queue, 1), 0))
        v.require(not r.load(state + 32) and r.load(GUI + 12) == queued, "early completion")
    print("PASS: stock direct suspend and abort callbacks before GUI readiness")


def ordinary(r, param, armed):
    # With unknown state the slot must stay read-only. When eligible,
    # the two critical sections bracket the one original key handler.
    r.protect_ring(RW if armed else UC_PROT_READ)
    prior = r.ring()
    receive, canon = r.event(0, param)
    seq = [receive]
    if param in (6, 11, 0x50) or not r.load(READY):
        seq.append((FREE, (WIN,), 0))
    locks = LOCK if armed else []
    r.drive(None, STOP_EVENT, r.allocator([*seq, *locks, *canon, *locks]))
    v.require(not r.load(GUI + 12) and not r.load(r.s["owner"]) and prior == r.ring(),
              "changed ring or lost ordinary event")


def main(out, rom_path, profile=profile):
    rom, core, s, loader, image = bundle(out, rom_path, profile)
    data = rom, core, s
    pixels = expected_pixels(core, s)
    packets = stock(rom)

    def new():
        r = Cooperative(*data, packets)
        r.start(pixels)
        return r

    for ready in (1, 64, None):
        test_dual.run(data, loader, image, False, ready)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp / "autoexec.bin").write_bytes(image)
        (tmp / "application.json").write_bytes((out / shared.RECORD).read_bytes())
        test_identity.run(tmp, rom)
    v.require(s["_bss_start"] <= s["backlog"] <= s["_bss_end"] - 64 * 16 and
              s["_bss_start"] <= s["owner"] <= s["_bss_end"] - 4 and
              s["gui_wait"] < s["_text_end"], "V12 callback or data bounds")
    before_ready(Cooperative(*data, packets))
    r = new()
    r.exercise(pixels, drop=True, both=True)
    print("PASS: suspend and abort with no XIMR response, no false completion")
    r = new()
    r.store(GUI + 0x28, 1023)
    r.exercise(pixels, 0x20, (3, 4))
    print("PASS: abort, late completion without wake, producer wrap, ordered keys")
    r = new()
    r.exercise(pixels, 0x20, drop=True, mode="sync")
    print("PASS: abort before XIMR while sync command is pending")
    r = new()
    r.exercise(pixels, 0, mode="signal")
    print("PASS: genuine wake cleared once")
    r = new()
    r.exercise(pixels, 0, mode="foreign")
    print("PASS: unrelated task used the original wait")
    r = new()
    r.store(READY, 0)
    ordinary(r, 8, False)
    v.require(not r.load(WIN), "unready window still live")
    r = new()
    r.store(DISPLAY + 0x24, 0xfe1e3129)
    ordinary(r, 8, False)
    r.store(DISPLAY + 0x24, ORIGINAL)
    ordinary(r, 6, True)
    r.stop(free=False)
    print("PASS: unready GUI and foreign slot respected, MENU restored hook, one free")
    r = new()
    r.stop()
    print("PASS: idle shutdown with inaccessible display memory")
    r = new()
    r.exercise(pixels, 0x15, tuple([3, 4, 5] * 21))
    print("PASS: last eligible queue position with 63 deferred inputs")
    print("OFFLINE: modeled key redraw, kernel, queue consumer and peer. No hardware claim.")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
