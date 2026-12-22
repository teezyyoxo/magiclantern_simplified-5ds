"""Build a staged 5DS.114 application without using the normal build directory."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import verify
import verify_v9

CAM = Path(__file__).resolve().parents[1]
ROOT = CAM.parents[1]


def build(work, bundle, rom):
    for name in ("src", "include", "build_tools", "platform/5DS.114"):
        shutil.copytree(ROOT / name, work / name, ignore=shutil.ignore_patterns("build", "__pycache__"))
    for name in ("Makefile.globals", "platform/Makefile"):
        shutil.copyfile(ROOT / name, work / name)
    cam = work / "platform/5DS.114"
    output = cam / "build"
    output.mkdir()
    (output / "version.c").write_text(
        'const char build_version[] = "v9.5DS.114";\n'
        'const char build_id[] = "V9 staged application";\n'
        'const char build_date[] = "2026-12-22";\n'
        'const char build_user[] = "5DS.114";\n')
    (output / "version.bin").write_bytes(b"\nMagic Lantern V9 | EOS 5DS 1.1.4 | staged application\n")
    env = dict(os.environ, ROM=str(rom.resolve()), LC_ALL="C", SOURCE_DATE_EPOCH="1797897600")
    command = [os.getenv("GMAKE", "make"), "-j4", "-s", "-f", "phase4/v9.mk",
               "-o", "build/version.c", "-o", "build/version.bin", "BUILD_DATE=v9",
               "CONFIG_TCC=n", "CONFIG_MODULES=n", "CONFIG_CONSOLE=y",
               "READELF=" + str(verify.v.TOOLS / "arm-none-eabi-readelf"),
               "prism-phase4-application-check"]
    subprocess.run(command, cwd=cam, check=True, env=env)
    for source, target in verify_v9.OUTPUTS.items():
        shutil.copyfile(output / source, bundle / target)


def main(out, rom):
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        bundle = Path(stage) / "bundle"
        bundle.mkdir()
        with tempfile.TemporaryDirectory() as work:
            build(Path(work), bundle, rom)
        verify_v9.verify(bundle, rom, building=True)
        (bundle / "SHA256SUMS").write_bytes(verify_v9.manifest(bundle).encode())
        if out.is_symlink():
            sys.exit("Refusing symlink destination")
        if out.exists():
            for source in bundle.iterdir():
                target = out / source.name
                if target.is_symlink() or not target.is_file() or target.read_bytes() != source.read_bytes():
                    sys.exit(f"Different output at {target}. Select another output directory.")
        else:
            bundle.rename(out)
        print(f"Verified offline V9 bundle in {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).absolute(), Path(sys.argv[2]))
