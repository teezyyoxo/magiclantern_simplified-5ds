"""Run the linked ARM wrappers and ML worker with synthetic DryOS boundaries."""
from argparse import ArgumentParser
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1,
                               UC_ARM_REG_R2 as R2, UC_ARM_REG_R3 as R3,
                               UC_ARM_REG_R4 as R4, UC_ARM_REG_R12 as IP,
                               UC_ARM_REG_PC as PC, UC_ARM_REG_SP as SP,
                               UC_ARM_REG_LR as LR)
from verify import CORE, SYMBOLS as S, STUBS, pinned, v

STOP, INFO, LAMP, MODE = 0x404040, 0x8000, 0xd20b089c, 0x6f24
SCREEN = S["prism_screen"]
WIDTH, HEIGHT = 224, 48
BLANK = bytes(WIDTH * HEIGHT // 8)


def reference(payload, mode):
    """Independent host raster of the same ML 8 by 8 font."""
    bitmap = bytearray(BLANK)
    font = S["fontImg"] - CORE

    def dot(x, y):
        bitmap[(y * WIDTH + x) // 8] |= 128 >> (x % 8)

    def label(x, y, text):
        for i, char in enumerate(text):
            offset = font + 8 * (ord(char) - 32)
            for row, bits in enumerate(payload[offset:offset + 8]):
                for col in range(8):
                    if bits & (1 << col):
                        dot(x + 8 * i + col, y + row)

    label(4, 4, "PRISM  /  MAGIC LANTERN")
    label(4, 16, "EOS 5DS   Canon 1.1.4")
    for x in range(4, WIDTH - 4):
        dot(x, 28)
    label(4, 35, "GUI mode")
    label(100, 35, {1: "Playback", 2: "Canon menu"}.get(mode, "Other"))
    return bitmap


def replay(payload, mode, result=0x82, bad_arg=False):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    reg, put = cpu.reg_read, cpu.reg_write
    for addr, size in [(CORE, 0x2000), (INFO, 4096), (MODE, 4096), (LAMP, 4096),
                       (0x3f8000, 0x8000), (STOP, 4096), (STUBS["init_task"], 4096),
                       (STUBS["task_create"], 4096), (STUBS["create_init_task"], 4096)]:
        cpu.mem_map(addr & ~4095, size)
    cpu.mem_write(CORE, payload)
    cpu.mem_write(MODE, struct.pack("<I", mode))
    cpu.mem_write(INFO, struct.pack("<5I", 0x2e8000, 0xe4000, CORE, 0x1149f4, 0x2e0df4))
    writes = []
    top = 0x400000

    def observe(uc, access, addr, size, value, user_data):
        if top - 0x4000 <= addr and addr + size <= top:
            return
        writes.append((addr, size, value))

    def word(addr):
        return struct.unpack("<I", cpu.mem_read(addr, 4))[0]

    def run(start, stop):
        cpu.emu_start(start, stop, count=500000)
        v.require(reg(PC) == stop and reg(SP) % 8 == 0, f"boundary {stop:#x}")

    def returned(value):
        put(R0, value)
        for r in (R1, R2, R3, IP):
            put(r, 0xdeadbeef)
        return reg(LR)

    def frame():
        return cpu.mem_read(SCREEN, len(BLANK))

    def saved():
        return [reg(r) for r in range(R4, IP)]

    cpu.hook_add(UC_HOOK_MEM_WRITE, observe)
    for r in range(R4, IP):
        put(r, 0x11110000 + r)
    initial = saved()
    put(SP, top)
    put(LR, STOP)
    put(R0, INFO)
    run(S["my_create_init_task"], STUBS["create_init_task"])
    v.require(reg(R0) == INFO and reg(R1) == S["my_init_task"] and reg(SP) == top and
              reg(LR) == STOP and saved() == initial, "stock creator arguments")
    v.require(writes == [(S["ml_reserved_mem"], 4, 0x1400), (INFO + 8, 4, S["_bss_end"]),
                         (INFO + 12, 4, 0x1135f4)], "user memory reservation")
    writes.clear()

    init = reg(R1)
    args = [0x11, 0x22, 0x33, 0x44]
    for r, arg in zip((R0, R1, R2, R3), args):
        put(r, arg)
    run(init, STUBS["init_task"] & ~1)
    v.require([reg(r) for r in (R0, R1, R2, R3)] == args and
              writes == [(S["ml_used_mem"], 4, 0x1400), (LAMP, 4, 0xc0003)], "pre-init")
    writes.clear()
    run(returned(0x13579bdf), STUBS["task_create"])
    entry, arg = reg(R3), word(reg(SP))
    v.require(cpu.mem_read(reg(R0), 8) == b"ml_init\0" and reg(R1) == 30 and
              reg(R2) == 0x4000 and entry == S["prism_init"] and arg == SCREEN and
              not writes and not word(S["prism_ready"]), "ML task call")
    run(returned(result), STOP)
    v.require(reg(R0) == 0x13579bdf and saved() == initial and reg(SP) == top and
              writes == [(S["prism_task_result"], 4, result)] and frame() == BLANK,
              "stock result or premature render")
    if result in (3, 5):
        return  # failed creation, no synthetic dispatch

    writes.clear()
    top = 0x3fc000
    put(SP, top)
    put(LR, STOP)
    put(R0, 0 if bad_arg else arg)
    run(entry, STOP)
    v.require(reg(SP) == top and saved() == initial, "worker return")
    if bad_arg:
        v.require(not writes and frame() == BLANK, "bad task argument")
        return
    v.require(writes[-1] == (S["prism_ready"], 4, 1) and
              [w for w in writes[:-1] if not (SCREEN <= w[0] < SCREEN + len(BLANK) and w[1] == 1)]
              == [(S["prism_mode"], 4, mode)], "worker write bounds or ordering")
    actual = frame()
    v.require(actual == reference(payload, mode), "render mismatch")
    writes.clear()
    for x, y in [(WIDTH, 0), (0, HEIGHT), (0xffffffff, 0)]:
        put(R0, x)
        put(R1, y)
        put(R2, 1)
        put(LR, STOP)
        run(S["disp_set_pixel"], STOP)
    v.require(not writes and frame() == actual, "clipping")
    return actual


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--preview", type=Path, help="write playback buffer as a new PBM file")
    args = parser.parse_args()
    core = pinned(args.bundle)["phase4.bin"]
    playback = replay(core, 1)
    replay(core, 2)
    replay(core, 0xffffffff)
    replay(core, 1, result=3)
    replay(core, 1, result=5)
    replay(core, 1, bad_arg=True)
    if args.preview:
        with args.preview.open("xb") as f:
            f.write(f"P4\n{WIDTH} {HEIGHT}\n".encode() + playback)
    print("PASS: 3 mode renders, clipping, 2 creation failures and bad argument (synthetic dispatch)")
