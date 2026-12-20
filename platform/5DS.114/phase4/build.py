"""Build in an isolated temporary tree and publish only verified offline outputs."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import verify

CAM = Path(__file__).resolve().parents[1]
ROOT = CAM.parents[1]


def build(work, dest):
    for name in ("src", "include", "build_tools", "platform/5DS.114"):
        shutil.copytree(ROOT / name, work / name, ignore=shutil.ignore_patterns("build", "__pycache__"))
    for name in ("Makefile.globals", "platform/Makefile"):
        shutil.copyfile(ROOT / name, work / name)

    cam = work / "platform/5DS.114"
    output = cam / "build"
    command = [os.getenv("GMAKE", "make"), "-s", "-f", "Makefile", "-f", "phase4/core.mk",
               "CONFIG_TCC=n", "CONFIG_MODULES=n", "CONFIG_CONSOLE=n",
               "READELF=" + str(verify.v.TOOLS / "arm-none-eabi-readelf")]
    subprocess.run(command + ["build/phase4.bin"], cwd=cam, check=True)
    shutil.copyfile(output / "phase4.bin", output / "magiclantern.bin")
    (output / "version.bin").write_bytes(b"\nPrism Phase 4 | EOS 5DS 1.1.4 | offline task core\n")
    subprocess.run(command + ["-o", "build/magiclantern.bin", "-o", "build/version.bin",
                              "build/autoexec.bin"], cwd=cam, check=True)
    for name in ("phase4.bin", "phase4.elf", "phase4.map"):
        shutil.copyfile(output / name, dest / name)
    for source, target in (("autoexec", "loader.elf"), ("autoexec.bin", verify.IMAGE),
                           ("autoexec.map", "loader.map")):
        shutil.copyfile(output / source, dest / target)


def main(out, rom):
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        bundle = Path(stage) / "bundle"
        bundle.mkdir()
        with tempfile.TemporaryDirectory() as work:
            build(Path(work), bundle)
        verify.verify(bundle, rom)
        sums = "".join(f"{sha256(f.read_bytes()).hexdigest()}  {f.name}\n"
                       for f in sorted(bundle.iterdir()))
        (bundle / "SHA256SUMS").write_text(sums)
        if out.is_symlink():
            sys.exit("Refusing symlink destination")
        if out.exists():
            for f in bundle.iterdir():
                if not (out / f.name).is_file() or (out / f.name).read_bytes() != f.read_bytes():
                    sys.exit(f"Different output at {out / f.name}. Select another PRISM_PHASE4_OUT.")
        else:
            bundle.rename(out)
        print(f"Verified offline bundle in {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).absolute(), Path(sys.argv[2]))
