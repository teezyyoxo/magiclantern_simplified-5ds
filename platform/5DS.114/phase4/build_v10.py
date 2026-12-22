"""Build a staged 5DS.114 application without using the normal build directory."""
from hashlib import sha256
from itertools import groupby
import os
import struct
import zlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import verify
import verify_v10

CAM = Path(__file__).resolve().parents[1]
ROOT = CAM.parents[1]


def shoot():
    """Only accept the reviewed, unfiltered, single-IDAT RGBA reference."""
    png = (CAM / "phase4/menu-preview/shoot.png").read_bytes()
    verify.v.require(sha256(png).hexdigest() ==
                     "a8a60eceafbad4599a0c7f6184318c331fb9d162870125bd28276270a6deb8c4",
                     "unexpected menu preview")
    rows = zlib.decompress(png[41:8521])
    palette, offsets, runs = {}, [0], []
    for y in range(30, 510):
        values = struct.unpack_from("<720I", rows, y * 3841 + 1 + 120 * 4)
        for rgba, group in groupby(values):
            bgra = (rgba & 0xff00ff00) | (rgba & 255) << 16 | (rgba >> 16 & 255)
            i = palette.setdefault(bgra, len(palette))
            verify.v.require(bgra >> 24 == 255 and i < 16, "invalid palette")
            runs.append(sum(1 for _ in group) << 4 | i)
        offsets.append(len(runs))
    data = struct.pack("<16I481H4522H", *palette, *([0] * (16 - len(palette))), *offsets, *runs)
    verify.v.require(sha256(data).hexdigest() == verify_v10.ASSET_HASH, "different Shoot pixels")

    def fields(seq):
        return ",\n".join(", ".join(map(str, seq[i:i+12])) for i in range(0, len(seq), 12))

    return ("#define SHOOT_BYTES 10070u\nstatic const struct image shoot = {\n{" +
            fields(list(palette)) + "},\n{" + fields(offsets) + "},\n{" + fields(runs) + "}\n};\n")


def build(work, bundle, rom, profile=verify_v10):
    tag = profile.TAG
    for name in ("src", "include", "build_tools", "platform/5DS.114"):
        shutil.copytree(ROOT / name, work / name, ignore=shutil.ignore_patterns("build", "__pycache__"))
    for name in ("Makefile.globals", "platform/Makefile"):
        shutil.copyfile(ROOT / name, work / name)
    cam = work / "platform/5DS.114"
    output = cam / "build"
    output.mkdir()
    (output / "v10-shoot.inc").write_text(shoot())
    (output / "version.c").write_text(
        f'const char build_version[] = "{tag}.5DS.114";\n'
        f'const char build_id[] = "{tag.upper()} static Shoot";\n'
        'const char build_date[] = "2026-12-22";\n'
        'const char build_user[] = "5DS.114";\n')
    (output / "version.bin").write_bytes(
        f"\nMagic Lantern {tag.upper()} | EOS 5DS 1.1.4 | static Shoot\n".encode())
    env = dict(os.environ, ROM=str(rom.resolve()), LC_ALL="C", SOURCE_DATE_EPOCH="1797897600")
    command = [os.getenv("GMAKE", "make"), "-j4", "-s", "-f", f"phase4/{tag}.mk",
               "-o", "build/version.c", "-o", "build/version.bin", f"BUILD_DATE={tag}",
               "CONFIG_TCC=n", "CONFIG_MODULES=n", "CONFIG_CONSOLE=y",
               "READELF=" + str(verify.v.TOOLS / "arm-none-eabi-readelf"),
               "prism-phase4-application-check"]
    subprocess.run(command, cwd=cam, check=True, env=env)
    for source, target in profile.OUTPUTS.items():
        shutil.copyfile(output / source, bundle / target)


def main(out, rom, profile=verify_v10):
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        bundle = Path(stage) / "bundle"
        bundle.mkdir()
        with tempfile.TemporaryDirectory() as work:
            build(Path(work), bundle, rom, profile)
        verify_v10.verify(bundle, rom, building=True, profile=profile)
        (bundle / "SHA256SUMS").write_bytes(verify_v10.manifest(bundle, profile).encode())
        if out.is_symlink():
            sys.exit("Refusing symlink destination")
        if out.exists():
            for source in bundle.iterdir():
                target = out / source.name
                if target.is_symlink() or not target.is_file() or target.read_bytes() != source.read_bytes():
                    sys.exit(f"Different output at {target}. Select another output directory.")
        else:
            bundle.rename(out)
        print(f"Verified offline {profile.TAG.upper()} bundle in {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).absolute(), Path(sys.argv[2]))
