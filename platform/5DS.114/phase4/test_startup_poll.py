# SPDX-License-Identifier: GPL-2.0-or-later
"""V49. Compare the device readiness poll and the startup semaphore."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R0
from test_startup_registration import (FLAGS, LOG, Registration, bundle, expected_pixels,
                                        stock, v, verify_v33)

INIT, FLAG, GPIO = 0xfe3e0315, 0x5b90, 0xd20b0214
DELAY, DEVICE = 0xfe3f4500, 0xfe3de25e
CASES = (1, 19999, 20000, 20001, 39999, 40000, 0)


class Poll(Registration):
    scenario = "wake"
    ready_on = 1
    polling = False

    def step(self, cpu, pc, size, data):
        if self.polling:
            if pc == 0xfe4c3f60:
                port = cpu.reg_read(UC_ARM_REG_R0)
                if port == GPIO:
                    self.reads += 1
                    if self.reads == self.ready_on:
                        self.store(port, 1 << 16)
                else:
                    v.require(port == GPIO-4, "unexpected sample")
                    self.other += 1
            if 0xfe4c3f60 <= pc < 0xfe4c3f6e or 0xfe3e05c2 <= pc < 0xfe3e0614:
                return
            if pc == DELAY:
                v.require(self.reads == 20000 and self.load(GPIO+0x7fc) == self.load(GPIO+0x7f8)
                          == 0xc0003, "midpoint writes")
            if pc == DEVICE:
                self.transfers += 1
        super().step(cpu, pc, size, data)

    def produce(self):
        cpu = self.cpu
        for page in (0xd4013000, 0xd20b0000, 0xd209f000, 0xc8040000):
            if not any(lo <= page <= hi for lo, hi, _ in cpu.mem_regions()):
                cpu.mem_map(page, 4096)
        self.reads = self.other = self.transfers = 0
        self.store(GPIO, 0xffff)
        v.require(not self.load(FLAG), "initial device state")
        steps = [(0xfe3f43f8, (None, initial), 0x300+i)
                 for i, initial in enumerate((0, 0, 0, 1, 1))]
        steps.extend([(0xfe465c12, (None, 4, 0xfe3e02af, 0), 0), (0xfe3dfcfe, (), 0),
                      (0xfe516b2a, (0xfe3ddc85,), 0)])
        steps.extend((0xfe3f4378, (None, irq, handler, 0), 0)
                     for irq, handler in ((270, 0xfe3dfda5), (222, 0xfe3dfdd7), (186, 0xfe3e0001)))
        steps.extend([(0xfe46587a, (), 0)]*8)
        n = self.ready_on or 40000
        success = n < 40000
        if n >= 20000:
            steps.extend([(LOG, (0, 22, None, int(n == 20000)), 0), (DELAY, (100,), 0)])
        if success:
            report = (LOG, (0, 3), 0)
            steps.extend([(LOG, (0, 3, None, n), 0), report, (0xfe3ddcc2, (), 0), (0xfe3ddd88, (), 0),
                          (0xfe3dde5e, (), 0), report])
            for count in (2, 2, 14):
                steps.extend([(DEVICE, (), 0)]*count)
                steps.append(report)
            steps.extend([(DEVICE, (0xfe74bdcc, 21, 0), 0xb0b), (0xfe3f44e0, (0x302, 100), 9 if n == 20001 else 0),
                          (0xfe3ddc38, (), 0), (0xfe3f44a8, (None, 32), 0)])
        else:
            steps.append((LOG, (0, 6), 0))
        with self.allow((INIT-1, 0xfe3e03f4), (0xfe3e0598, 0xfe3e07a8), (0xfe4c3f60, 0xfe4c3f6e)):
            original = self.code
            # Bound device subservices, including creation and take of the
            # inner semaphores. Keep the outer give and wait in the kernel.
            modeled = {pc for pc, _, _ in steps}
            self.code = [(a, b) for a, b in original if not any(a <= pc < b for pc in modeled)]
            self.polling = True
            self.call(0xfe0ee853, (0,), 0, *steps, (0xfe3f4140, (), 0), limit=800000)
            v.require(self.reads == n and self.other == success and self.load(FLAG) == success
                      and self.transfers == (19 if success else 0)
                      and self.load(GPIO) >> 16 == int(bool(self.ready_on))
                      and self.load(GPIO+0x7fc) == (0xd0002 if success else 0xc0003)
                      and self.load(GPIO+0x7f8) == (0xd0002 if n >= 20000 else 0), "device outcome")
            if success:
                self.call(INIT, (), None)
                v.require(self.reads == n and self.load(FLAG) == 1, "re-entry")
            self.polling = False
            self.code = original


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    initialized = completed = 0
    for edge in CASES:
        class Probe(Poll):
            ready_on = edge

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            initialized += r.load(FLAG)
            completed += 1
        print("PASS: 16 starts, readiness sample", edge or "never", "reads", r.reads, "flag", r.load(FLAG))
    v.require((completed, initialized) == (112, 80), "poll coverage")
    print("PASS: 112 verified menus, 80 initialized flags and 32 clear flags after semaphore wake")
    print("LIMIT: supplied register values, delay and device services, worker schedule and elapsed time.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
