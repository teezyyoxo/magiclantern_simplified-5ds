# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline V17 release checks against local V14 through V17 packages."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import test_dual
from test_v12 import bundle
import verify_v17 as profile
from verify import v

HERE = Path(__file__).resolve().parent
PNG = "7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1"
FILES = {*profile.OUTPUTS.values(), "replay.json", "SHA256SUMS"}


def digests(folder, files=FILES):
    v.require({p.name for p in folder.iterdir()} == files, "bundle contents: " + str(folder))
    return {name: sha256((folder / name).read_bytes()).hexdigest() for name in files}


def check_corruption(out, rom, profile=profile, files=FILES):
    # One damaged file at a time, entirely in a disposable copy.
    # This tests accidental mismatches, not authentication.
    with TemporaryDirectory() as temp:
        copy = Path(temp)
        for name in files:
            shutil.copyfile(out / name, copy / name)
        bundle(copy, rom, profile)
        for name in sorted(files):
            path = copy / name
            original = path.read_bytes()
            bad = bytearray(original)
            if name == "replay.json":
                # Preserve JSON syntax to exercise the pinned digest.
                bad.extend(b" ")
            else:
                bad[len(bad)//2] ^= 1
            path.write_bytes(bad)
            try:
                bundle(copy, rom, profile)
            except ValueError as error:
                reason = name + " digest" if name in profile.PINS else "V12 manifest"
                v.require(str(error) == reason, "wrong rejection for " + name)
            else:
                raise AssertionError("accepted damaged " + name)
            path.write_bytes(original)
            print("PASS: rejected damaged", name)


def startup(out, rom_path):
    rom, core, symbols, loader, image = bundle(out, rom_path, profile)
    for ready in (1, 2, 5, 16, 64, 257, 4096, None):
        for stock in (True, False):
            test_dual.run((rom, core, symbols), loader, image, stock, ready)
        print("PASS: stock and packaged startup, peer ready on read", ready)
    print("LIMIT: absent peer stopped by harness after 16 reads. No firmware timeout claimed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory containing prism-v14 through prism-v17")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path, help="fresh output directory")
    parser.add_argument("--compare", type=Path, action="append", default=[])
    args = parser.parse_args()
    out = args.build / "prism-v17"
    before = digests(out)
    for other in args.compare:
        v.require(other.resolve() != out.resolve() and digests(other) == before,
                  "independent build mismatch")
        print("PASS: eight matching files in", other)
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    check_corruption(out, args.rom)
    startup(out, args.rom)

    def run(name, version, capture=False):
        print("RUN", name, version, "captures" if capture else "replay", flush=True)
        cmd = [sys.executable, "-B", "-u", HERE / (name + ".py"),
               args.build / ("prism-v" + str(version)), args.rom]
        if capture:
            cmd.append(args.captures)
        # Keep the neutral capture background and CPU fixtures isolated.
        subprocess.run(cmd, check=True)

    run("test_v17", 17)
    for version in (14, 15, 16):
        run("test_v" + str(version), version)
    run("test_abort_lifetime", 14)
    run("test_late_replies", 15)
    run("test_media_return", 15)
    run("test_abort_resume", 16, True)
    run("test_v17", 17, True)
    captures = {"v16-" + s + "-control.png" for s in ("media", "timer", "early")}
    captures.update("v17-" + s + ".png" for s in
                    ("shoot", "abort", "waiting", "resumed", "early-timer"))
    v.require({p.name for p in args.captures.iterdir()} == captures, "capture set")
    for name in sorted(captures):
        frame = (args.captures / name).read_bytes()
        v.require(sha256(frame).hexdigest() == PNG, name + " surface changed")
        print("PASS: simulator PNG", name)
    v.require(digests(out) == before, "input package modified")
    print("PASS: V14-V17 offline suite. LIMIT lines identify expected unresolved behavior.")


if __name__ == "__main__":
    main()
