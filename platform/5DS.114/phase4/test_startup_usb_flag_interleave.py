# SPDX-License-Identifier: GPL-2.0-or-later
"""V94. Locate the return-port sample between a controller wait and callback."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_fpga import INNER, PORT, WAIT
from test_startup_usb_access_budget import DELETE, READ, TAKE, issue
from test_startup_usb_bus_worker import Bus, segment
from test_startup_usb_flag_owners import READY, REPLY
from test_startup_usb_status import POLL
from test_usb_replay import run, v

CAPTURE, EXTRACT, CALLBACK = 0xfe3ddbd6, 0xfe3ddbda, 0xfe3df91e


def transition(r, mask, rising, point):
    bus = Bus(r)
    cpu = r.cpu
    old, new = (0, mask) if rising else (mask, 0)
    expected = new if point in (WAIT+4, CAPTURE) else old
    r.store(PORT+52, old << 8)
    cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    cpu.reg_write(REGS[0], mask)
    cpu.reg_write(REGS[1], 0)
    segment(r, POLL+1, INNER, issue(r, 80, READ, 0x99, 0))
    hits = []

    def change(cpu, pc, size, data):
        v.require(r.load(PORT+52) == old << 8, "prior port")
        hits.append(pc)
        r.store(PORT+52, new << 8)

    # Use the missing-interrupt path so the interrupt fixture does not
    # overwrite the port. Change only its sampled halfword at the named PC.
    hook = cpu.hook_add(UC_HOOK_CODE, change, begin=point, end=point)
    try:
        bus.service(80, (READ, 0x99, 0, expected), "missing")
    finally:
        cpu.hook_del(hook)
    segment(r, INNER+1, STOP, [(TAKE, (80, 5000), 0), (DELETE, (80,), 0)])
    v.require(hits == [point] and not bus.interrupts and r.load(PORT+52) == new << 8
              and cpu.reg_read(REGS[0]) == int(expected == 0), "sample and poll")


def exercise(r):
    for mask in (READY, REPLY):
        for rising in (False, True):
            for point in (WAIT+4, CAPTURE, EXTRACT, CALLBACK):
                transition(r, mask, rising, point)


if __name__ == "__main__":
    run("v94", exercise, [], "1024 rising and falling return-port samples")
