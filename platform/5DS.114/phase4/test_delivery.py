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


class Events(Display):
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
        return super().respond(pc, a, b, c, d)

    def subscribe(self, data):
        self.boot(data)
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
        self.call(REGISTER, (MANAGER, PACKET), ENGINE, limit=50000)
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

    def send(self, ident, payload, pending=True):
        v.require(len(payload) <= 4096, "property fixture payload too large")
        record = self.records[ident]
        self.store(record + 8, len(payload))
        if len(payload) <= 4:
            self.cpu.mem_write(record + 4, payload.ljust(4, b"\0"))
        else:
            self.cpu.mem_write(PAYLOAD, payload)
            self.store(record + 4, PAYLOAD)
        self.call(NOTIFY, (MANAGER, ident, int(pending)), ENGINE, limit=50000)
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
    print("5DS.114 property delivery: 101 subscriptions, cached and live updates, cleanup OK")


if __name__ == "__main__":
    check_delivery(inputs())
