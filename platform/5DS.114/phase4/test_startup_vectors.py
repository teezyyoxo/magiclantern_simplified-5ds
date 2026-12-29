# SPDX-License-Identifier: GPL-2.0-or-later
"""V60. Run the FPGA interrupt installer through the board line-enable store."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from test_startup_natural import FLAGS, Natural, bundle, expected_pixels, stock, v, verify_v33
from test_startup_pipeline import HANDLERS
from test_startup_serial import INSTALL, LINE, PNG, VECTOR, neutral, snapshot

BIND = 0xfe3f4378
BOARD = [*INSTALL[3:], (0x1d24, 0x1d28), (0xfe0f77f4, 0xfe0f7806),
         (0xfe0f7984, 0xfe0f79e8)]
PROFILES = ("ready", "fifth", "exhausted", "timeout")


class Vectors:
    def setup_lines(self):
        cpu = self.cpu
        for page in (VECTOR & ~4095, (VECTOR+8*432-1) & ~4095, LINE-4096, LINE):
            if not any(lo <= page <= hi for lo, hi, _ in cpu.mem_regions()):
                cpu.mem_map(page, 4096)
        self.code = [*self.code, *BOARD]
        # Run the board limit setup through its return, before the next
        # subsystem is called. Interrupt controller reads use simulated RAM.
        saved = cpu.context_save()
        cpu.emu_start(0xfe0f77f5, 0xfe0f7806, count=300)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0f7806 and self.load(0x44d8) == 432,
                  "board line limit")
        cpu.context_restore(saved)
        self.vector_writes = []
        self.vector_hooks = [cpu.hook_add(UC_HOOK_MEM_WRITE, self.record_line, begin=a, end=b)
                             for a, b in ((VECTOR, VECTOR+8*432-1), (LINE+16, LINE+19))]

    def record_line(self, cpu, kind, address, size, value, data):
        self.vector_writes.append((cpu.reg_read(UC_ARM_REG_PC), address, size,
                                   self.load(address), value))

    def check_lines(self, passes):
        expected = []
        last = 0
        for i in range(passes):
            for line, handler in HANDLERS:
                addr = VECTOR+8*line
                expected.extend([(0xfe2fbe28, addr, 4, handler if i else 0, handler),
                                 (0xfe2fbe30, addr+4, 4, 0, 0),
                                 (0xfe0f79da, LINE+16, 4, last, line)])
                last = line
                v.require(self.load(addr) == handler and self.load(addr+4) == 0, "vector contents")
        v.require(self.vector_writes == expected, "install and enable sequence")
        for hook in self.vector_hooks:
            self.cpu.hook_del(hook)


class Ordered(Vectors, Natural):
    def setup_steps(self):
        self.setup_lines()
        return [step for step in super().setup_steps() if step[0] != BIND]


def check_frames(dest):
    names = {f"v60-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require({p.name for p in dest.iterdir()} == names, "V60 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = 0
    for label in PROFILES:
        class Probe(Ordered):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            runs += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v60")
        print("PASS:", label, "16 menus, controller replies per start", r.interrupts)
    v.require(runs == 64, "ordered coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 192 interrupt installations, 64 skipped second setups")
    print("LIMIT: ordered startup, simulated registers, task and interrupt delivery.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
