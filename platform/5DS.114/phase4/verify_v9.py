"""Verify the staged V9 application, its package and its split-host symbol record."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile

from check_application import REPLAY, check_core, check_package
from verify import CORE, v

PACKAGE = "5DS-114-v9-application.bin"
OUTPUTS = {
    "magiclantern.bin": "v9.bin", "magiclantern": "v9.elf", "location.map": "v9.map",
    "autoexec.bin": PACKAGE, "autoexec": "loader.elf", "autoexec.map": "loader.map",
}

PINS = {
    "v9.bin": "a26097f0b0b8a1ce0afc8a931bbdcf6ed280e660f40d13f27c2294437b109b80",
    PACKAGE: "5c037d6bbcf22ecbc7bbf186a73c55b17d3e99d93d47f1b85f1c0edb49a2b5d8",
}
EXTRA = ("v9_pre_init", "v9_post_init", "v9_report", "v9_worker", "boot_pre_init_task",
         "boot_post_init_task", "eos5ds_startup_admitted", "_text_end")
RECORD = "replay.json"
RECORD_HASH = "eeb2cb442138bb5fed2c17329e05262ef7966cb393ff1f4b68df0f69157b5946"


def inputs(out, rom_path):
    rom = rom_path.read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH and
              sum(struct.unpack_from("<65536I", rom, 0xa0000)) & 0xffffffff == 0x3cd7c83b,
              "5DS.114 ROM1 identity")
    v.require(struct.unpack_from("<III", rom, 0xee388) == (CORE, 0x1149f4, 0x2e0df4)
              and rom[0xee322:0xee326] == bytes.fromhex("4ff43a10"), "stock cstart bounds")
    files = {}
    for name, digest in PINS.items():
        data = (out / name).read_bytes()
        v.require(sha256(data).hexdigest() == digest, name + " digest")
        files[name] = data
    return rom, files["v9.bin"], files[PACKAGE]


def manifest(out):
    names = sorted([*OUTPUTS.values(), RECORD])
    return "".join(f"{sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in names)


def verify(out, rom_path, *, building=False):
    rom, core, image = inputs(out, rom_path)
    v.require(b"Magic Lantern V9 | EOS 5DS 1.1.4 | staged application" in image and
              b"v9.5DS.114" in core, "V9 labels")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        elf = out / "v9.elf"
        s, flat, end = v.check_elf(elf, CORE, tmp / "inner", arm_exidx=True)
        v.require(flat == core, "application versus ELF")
        check_core(s, flat, end)
        outer = v.check_elf(out / "loader.elf", v.LOADER, tmp / "outer")
        check_package(*outer, image, core)
        # Inspect the actual literals reached by the two BLX instructions.
        p = s["my_init_task"] - CORE
        v.require(v.word(core, p + 0x2c) == 0xe12fff33 and
                  v.word(core, p + 0x88) == 0xe12fff34 and
                  v.word(core, p + 0x94) == 0xe12fff33 and
                  v.word(core, p + 0xac) == s["v9_pre_init"] and
                  v.word(core, p + 0xb8) == 0xfe0ee525 and
                  v.word(core, p + 0xbc) == s["v9_post_init"] and
                  s["_bss_start"] <= s["v9_report"] <= s["_bss_end"] - 48 and
                  len({s[k] for k in EXTRA[:2] + EXTRA[4:6]}) == 4,
                  "staged entry or report bounds")
        record = {"sha256": sha256(core).hexdigest(), "symbols": {k: s[k] for k in REPLAY + EXTRA}}
        record["loader"] = {k: outer[0][k] for k in
                            ("_start", "eos5ds_identity_check", "cstart", "sync_caches")}
        record["loader"]["sha256"] = sha256(image).hexdigest()
        data = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
        v.require(sha256(data).hexdigest() == RECORD_HASH, "V9 symbol record digest")
        if building:
            (out / RECORD).write_bytes(data)
        else:
            v.require((out / RECORD).read_bytes() == data, "replay versus ELF")
            v.require((out / "SHA256SUMS").read_bytes() == manifest(out).encode(), "manifest")
        v.check_fixups(rom, s, elf, tmp)
    print("PASS: V9 staged entry, ordinary ML registry, loader and relocation")
    print(PACKAGE, len(image), PINS[PACKAGE])


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
