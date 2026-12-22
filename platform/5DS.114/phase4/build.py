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


def build(work, dest, *, profile="phase4"):
    if profile not in ("phase4", "v8a", "v8b"):
        raise ValueError("unknown task profile")
    for name in ("src", "include", "build_tools", "platform/5DS.114"):
        shutil.copytree(ROOT / name, work / name, ignore=shutil.ignore_patterns("build", "__pycache__"))
    for name in ("Makefile.globals", "platform/Makefile"):
        shutil.copyfile(ROOT / name, work / name)

    cam = work / "platform/5DS.114"
    output = cam / "build"
    stem = profile
    worker = profile in ("v8a", "v8b")
    rules = "phase4/v8a.mk" if worker else "phase4/core.mk"
    command = [os.getenv("GMAKE", "make"), "-s", "-f", "Makefile", "-f", rules,
               "CONFIG_TCC=n", "CONFIG_MODULES=n", "CONFIG_CONSOLE=n",
               "READELF=" + str(verify.v.TOOLS / "arm-none-eabi-readelf")]
    if worker:
        command.append(f"V8_PROFILE={profile}")
    subprocess.run(command + [f"build/{stem}.bin"], cwd=cam, check=True)
    shutil.copyfile(output / f"{stem}.bin", output / "magiclantern.bin")
    label = (f"\nMagic Lantern {profile.capitalize()} | EOS 5DS 1.1.4 | single task\n".encode("ascii") if worker else
             b"\nPrism Phase 4 | EOS 5DS 1.1.4 | offline task core\n")
    (output / "version.bin").write_bytes(label)
    subprocess.run(command + ["-o", "build/magiclantern.bin", "-o", "build/version.bin",
                              "build/autoexec.bin"], cwd=cam, check=True)
    for name in (f"{stem}.bin", f"{stem}.elf", f"{stem}.map"):
        shutil.copyfile(output / name, dest / name)
    image = f"5DS-114-{profile}-task.bin" if worker else verify.IMAGE
    for source, target in (("autoexec", "loader.elf"), ("autoexec.bin", image),
                           ("autoexec.map", "loader.map")):
        shutil.copyfile(output / source, dest / target)


def main(out, rom, *, profile="phase4"):
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        bundle = Path(stage) / "bundle"
        bundle.mkdir()
        with tempfile.TemporaryDirectory() as work:
            build(Path(work), bundle, profile=profile)
        if profile == "phase4":
            verify.verify(bundle, rom)
        else:
            import verify_v8a
            verify_v8a.verify(bundle, rom, profile)
        sums = "".join(f"{sha256(f.read_bytes()).hexdigest()}  {f.name}\n"
                       for f in sorted(bundle.iterdir()))
        (bundle / "SHA256SUMS").write_text(sums)
        if out.is_symlink():
            sys.exit("Refusing symlink destination")
        if out.exists():
            for f in bundle.iterdir():
                if not (out / f.name).is_file() or (out / f.name).read_bytes() != f.read_bytes():
                    sys.exit(f"Different output at {out / f.name}. Select another output directory.")
        else:
            bundle.rename(out)
        print(f"Verified offline bundle in {out}")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] not in ("--v8a", "--v8b")):
        sys.exit("usage: build.py OUT ROM [--v8a|--v8b]")
    main(Path(sys.argv[1]).absolute(), Path(sys.argv[2]), profile=sys.argv[3][2:] if len(sys.argv) == 4 else "phase4")
