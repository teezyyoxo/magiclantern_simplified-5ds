"""Compare the stock ARM send and packaged startup in isolated memory."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from unicorn import (Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE,
                     UC_MODE_ARM, UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC)
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from test_application import CORE, inputs, v

STATUS, TX, LED, NEXT = 0xd0034020, 0xd0034014, 0xd20b089c, 0xd20c0084


def run(data, target, image, stock, ready):
    rom, core, _ = data
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    rx, rw = UC_PROT_READ | UC_PROT_EXEC, UC_PROT_READ | UC_PROT_WRITE
    cpu.mem_map(0xfe000000, len(rom), rx)
    cpu.mem_write(0xfe000000, rom)
    cpu.mem_map(0x100000, 0x20000, rw)
    cpu.reg_write(UC_ARM_REG_SP, 0x11f000)
    for addr in (STATUS, LED, NEXT):
        cpu.mem_map(addr & ~4095, 4096, rw)
    reads, writes, sync = [], [], []

    def read(cpu, access, addr, size, value, user):
        v.require(addr == STATUS and size == 4, "unexpected loader device read")
        reads.append(addr)
        # Nonzero without bit 4 must still block. Bound the absent-peer
        # case here, never by changing the firmware's polling loop.
        cpu.mem_write(addr, bytes([0x11 if len(reads) == ready else 1, 0, 0, 0]))
        if ready is None and len(reads) == 16:
            cpu.emu_stop()

    def write(cpu, access, addr, size, value, user):
        v.require(size == 4, "device write size")
        writes.append((addr, value, len(reads)))

    def skip_cache(cpu, pc, size, user):
        sync.append(len(writes))
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_MEM_READ, read, begin=0xc0000000, end=0xfdffffff)
    cpu.hook_add(UC_HOOK_MEM_WRITE, write, begin=0xc0000000, end=0xfdffffff)
    if stock:
        # FE025A70 loads the constant, then calls FE0297A8 -> FE029110.
        start, end = 0xfe025a70, 0xfe025a78
    else:
        start, end = target["_start"], CORE
        cpu.mem_map(start, (len(image) + 4095) & ~4095, rx)
        cpu.mem_write(start, image)
        cpu.mem_map(CORE & ~4095, (len(core) + (CORE & 4095) + 4095) & ~4095)
        addr = target["sync_caches"]
        cpu.hook_add(UC_HOOK_CODE, skip_cache, begin=addr, end=addr)
    cpu.emu_start(start, end, count=1500000)
    expected = [] if stock else [(LED, 0xd0002, 0)]
    if ready:
        expected.append((TX, 0x20040, ready))
        if not stock:
            expected.append((NEXT, 0, ready))
    v.require(writes == expected and len(reads) == (ready or 16), "dual DIGIC exchange")
    v.require((cpu.reg_read(UC_ARM_REG_PC) == end) == bool(ready), "handoff without peer")
    if not stock:
        v.require(cpu.mem_read(CORE, len(core)) == core and sync == ([1, 3] if ready else [1]),
                  "core copy or cache boundaries")


if __name__ == "__main__":
    data = inputs()
    build = Path(sys.argv[1])
    loader = json.loads((build / "application.json").read_text())["loader"]
    image = (build / "autoexec.bin").read_bytes()
    v.require(sha256(image).hexdigest() == loader["sha256"], "wrong audited loader")
    for stock in (True, False):
        for ready in (1, 5, None):
            run(data, loader, image, stock, ready)
    print("PASS: stock and ML transmit paths with immediate, delayed and absent readiness")
