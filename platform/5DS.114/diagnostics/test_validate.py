"""Regression checks for corrupted or mismatched review inputs."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import validate as v


class BundleTests(unittest.TestCase):
    v7a = False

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
            v.validate(self.bundle, self.rom, self.tmp, self.v7a)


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


if __name__ == "__main__":
    unittest.main()
