"""Regression checks for corrupted or mismatched review inputs."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import validate as v


class ValidatorTests(unittest.TestCase):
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
            v.validate(self.bundle, self.rom, self.tmp)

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


if __name__ == "__main__":
    unittest.main()
