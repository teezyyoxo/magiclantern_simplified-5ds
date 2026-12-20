"""Validate the linked 5DS.114 task bundle and replay startup relocation offline."""
from functools import reduce
from hashlib import sha256
import operator
from pathlib import Path
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "diagnostics"))
import validate as v

CORE = v.CORE
IMAGE = "prism-phase4-offline.bin"
PINS = {
    "phase4.bin": "f6dc6009758a58da2076f5d3fd2f9d3636a7c28e79d88ad3714611aec2699bc0",
    IMAGE: "a2bfe0d7f6e57a3b2a0929bde5ede7c6c185814a1fe969cc733f6cb3ace2daf6",
}
# Replay uses only these addresses and the two pinned binaries. Cross-check
# all addresses against the linked ELF when building or revalidating.
SYMBOLS = {
    "my_create_init_task": 0x1cc534,
    "my_init_task": 0x1cc618, "prism_init": 0x1cc890, "disp_set_pixel": 0x1cc958,
    "fontImg": 0x1cccc0, "ml_reserved_mem": 0x1cd2a0, "ml_used_mem": 0x1cd2a4,
    "prism_screen": 0x1cd2a8, "prism_mode": 0x1cd7e8, "prism_ready": 0x1cd7ec,
    "prism_task_result": 0x1cd7f0, "_bss_end": 0x1cd800,
}
STUBS = {
    "firmware_entry": v.FW, "pre_cstart_func": 0xfe0ee2dd, "cstart": 0xfe0ee2fd,
    "init_task": 0xfe0ee525, "create_init_task": 0xfe3f3fc8,
    "task_create": 0xfe3f4478, "msleep": 0xfe3f4500, "bzero32": 0xfe3f4518,
}


def pinned(out):
    data = {}
    for name, digest in PINS.items():
        data[name] = (out / name).read_bytes()
        v.require(sha256(data[name]).hexdigest() == digest, name + " digest")
    return data


def check_core(c, flat, end):
    v.require(SYMBOLS.items() <= c.items(), "task symbol layout")
    v.require({k: a for k, a in c.items() if a >= 0xfe000000} == STUBS, "firmware imports")
    v.require(CORE + len(flat) == c["_bss_start"] == c["_reloc"] and
              c["_reloc"] + 0x1e0 == c["ml_reserved_mem"] and
              end == c["prism_task_result"] + 4 and
              (end + 63) & ~63 == c["_bss_end"] < 0x2e0df4, "RAM bounds")
    for section in ("task_overrides", "config_vars", "module_symbols", "prop_handlers", "ptp_handlers"):
        v.require(c[f"_{section}_start"] == c[f"_{section}_end"], section)
    for section, label, fields in (
            ("tasks", b"ml_init\0", (c["prism_init"], 30, 0x4000, c["prism_screen"])),
            ("init_funcs", b"prism_header\0", (c["draw_header"], 0, 0, 0))):
        start = c[f"_{section}_start"]
        v.require(c[f"_{section}_end"] == start + 20, section + " count")
        name, *values = struct.unpack_from("<5I", flat, start - CORE)
        v.require(CORE <= name and flat.startswith(label, name - CORE) and
                  tuple(values) == fields, section + " descriptor")


def check_package(s, raw, end, image, payload):
    v.require(len(image) == len(raw) == end - v.LOADER == 7008 and
              s["autoexec_bin_footer"] == end - 8 and
              raw[-8:] == struct.pack("<II", 0xe12fff13, 0xcccccccc), "loader bounds/footer")
    v.require(raw[:-4] == image[:-4], "loader versus ELF")
    v.require(reduce(operator.xor, (w for w, in struct.iter_unpack("<I", image))) == 0, "XOR")
    v.require(s["blob_end"] == s["cstart"] and
              image[s["blob_start"]-v.LOADER:s["blob_end"]-v.LOADER] == payload, "embedded core")
    v.check_transfer(image, 0xf84)


def verify(out, rom_path):
    rom = rom_path.read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH, "5DS.114 ROM1 identity")
    v.require(sum(struct.unpack_from("<65536I", rom, 0xa0000)) & 0xffffffff == 0x3cd7c83b,
              "firmware signature")
    v.require(struct.unpack_from("<II", rom, 0x3f4478) == (0xe51ff004, 0x203d), "task veneer")
    files = pinned(out)
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        elf = out / "phase4.elf"
        c, flat, end = v.check_elf(elf, CORE, tmp / "inner.raw")
        v.require(flat == files["phase4.bin"], "core versus ELF")
        imports = {}
        for line in v.tool("nm", "--defined-only", elf).splitlines():
            address, kind, name = line.split(maxsplit=2)
            if kind.upper() == "A":
                imports[name] = int(address, 16)
        v.require(imports == STUBS, "unexpected absolute symbols")
        check_core(c, flat, end)
        outer = v.check_elf(out / "loader.elf", v.LOADER, tmp / "outer.raw")
        check_package(*outer, files[IMAGE], flat)
        v.check_fixups(rom, c, elf, tmp)
    print("5DS.114 offline core, wrapper and four relocated branches verified")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
