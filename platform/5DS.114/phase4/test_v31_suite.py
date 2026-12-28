# SPDX-License-Identifier: GPL-2.0-or-later
"""V14 through V31 with startup ordering and separate V30 GUI controls."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys

from test_v19_suite import HERE, EMPTY_FRAME, PNG, check_package, current, digests, run, v
from test_gui_delivery import CASES
from test_gui_slots import CASES as SLOTS
from test_startup_order import POINTS
import test_v24_suite as v24
import test_v27_suite as v27
import test_v30_suite as v30
import verify_v31

CONTROL = "test_gui_order_control.py"
HELD = {**v30.HELD, **{("v31", case): desc for (_, case), desc in v30.HELD.items()}}
BASE = v30.COMPLETE - v30.EXTRA[v30.CONTROL]
POINT = ("before", "during")
EXTRA = {
    CONTROL: {"original-"+case for case in CASES if case != "duplicate-current"},
    "test_gui_delivery.py": {"delivery-"+case for case in CASES},
    "test_gui_kernel.py": {"kernel-fifo", "kernel-reverse"},
    "test_gui_poll.py": {"poll-"+case for case in CASES},
    "test_startup_order.py": {f"ordering-{at}-{when}" for at in POINTS for when in POINT},
    "test_startup_factory.py": {f"factory-{at}-{when}" for at in ("first", "last") for when in POINT},
    "test_gui_slots.py": {"slot-"+case for case in SLOTS},
}
DARK = v30.DARK
COMPLETE = BASE.union(*EXTRA.values())


def check_frames(dest):
    expected = {**dict.fromkeys(COMPLETE, PNG), **dict.fromkeys(DARK, EMPTY_FRAME), **v27.SAMPLES}
    v.require(len(expected) == 219 and {p.name for p in dest.iterdir()} ==
              {f"v31-{case}.png" for case in expected}, "V31 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v31-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in EXTRA:
        package = out.parent / "prism-v30" if script == CONTROL else out
        run(script, package, rom)
        run(script, package, rom, dest)
    check_frames(dest)
    print("PASS: 36 new startup, delivery and comparison screenshots verified")


def previous(source, dest):
    # Optional fast path. Copy only verified captures to a new report tree.
    source = source.resolve()
    v.require(source.is_dir() and not dest.exists() and source not in dest.resolve().parents,
              "use a separate prior V30 suite directory")
    images = list(source.rglob("*.png"))
    # The repository also contains ten captures outside the historical suite.
    names = "\n".join(sorted(p.name for p in images)).encode()
    v.require(len(images) == 986 and sha256(names).hexdigest() ==
              "ffa8dfbd91816742f895a1fc73bb6a0c40215ae386c95e196674ea7cfeeb02c5",
              "unexpected V14–V30 history")
    for image in images:
        v.require(image.read_bytes() == (HERE / 'replay' / image.name).read_bytes(), image.name + " changed")
        target = dest / image.relative_to(source)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(image, target)
    v30.reports(dest)
    print("REUSED: 986 V14–V30 captures matched the historical replay files. No historical rerun.")


def reports(root):
    v30.reports(root / "history")
    check_frames(root / "v31")
    images, rows = v24.observations(root, {f"v{n}" for n in range(24, 32)}, HELD)
    v.require(len(images) == 1205 and len(rows) == 381, "V14–V31 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **341 blank and 40 partial frames among 1,205 captures.**",
             "> 234 stopped before the first display reply. 99 reached readiness with the menu blocked.",
             "> Eight show the restored dark background. Forty show work in progress.",
             "> Each blank or partial capture has a rendered comparison below.",
             "> An unexpected blank fails verification. A completed frame cannot prove LCD output.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 341 blank and 40 partial observations in", root / "README.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory with prism-v14 through prism-v31")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--compare", type=Path, action="append", default=[])
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 8))
    parser.add_argument("--history", type=Path, help="verify and reuse previous V30 suite captures")
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out, files, before = check_package(args.build, args.rom, verify_v31, "v30",
                                       v30.verify_v30.PINS["v30.bin"], args.compare)
    history = args.captures / "history"
    if args.history:
        previous(args.history, history)
    else:
        subprocess.run([sys.executable, "-B", "-u", HERE / "test_v30_suite.py",
                        args.build, args.rom, history, "--jobs", str(args.jobs)], check=True)
    dest = args.captures / "v31"
    current(out, args.rom, dest, "v31", DARK, BASE, v27.SAMPLES)
    followups(out, args.rom, dest)
    v.require(digests(out, files) == before, "V31 package modified")
    reports(args.captures)
    print("PASS: V31 offline suite. Review LIMIT and CONTROL lines before interpreting results.")


if __name__ == "__main__":
    main()
