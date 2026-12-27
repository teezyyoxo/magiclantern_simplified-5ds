# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Carry the packaged loader's copied core into the GUI replay."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_abort_resume import neutral, snapshot
from test_dual import LED, STATUS, TX, NEXT
from test_v10 import CORE, RW, RX, expected_pixels, stock, v
from test_v12 import bundle
from test_v17 import Deferred, profile


class Chain(Deferred):
    def __init__(self, data, packets, thumb, ready):
        rom, core, s, self.loader, self.image = data
        self.core = core
        self.thumb = thumb
        self.ready = ready
        self.polls = 0
        self.writes = []
        self.sync = []
        # The fixture must not supply even a single instruction of
        # the inner application. Only the packaged copy can fill it.
        super().__init__(rom, b"\xcc" * len(core), s, packets)

    def status(self, cpu, access, addr, size, value, data):
        v.require(addr == STATUS and size == 4, "unexpected startup device read")
        self.polls += 1
        self.store(addr, 0x10 if self.polls == self.ready else 0x01)

    def write(self, cpu, access, addr, size, value, data):
        v.require(size == 4, "device store width")
        self.writes.append((addr, value, self.polls))

    def flush(self, cpu, pc, size, data):
        self.sync.append(len(self.writes))
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def drive_loader(self, entry):
        self.cpu.emu_start(entry, CORE, count=3000000)

    def start_core(self, s):
        m = self.cpu
        entry, sync = self.loader["_start"], self.loader["sync_caches"]
        m.mem_map(entry, (len(self.image)+4095) & ~4095, RX)
        m.mem_write(entry, self.image)
        m.mem_map(STATUS & ~4095, 4096, RW)  # TX shares this page.
        m.mem_map(NEXT & ~4095, 4096, RW)
        base = CORE & ~4095
        length = ((s["_text_end"]+4095) & ~4095) - base
        m.mem_protect(base, length, RW)
        m.mem_write(CORE-16, b"\x5a"*16)
        guard = bytes(m.mem_read(CORE+len(self.core), 16))
        hooks = [m.hook_add(UC_HOOK_MEM_READ, self.status, begin=0xc0000000, end=0xfdffffff),
                 m.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=0xc0000000, end=0xfdffffff),
                 m.hook_add(UC_HOOK_CODE, self.flush, begin=sync, end=sync)]
        self.drive_loader(entry | int(self.thumb))
        v.require(m.reg_read(UC_ARM_REG_PC) == CORE and self.polls == self.ready and
                  self.writes == [(LED, 0xd0002, 0), (TX, 0x20040, self.ready), (NEXT, 0, self.ready)] and
                  self.sync == [1, 3], "loader sequence")
        v.require(m.mem_read(CORE, len(self.core)) == self.core and
                  m.mem_read(CORE-16, 16) == b"\x5a"*16 and
                  m.mem_read(CORE+len(self.core), 16) == guard, "copy bounds")
        self.handoff_sp = m.reg_read(UC_ARM_REG_SP)
        for hook in hooks:
            m.hook_del(hook)
        m.mem_unmap(STATUS & ~4095, 4096)
        m.mem_unmap(NEXT & ~4095, 4096)
        m.mem_protect(base, length, RX)
        # Same registers, lamp, poisoned BSS and copied bytes. Later
        # OS task creation and peripheral responses use the GUI fixture.
        super().start_core(s)


def main(out, rom, dest=None, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, read in ((False, 1), (True, 4096)):
        r = Chain(data, packets, thumb, read)
        r.start(pixels)
        mode = "thumb" if thumb else "arm"
        if dest:
            snapshot(r, pixels, dest, "startup-" + mode, profile.TAG)
        print("PASS:", profile.TAG, mode, "ready on read", r.polls,
              "entry SP", hex(r.handoff_sp), "copied core to Shoot")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
