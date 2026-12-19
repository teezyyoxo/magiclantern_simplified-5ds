"""Regression checks for corrupted or mismatched review inputs."""
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

import validate as v


class BundleTests(unittest.TestCase):
    v7a = False
    v7b = False

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)
        self.bundle = self.tmp / "bundle"
        shutil.copytree(Path(os.environ.get("OUT", v.KIT / "review-v6")), self.bundle)
        self.rom = Path(os.environ.get("ROM", Path.home() /
                        "GitHub/teezyyoxo/prism/research/5ds/roms/1.1.4/ROM1.BIN"))

    def corrupt(self, name, offset):
        path = self.bundle / name
        data = bytearray(path.read_bytes())
        data[offset] ^= 1
        path.write_bytes(data)

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            v.validate(self.bundle, self.rom, self.tmp, self.v7a, self.v7b)


class ValidatorTests(BundleTests):
    def test_wrong_checksum_word(self):
        self.corrupt("prism-v6a-xor.bin", -1)
        self.reject("XOR checksum")

    def test_xor_neutral_edit_to_packaged_code(self):
        self.corrupt("prism-v6a-xor.bin", 4)
        self.corrupt("prism-v6a-xor.bin", 8)
        self.reject("differs from ELF")

    def test_other_inner_payload(self):
        self.corrupt("prism-core.bin", 8)
        self.reject("payload identity")

    def test_wrong_elf_entry_mode(self):
        self.corrupt("v6a-xor.elf", 24)
        self.reject("entry or program headers")

    def test_truncated_rom(self):
        self.rom = self.tmp / "fixture"
        self.rom.write_bytes(bytes(128))
        self.reject("ROM1 identity")

    def test_blx_uses_word_aligned_pc(self):
        self.assertEqual(v.decode_thumb(bytes.fromhex("00f000e8"), 0, 0x102), ("blx", 0x104))


class V7Tests(BundleTests):
    v7a = True

    def test_inner_marker(self):
        symbols, payload, _ = v.check_elf(self.bundle / "prism-v7a-core.elf", v.CORE, self.tmp / "raw")
        v.check_inner(symbols, payload)
        for offset in (0, 4, 8, 0x20, 0x3c, 0x74, 0xac, 0xb0, 0xb4):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "inner"):
                changed = bytearray(payload)
                changed[offset] ^= 1
                v.check_inner(symbols, changed)
        symbols["prism_inner_entry"] += 4
        with self.assertRaisesRegex(ValueError, "marker location"):
            v.check_inner(symbols, payload)

    def test_arm_transfer(self):
        symbols, image, _ = v.check_elf(self.bundle / "v7a-entry.elf", v.LOADER, self.tmp / "raw")
        start = symbols["prism_transfer"] - v.LOADER
        v.check_transfer(image, start)
        for offset in (start, start + 4, start + 8 + (v.word(image, start) & 0xfff)):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "handoff"):
                changed = bytearray(image)
                changed[offset] ^= 1
                v.check_transfer(changed, start)

    def test_thumb_entry_rejected(self):
        self.corrupt("prism-v7a-core.elf", 24)
        self.reject("entry or program headers")

    def test_changed_inner_image(self):
        self.corrupt("prism-v7a-core.bin", 0)
        self.reject("payload identity")

    def test_corrupt_checksum(self):
        self.corrupt("prism-v7a-entry.bin", -1)
        self.reject("XOR checksum")

    def test_xor_neutral_inner_change(self):
        for offset in (0x100, 0x104):
            self.corrupt("prism-v7a-entry.bin", offset)
        self.reject("differs from ELF")


class V7bTests(unittest.TestCase):
    """Synthetic ARM fixtures. No toolchain, proprietary input or card required."""
    def setUp(self):
        self.c = {"_start": v.CORE, "copy_and_restart": v.CORE + 16,
                  "_bss_start": v.CORE + 320, "_bss_end": v.CORE + 832,
                  "prism_restart_entry": v.CORE + 16, "prism_restart_entry_end": v.CORE + 252}
        # B +8 from PC, marker, synthetic LDR literal for the BSS setup.
        self.data = bytearray(struct.pack("<4I", 0xea000002, 0, 0, 0) +
                              v.marker_bytes(True) + struct.pack("<III", 0xe59f3000, 0, self.c["_bss_start"]))

    def test_layout(self):
        v.check_restart(self.c, self.data)
        for name in ("_start", "copy_and_restart", "prism_restart_entry", "prism_restart_entry_end"):
            with self.subTest(symbol=name), self.assertRaises(ValueError):
                v.check_restart(dict(self.c, **{name: self.c[name] + 4}), self.data)
        with self.assertRaisesRegex(ValueError, "location"):
            v.check_restart(dict(self.c, copy_and_restart=v.CORE + 17), self.data)

    def test_branch_and_continuation(self):
        for offset, instruction in [(0, 0xeb000002), (0, 0xea000003), (0, 0x1a000002),
                                    (252, 0xeafffffe), (252, 0xe12fff1e),
                                    (252, 0xe59ff000), (260, 0xdeadbeef)]:
            with self.subTest(op=instruction), self.assertRaises(ValueError):
                data = self.data.copy()
                struct.pack_into("<I", data, offset, instruction)
                v.check_restart(self.c, data)

    def test_every_instruction(self):
        for offset in range(16, 252, 4):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "preservation"):
                data = self.data.copy()
                data[offset] ^= 1
                v.check_restart(self.c, data)

    def test_sequence(self):
        # Verify the count literals and levels independently of marker_bytes.
        marker = self.data[16:252]
        self.assertEqual([v.word(marker, off) for off in range(32, 216, 28)],
                         [0xe3a02402, 0xe3a02502, 0xe3a02502, 0xe3a02506,
                          0xe3a02502, 0xe3a02502, 0xe3a02502])
        self.assertEqual([v.word(marker, off) for off in range(16, 216, 28)],
                         [0xe3002003, 0xe3002002] * 4)
        struct.pack_into("<I", self.data, 16 + 60, 0xe3a02506)
        with self.assertRaisesRegex(ValueError, "pulse"):
            v.check_restart(self.c, self.data)

    def test_other_probe(self):
        with self.assertRaisesRegex(ValueError, "V7a"):
            v.check_restart(dict(self.c, prism_inner_entry=v.CORE), self.data)
        with self.assertRaisesRegex(ValueError, "V7a"):
            v.check_restart(self.c, self.data + v.marker_bytes(False))
        with self.assertRaisesRegex(ValueError, "preservation"):
            v.check_restart(self.c, self.data + v.marker_bytes(True))

    def test_restart_bss_layout(self):
        start = self.c["_bss_start"]
        c = dict(self.c, ml_reserved_mem=start, _reloc=start + 4,
                 ml_used_mem=start + 0x1e4, prism_boot_stage=start + 0x1e8)
        end = start + 0x1ec
        v.check_layout(c, 320, end, True)
        for name in ("_bss_start", "_bss_end", "ml_reserved_mem", "_reloc",
                     "ml_used_mem", "prism_boot_stage"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                v.check_layout(dict(c, **{name: c[name] - 4}), 320, end, True)
        with self.assertRaises(ValueError):
            v.check_layout(c, 320, end, False)

    def test_review_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "SHA256SUMS"
            path.write_text("0" * 64 + "  prism-v7b-restart.bin\n")
            with self.assertRaisesRegex(ValueError, "manifest"):
                v.check_manifest(path.parent, self.data, self.data)


class V7bBundleTests(BundleTests):
    v7b = True

    def test_linked_probe(self):
        s, raw, _ = v.check_elf(self.bundle / "prism-v7b-core.elf", v.CORE, self.tmp / "core")
        v.check_restart(s, raw)
        for pc in (v.CORE, s["copy_and_restart"], s["prism_restart_entry_end"] - 4):
            data = bytearray(raw)
            data[pc - v.CORE] ^= 1
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                v.check_restart(s, data)

    def test_thumb_entry(self):
        self.corrupt("prism-v7b-core.elf", 24)
        self.reject("entry or program headers")

    def test_payload(self):
        self.corrupt("prism-v7b-core.bin", 0)
        self.reject("payload identity")

    def test_checksum(self):
        self.corrupt("prism-v7b-restart.bin", -1)
        self.reject("XOR checksum")

    def test_xor_neutral(self):
        for offset in (4, 8):
            self.corrupt("prism-v7b-restart.bin", offset)
        self.reject("differs from ELF")

    def test_manifest(self):
        self.corrupt("SHA256SUMS", 0)
        self.reject("manifest mismatch")

    def test_changed_loader_and_receipt(self):
        # A coordinated XOR-neutral edit to the ELF, image and local digest
        # must still fail against the independently reviewed package.
        elf = self.bundle / "v7b-restart.elf"
        image = self.bundle / "prism-v7b-restart.bin"
        phoff = v.word(elf.read_bytes(), 28)
        load = v.word(elf.read_bytes(), phoff + 4)
        for offset in (0xbc, 0xc0):
            self.corrupt(elf.name, load + offset)
            self.corrupt(image.name, offset)
        manifest = self.bundle / "SHA256SUMS"
        manifest.write_text(manifest.read_text().replace(
            v.REVIEW_HASHES[v.V7B], v.sha256(image.read_bytes()).hexdigest()))
        self.reject("reviewed candidate digest")


if __name__ == "__main__":
    unittest.main()
