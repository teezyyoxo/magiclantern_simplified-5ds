"""Offline audit for the isolated 5DS.114 single-worker candidate."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct
import tempfile

from check_application import check_package
from verify import CORE, STUBS, v

PINS = {
    "v8a": {
        "v8a.bin": "5764cb3139314f13d582776f345401999bc8524f3dbd37247522ea1c0ca21fd9",
        "5DS-114-v8a-task.bin": "7a8686fda9b3057f5bfed26decb09dc147a14a1741b65f6d5b9a58c5cdcbe143",
    },
    "v8b": {
        "v8b.bin": "cb64d6463cf720c655e62dac4bb2c9ea5a24afb270b1765d83ef0f470cc4a867",
        "5DS-114-v8b-task.bin": "d04dd16cc3051d3cb4d40fb0e914ef899b3bee60c38750c55d5a5ee3a8e57632",
    },
}
# Verify the pinned replay addresses against the two real link products.
INNER = {
    "my_create_init_task": 0x1cc534, "my_bzero32": 0x1cc5f8,
    "my_pre_cstart_func": 0x1cc604, "my_init_task": 0x1cc618,
    "sync_caches": 0x1cc7d8, "v8a_worker": 0x1cc890,
    "boot_pre_init_task": 0x1cc944, "boot_post_init_task": 0x1cc960,
    "_tasks_start": 0x1cca58, "_reloc": 0x1cca80, "_bss_start": 0x1cca80,
    "ml_reserved_mem": 0x1ccc60, "ml_used_mem": 0x1ccc64,
    "v8a_state": 0x1ccc68, "_bss_end": 0x1ccc80,
}
# V8b adds eight bytes before the two hooks. Alignment absorbs the change
# before the pulse table. Both versions use the same worker and state names.
SYMBOLS = {
    "v8a": INNER,
    "v8b": dict(INNER, boot_pre_init_task=0x1cc94c, boot_post_init_task=0x1cc968),
}
OUTER = {"_start": 0x800000, "eos5ds_identity_check": 0x8000ac,
         "cstart": 0x800780, "sync_caches": 0x800f08}


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--v8b", dest="profile", action="store_const", const="v8b", default="v8a")
    return parser.parse_args()


def inputs(out, rom_path, profile):
    rom = rom_path.read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH and
              sum(struct.unpack_from("<65536I", rom, 0xa0000)) & 0xffffffff == 0x3cd7c83b,
              "5DS.114 ROM1 identity")
    v.require(struct.unpack_from("<II", rom, 0x3f4478) == (0xe51ff004, 0x203d),
              "task veneer")
    files = {}
    for name, digest in PINS[profile].items():
        files[name] = (out / name).read_bytes()
        v.require(sha256(files[name]).hexdigest() == digest, name + " digest")
    image = files[f"5DS-114-{profile}-task.bin"]
    v.require(f"Magic Lantern {profile.capitalize()} | EOS 5DS 1.1.4".encode() in image and
              f"{profile}.5DS.114".encode() in image, "V8 package labels")
    return rom, files[f"{profile}.bin"], image


def check_core(s, flat, end, profile):
    v.require(SYMBOLS[profile].items() <= s.items(), "worker symbol layout")
    v.require({k: a for k, a in s.items() if a >= 0xfe000000} == STUBS, "firmware imports")
    v.require(CORE + len(flat) == s["_bss_start"] and end == s["v8a_state"] + 4 and
              (end + 63) & ~63 == s["_bss_end"] < 0x2e0df4, "RAM bounds")
    for section in ("init_funcs", "config_vars", "task_overrides", "module_symbols",
                    "prop_handlers", "ptp_handlers"):
        v.require(s[f"_{section}_start"] == s[f"_{section}_end"], section)
    v.require(struct.unpack_from("<5H", flat, s["_rodata_start"] - CORE) ==
              (150, 150, 450, 450, 150), "five pulse lengths")
    start = s["_tasks_start"]
    name, *fields = struct.unpack_from("<5I", flat, start - CORE)
    v.require(s["_tasks_end"] == start + 20 and CORE <= name and
              flat.startswith(b"ml_init\0", name - CORE) and
              fields == [s["v8a_worker"], 30, 0x4000, s["v8a_state"]], "single task record")


def verify(out, rom_path, profile):
    rom, core, image = inputs(out, rom_path, profile)
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        elf = out / f"{profile}.elf"
        s, flat, end = v.check_elf(elf, CORE, tmp / "inner", arm_exidx=False)
        v.require(flat == core, "core versus ELF")
        absolute = {}
        for line in v.tool("nm", "--defined-only", elf).splitlines():
            addr, kind, name = line.split(maxsplit=2)
            if kind.upper() == "A":
                absolute[name] = int(addr, 16)
        v.require(absolute == STUBS, "unexpected absolute symbols")
        check_core(s, flat, end, profile)
        outer = v.check_elf(out / "loader.elf", v.LOADER, tmp / "outer")
        v.require(OUTER.items() <= outer[0].items(), "loader symbol layout")
        check_package(*outer, image, core)
        v.check_fixups(rom, s, elf, tmp)
    print(f"PASS: {profile.capitalize()} ELFs, one task, eight imports, pulse table, relocation, identity and package")
    name = f"5DS-114-{profile}-task.bin"
    print(name, len(image), PINS[profile][name])


if __name__ == "__main__":
    args = arguments()
    verify(args.out, args.rom, args.profile)
