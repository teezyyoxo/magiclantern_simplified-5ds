"""Replay the audited 5DS application to selected boundaries, without devices."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from check_application import USER_END, CORE, STUBS, SYMBOLS, v
from test_services import Replay, STACK

INFO, SURFACE = 0x100000, 0x101000


def replay(rom, payload, s, occupied=False):
    r = Replay(rom)
    page = CORE & ~4095
    start, end = s["_bss_start"], s["_bss_end"]
    r.cpu.mem_map(page, ((end + 4095) & ~4095) - page)
    r.cpu.mem_map(0, 4096, UC_PROT_READ | UC_PROT_EXEC)
    for section in (0x4000, 0xd000):
        r.cpu.mem_map(section, 4096, UC_PROT_READ | UC_PROT_WRITE)
    r.cpu.mem_write(CORE, payload)
    r.cpu.mem_write(start, b"\xa5" * (end - start))
    r.code = [(CORE, CORE + len(payload))]
    # Execute the actual ARM entry up to the first cache operation.
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.cpu.emu_start(CORE, s["sync_caches"], count=100000)
    v.require(r.cpu.reg_read(UC_ARM_REG_PC) == s["sync_caches"] and
              r.cpu.reg_read(UC_ARM_REG_SP) == STACK, "startup cache boundary")
    reloc = s["_reloc"]
    v.require(r.cpu.mem_read(start, reloc - start) == bytes(reloc - start) and
              r.cpu.mem_read(reloc + 0x1e0, end - reloc - 0x1e0) == bytes(end - reloc - 0x1e0),
              "BSS outside relocation")
    v.check_relocated(rom[0xa0000:0xa0140] + rom[0xee2fc:0xee39c],
                      r.cpu.mem_read(reloc, 0x1e0), s)

    # Resume separately with a synthetic descriptor. No scheduler or live
    # display is connected. ROM calls below are intercepted before entry.
    r.cpu.mem_write(INFO, struct.pack("<5I", 0x2e8000, 0xe4000, CORE, USER_END - CORE, USER_END))
    r.call(s["my_create_init_task"], (INFO, STUBS["init_task"], 0x55), None,
           (STUBS["create_init_task"], (INFO, s["my_init_task"], 0x55), 0))
    v.require(r.load(INFO + 8) == end and r.load(INFO + 12) == USER_END - end and
              r.load(s["ml_reserved_mem"]) == end - CORE, "DryOS reservation")

    slot, debug = SYMBOLS["task_dispatch_hook"], SYMBOLS["DryosDebugMsg"] & ~1
    r.store(slot, 0x1234 if occupied else 0)
    args = (0x11, 0x22, 0x33, 0x44)
    hook = 0x1234 if occupied else s["my_task_dispatch_hook"]

    def init(*received):
        v.require(r.load(slot) == hook and r.load(s["ml_used_mem"]) == end - CORE,
                  "pre-init hook and footprint")
        return 0x13579bdf

    def surface(delay):
        r.store(SYMBOLS["_rgb_vram_info"], SURFACE)
        return 0

    def worker(name, priority, stack, entry, arg):
        v.require(r.cpu.mem_read(name, 8) == b"ml_init\0" and
                  r.load(s["rgb_vram_info"]) == SURFACE, "worker and display descriptor")
        return 0x82

    wait = STUBS["msleep"]
    r.store(SURFACE + 4, 0x12340000)
    r.store(s["ml_gui_initialized"], 0 if occupied else 1)
    calls = [] if occupied else [(debug, (0, 15), 0)]
    calls += [(STUBS["init_task"] & ~1, args, init),
              (debug, (50, 3), 0), (debug, (50, 3), 0), (wait, (100,), surface)]
    calls += [(wait, (50,), 0)] * (51 if occupied else 1)
    calls += [(STUBS["task_create"], (None, 30, 0x4000, s["my_big_init_task"], 0), worker)]
    r.call(s["my_init_task"], args, 0x13579bdf, *calls, limit=3000)
    v.require(r.load(slot) == hook, "post-init hook")
    for mode in ("movie", "photo"):
        r.call(s["get_digic_iso_gain_" + mode], (), 1024)


if __name__ == "__main__":
    build = Path(sys.argv[1])
    rom = Path(sys.argv[2]).read_bytes()
    record = json.loads((build / "application.json").read_text())
    payload = (build / "magiclantern.bin").read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH and
              sha256(payload).hexdigest() == record["sha256"], "ROM and audited core")
    for occupied in (False, True):
        replay(rom, payload, record["symbols"], occupied)
    print("PASS: BSS, four branches, reservation, hook ownership, GUI ready and timeout, "
          "ml_init request, Canon return and neutral gain")
