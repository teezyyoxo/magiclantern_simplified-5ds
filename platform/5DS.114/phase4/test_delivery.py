"""Interleave the 5DS.114 property manager with the linked private redraw task."""
import struct

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_display import Display, FRAME, SIZE, TASK
from test_services import REGS, STOP
from test_worker import SERVICES, SYMBOLS, context, inputs, v

MANAGER, RECORDS, PACKET, TOKEN = 0x300000, 0x301000, 0x303000, 0x304000
PAYLOAD, OBSERVER, QUEUE, ENGINE = 0x305000, 0x306000, 0x2240, 0x2250
REGISTER, CLEANUP, NOTIFY = 0xfe34ff1b, 0xfe3500bd, 0xfe34d715
INACTIVE = 0xffffffff
GUI, LV, ZOOM, VIDEO = 0x80020000, 0x80050022, 0x80050015, 0x80000039
OUTPUT, HDMI, CODE, RCA = 0x80030030, 0x8003002c, 0x8003002e, 0x80030018
MODE, CUSTOM, SHOOT, MOVIE = 0x80000001, 0x80000000, 0x80040004, 0x8004001c
ALO, MLU, HTP = 0x8000003d, 0x80000047, 0x8000004a
TERMINATE, ABORT = 0x80010001, 0x80010002


def word(value):
    return struct.pack("<I", value)


DISPLAY = (
    (GUI, word(1), "gui_state", 1),
    (VIDEO, struct.pack("<8I", 1, 2, 2997, 0, 0, 0, 0, 0), "video_mode_fps_x100", 2997),
    (CUSTOM, word(2), "shooting_mode_custom", 2),
    (MODE, word(3), "shooting_mode", 3),
    (HDMI, word(1), "ext_monitor_hdmi", 1),
    (CODE, word(2), "hdmi_code", 2),
    (RCA, word(1), "_ext_monitor_rca", 1),
    (SHOOT, word(4), "shooting_type", 4),
    (MOVIE, word(1), "lv_movie_select", 1),
    (ZOOM, word(5), "lv_dispsize", 5),
    (LV, word(0), "lv", 1),
    (OUTPUT, word(1) + word(2), "lv_disp_mode", 1),
)


class Events(Display):
    interrupt = None
    delivering = False

    def prepare(self, s, fault, real_allocator=False):
        super().prepare(s, fault, real_allocator)
        self.cpu.mem_map(MANAGER, 0x7000, UC_PROT_READ | UC_PROT_WRITE)
        self.cpu.mem_map(0xa000, 4096, UC_PROT_READ | UC_PROT_WRITE)
        self.store(MANAGER + 4, QUEUE)
        self.store(MANAGER + 0x1c, INACTIVE)
        self.store(0xa2c8, ENGINE)
        self.store(0xa328, 0xfe000001)  # synthetic positive-ID lookup boundary
        self.code += [(0xfe465c12, 0xfe465c76), (0xfe465a94, 0xfe465ab8),
                      (0xfe4661f4, 0xfe466226), (0xfe34ff1a, 0xfe35008a),
                      (0xfe34d714, 0xfe34d820), (0xfe3500bc, 0xfe350176)]
        self.packets, self.releases, self.completed = [], [], 0
        self.acks = []

    def step(self, cpu, pc, size, unused):
        if pc == SERVICES["prop_register_slave"][0]:
            a, b, c, d = (cpu.reg_read(reg) for reg in REGS)
            super().respond(pc, a, b, c, d)
            self.store(0x511c, MANAGER)
            self.callback = c
            self.save = self.load(cpu.reg_read(UC_ARM_REG_SP))
            self.ids = struct.unpack("<101I", cpu.mem_read(a, 404))
            self.records = {ident: RECORDS + i * 64 for i, ident in enumerate(self.ids)}
        if pc == 0xfe4661f4:
            self.acks.append(tuple(cpu.reg_read(reg) for reg in REGS[:2]))
        return super().step(cpu, pc, size, unused)

    def respond(self, pc, a, b, c, d):
        if pc == 0xfe3f4510:
            v.require(a in (420, 1224), "registration packet or token size")
            return PACKET if a == 420 else TOKEN
        if pc == 0xfe3f44e8:
            v.require(a == PACKET + 16 and c == 404, "property ID copy")
            self.cpu.mem_write(a, bytes(self.cpu.mem_read(b, c)))
            return a
        if pc == 0xfe3f4418:
            v.require((a, b) == (QUEUE, MANAGER), "property manager queue")
            self.packets.append((c, d, self.load(self.cpu.reg_read(UC_ARM_REG_SP))))
            return 0
        if pc == 0xfe34d5e6:
            return self.records[a]
        if pc == 0xfe000000:
            return a
        if pc == 0xfe46a386:
            return 1  # no cached value for a positive ID
        if pc == 0xfe3f4530:
            return 0
        if pc == 0xfe3f4520:
            self.releases.append(a)
            return 0
        if pc in (0xfe52a4cc, 0xfe52a552):
            v.require(a == 1, "delivery begin/end")
            self.completed += int(pc == 0xfe52a552)
            return 0
        v.require(not self.delivering, f"unexpected delivery service {pc:#x}")
        return super().respond(pc, a, b, c, d)

    def subscribe(self, data):
        self.boot(data)
        self.watch()
        rom = data[0]
        v.require(len(self.records) == 101 and not {0x80000007, 0x80030033}.intersection(self.ids),
                  "duplicate or denied property subscription")
        v.require([v.word(rom, 0x9fb624 + i * 8) for i in (3, 5)] == [REGISTER, CLEANUP],
                  "property event consumers")
        v.require(self.packets == [(3, PACKET, 420)] and
                  struct.unpack("<105I", self.cpu.mem_read(PACKET, 420)) ==
                  (self.callback, 0, self.save, 101, *self.ids), "linked registration")
        self.packets.clear()
        for ident, ptr in self.records.items():
            self.store(ptr, ident)
            self.store(ptr + 0x1c, ptr + 0x1c)
            self.store(ptr + 0x20, ptr + 0x1c)
        # The real manager stores a token and immediately delivers cached
        # HTP. No property is currently pending, so cleanup stays local.
        self.store(self.records[HTP] + 4, 1)
        self.store(self.records[HTP] + 8, 4)
        self.delivering = True
        self.call(REGISTER, (MANAGER, PACKET), ENGINE, limit=50000)
        self.delivering = False
        v.require(self.entered_handlers == self.handlers[HTP], "cached handler")
        self.entered_handlers.clear()
        v.require(self.acks == [(TOKEN, HTP)] and not self.packets and
                  self.releases == [PACKET] and self.invoke("get_htp") == 1, "cached delivery")
        v.require(self.load(TOKEN) == 101 and self.load(TOKEN + 4) == self.callback and
                  not self.load(TOKEN + 8), "subscription token")
        for ptr in self.records.values():
            head = ptr + 0x1c
            node = self.load(head)
            v.require(node == self.load(head + 4) and self.load(node) == head and
                      self.load(node + 4) == head and self.load(node + 8) == TOKEN, "subscriber")
        self.acks.clear()

    def send(self, ident, payload, pending=True, dispatch=True):
        v.require(len(payload) <= 4096, "property fixture payload too large")
        refresh = dispatch and ident in self.display_ids and not self.load(self.s["_hold_your_horses"])
        record = self.records[ident]
        self.store(record + 8, len(payload))
        if len(payload) <= 4:
            self.cpu.mem_write(record + 4, payload.ljust(4, b"\0"))
        else:
            self.cpu.mem_write(PAYLOAD, payload)
            self.store(record + 4, PAYLOAD)
        self.delivering = True
        self.call(NOTIFY, (MANAGER, ident, int(pending)), ENGINE, limit=50000)
        expected = self.handlers[ident] if dispatch else []
        v.require(self.entered_handlers == expected, f"handler count/order {ident:#x}")
        v.require(self.refreshes == ([(1, len(expected), 0)] if refresh else []),
                  f"refresh count or order {ident:#x}")
        self.refreshes.clear()
        self.entered_handlers.clear()
        v.require(self.acks == [(TOKEN, ident)], "expected one acknowledgement")
        self.acks.clear()
        if pending:
            v.require(self.packets == [(5, TOKEN, ident)] and self.load(record + 12) == 1 and
                      self.load(MANAGER + 0x1c) == ident, "pending cleanup")
            self.packets.clear()
            before = self.completed
            self.call(CLEANUP, (MANAGER, TOKEN, ident), ENGINE)
            v.require(self.completed == before + 1, "missing completion")
        v.require(not self.packets and not self.load(record + 12) and
                  self.load(MANAGER + 0x1c) == INACTIVE, "stale delivery")
        self.delivering = False

    def watch(self):
        # The linked table contains (property, length/ack, handler).
        # Count handler *entries*, independently of the single cleanup.
        self.display_ids = {i for i, *_ in DISPLAY}
        ids = self.display_ids | {HTP, MLU, ALO, ABORT, TERMINATE}
        self.refreshes = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.record_refresh, begin=self.dirty, end=self.dirty)
        self.handlers = {i: [] for i in ids}
        self.entered_handlers = []
        start = self.s["_prop_handlers_start"]
        raw = self.cpu.mem_read(start, self.s["_prop_handlers_end"] - start)
        for ident, _, fn in struct.iter_unpack("<3I", raw):
            if ident in ids and fn:
                self.handlers[ident].append(fn)
        v.require(all(self.handlers.values()), "missing linked property handler")
        v.require(sum(len(self.handlers[i]) for i in self.display_ids) == 28,
                  "display handler inventory")
        for fn in {f for group in self.handlers.values() for f in group}:
            self.cpu.hook_add(UC_HOOK_CODE, self.record_handler, begin=fn, end=fn)
        self.cpu.ctl_flush_tb()

    def record_handler(self, cpu, pc, size, unused):
        self.entered_handlers.append(pc)

    def record_refresh(self, cpu, kind, addr, size, value, unused):
        if self.delivering:
            self.refreshes.append((value, len(self.entered_handlers), len(self.acks)))

    def execute(self, start, limit):
        if not self.interrupt:
            return super().execute(start, limit)

        target, deliver = self.interrupt
        self.interrupt = None
        cpu = self.cpu
        hit = False

        def pause(cpu, kind, addr, size, value, unused):
            nonlocal hit
            if addr == target and (addr != self.valid or value == 1):
                v.require(self.locked and not self.load(self.valid), "unprotected conversion")
                hit = True
                cpu.emu_stop()

        hook = cpu.hook_add(UC_HOOK_MEM_WRITE, pause, begin=target, end=target)
        super().execute(start, limit)
        cpu.hook_del(hook)
        v.require(hit and self.locked and self.active.name == TASK, "missed renderer")
        # Switch only after emu_start returns. The property manager uses
        # Replay.call's separate stack while the renderer still owns bmp_lock.
        saved, renderer = cpu.context_save(), self.active
        self.active = None
        cpu.context_restore(self.idle)
        self.store(SYMBOLS["current_task"], OBSERVER)
        # Neither the indexed source nor the output belongs to a subscriber.
        canvas = cpu.mem_read(self.canvas, SIZE // 4)
        span = (SIZE + 4095) & ~4095
        cpu.mem_protect(FRAME, span, UC_PROT_READ)
        try:
            deliver(self)
            v.require(self.locked and cpu.mem_read(self.canvas, SIZE // 4) == canvas,
                      "subscriber changed the canvas or lock")
        finally:
            cpu.mem_protect(FRAME, span, UC_PROT_READ | UC_PROT_WRITE)
            self.store(SYMBOLS["current_task"], renderer.descriptor)
            self.active = renderer
            cpu.context_restore(saved)
        super().execute(cpu.reg_read(UC_ARM_REG_PC), limit)

    def interleave(self, deliver, target=FRAME + SIZE // 2):
        self.invoke("refresh_yuv_from_rgb")
        self.interrupt = (target, deliver)
        self.tick()
        v.require(not self.interrupt and not self.load(self.valid), "stale frame published")


def check_delivery(data):
    r = context(*data, replay_type=Events)
    r.subscribe(data)
    r.send(HTP, word(0), pending=False)
    v.require(r.invoke("get_htp") == 0, "nonpending HTP update")
    r.send(GUI, word(1))
    r.send(VIDEO, struct.pack("<8I", 1, 2, 2997, 0, 0, 0, 0, 0))
    v.require(r.load(r.s["gui_state"]) == 1 and
              r.load(r.s["video_mode_fps_x100"]) == 2997, "live property values")
    r.send(HTP, word(1))
    v.require(r.invoke("get_htp") == 1, "pending HTP update")
    print("PASS: 5DS.114 property delivery: 101 subscriptions, cached and live updates, cleanup OK")


def raw_invalid(r, ident, ptr, size):
    # A manager record always supplies a buffer for inline data. Test
    # invalid pointers separately at the linked callback boundary.
    r.delivering = True
    r.call(r.callback, (ident, 0, ptr, size), None, limit=10000)
    r.delivering = False
    v.require(not r.entered_handlers and r.acks == [(TOKEN, ident)] and
              not r.packets, "malformed callback")
    r.acks.clear()


def check_inputs(r):
    r.store(r.s["_hold_your_horses"], 1)
    r.send(GUI, word(2))
    r.store(r.s["_hold_your_horses"], 0)
    v.require(r.load(r.s["gui_state"]) == 2 and not r.load(r.dirty), "early property")
    for ident, payload in ((GUI, b""), (GUI, b"\x04"), (OUTPUT, word(1)),
                           (TERMINATE, b"\0"), (ABORT, b"\x01")):
        r.send(ident, payload, dispatch=False)
    raw_invalid(r, GUI, 0, 4)
    raw_invalid(r, LV, PAYLOAD + 1, 4)
    r.send(TERMINATE, word(4))
    r.send(ABORT, word(INACTIVE))
    r.send(MLU, word(4))
    r.send(ALO, b"\x02\0\0")
    v.require(r.invoke("get_alo") == 2 and r.invoke("get_mlu") == 4 and
              r.load(r.s["gui_state"]) == 2 and not r.load(r.dirty) and
              not r.load(r.s["ml_shutdown_requested"]), "non-display or invalid update")
    r.tick()
    v.require(not r.owns, "idle property allocation")


def check_redraw(data):
    r = context(*data, replay_type=Events)
    r.subscribe(data)
    check_inputs(r)
    r.invoke("bmp_fill", 8, 0, 0, 8, 1)
    r.tick()
    expected = r.cpu.mem_read(FRAME, SIZE)
    v.require(r.load(r.valid) and any(expected), "initial frame")
    r.interrupt = (FRAME + SIZE // 2, lambda r: r.send(HTP, word(0)))
    r.invoke("refresh_yuv_from_rgb")
    r.tick()
    v.require(not r.interrupt and r.load(r.valid) and not r.load(r.dirty) and
              not r.invoke("get_htp"), "unrelated property cancelled redraw")

    def retry():
        v.require(r.owns and r.load(r.dirty) and not r.load(r.valid), "missing refresh")
        r.tick()
        v.require(r.load(r.valid) and not r.load(r.dirty) and r.load(r.frame) == FRAME
                  and r.cpu.mem_read(FRAME, SIZE) == expected, "incomplete retry")

    for ident, payload, name, value in DISPLAY:
        r.interleave(lambda r: r.send(ident, payload))
        v.require(r.load(r.s[name]) == value, f"state after {name}")
        retry()
    v.require(r.load(r.s["rca_monitor"]) == 1, "second RCA handler")
    # The output and video records above used external data. A truncated
    # video notification must invalidate the previously observed FPS.
    r.send(VIDEO, word(1))
    v.require(not r.load(r.s["video_mode_fps_x100"]), "stale FPS")
    retry()

    def burst(r):
        for value in (2, 3, 4):
            r.send(GUI, word(value))
        r.send(LV, word(1))
        r.send(HDMI, word(0))

    r.interleave(burst)
    v.require(r.load(r.s["gui_state"]) == 4 and not r.load(r.s["lv"]) and
              not r.load(r.s["ext_monitor_hdmi"]), "latest property state")
    retry()
    r.interleave(lambda r: r.send(ZOOM, word(1)), target=r.valid)
    retry()
    print("PASS: 12 mid-frame deliveries, handler order, malformed inputs, burst and publication retry")
    check_stop(r, TERMINATE, 0)
    r = context(*data, replay_type=Events)
    r.subscribe(data)
    check_stop(r, ABORT, 1)
    print("PASS: shutdown and abort during conversion, frame retirement and late acknowledgements")


def check_stop(r, ident, value):
    previous = r.load(r.s["gui_state"])
    r.interleave(lambda r: r.send(ident, word(value)))
    v.require(r.load(r.s["ml_shutdown_requested"]) and r.batch[TASK].exited and
              not r.owns and not r.load(r.frame), "frame not retired")
    r.send(GUI, word(previous + 1), dispatch=False)
    v.require(r.load(r.s["gui_state"]) == previous, "late notification ran handlers")


if __name__ == "__main__":
    data = inputs()
    check_delivery(data)
    check_redraw(data)
