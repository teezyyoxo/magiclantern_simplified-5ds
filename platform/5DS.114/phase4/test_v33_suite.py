# SPDX-License-Identifier: GPL-2.0-or-later
"""V14 through V33 with 5DS.114 shutdown controller and sender comparisons."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys

from test_v19_suite import HERE, EMPTY_FRAME, PNG, check_package, current, digests, run, v
from test_controller_queue import CASES
from test_controller_sender import PLANS
import test_v24_suite as v24
import test_v27_suite as v27
import test_v32_suite as v32
import verify_v33

# V32 labeled eight controls from V31 separately. They stay in the verified history.
BASE = v32.COMPLETE.difference(*(v32.EXTRA[name] for name in v32.CONTROLS))
HELD = dict(v32.HELD)
for (version, case), detail in v32.HELD.items():
    if version != "v32":
        continue
    if case.startswith("passive-"):
        detail = ("Forced GUI with incomplete startup. ML declined to draw. Separate startup control.",
                  "stage0-current-first")
    elif case.startswith("stock-only-"):
        detail = (detail[0].replace("V32", "V33"), detail[1])
    HELD["v33", case] = detail
for case in CASES:
    HELD["v33", "controller-"+case] = (
        "Tracking unavailable. The GUI passed the event to Canon. Separate startup control.",
        "stage0-current-first")
for case in PLANS:
    for path, reason in (("stock", "Original ROM GUI task"), ("passive", "Passive GUI wrapper")):
        HELD["v33", f"wire-{path}-{case}"] = (
            f"{reason}, {case}. No ML window. Separate tracked comparison.", "wire-tracked-"+case)

DARK = v32.DARK | {case for version, case in HELD if version == "v33"}
COMPLETE = BASE | {"wire-tracked-"+case for case in PLANS}


def check_frames(dest):
    expected = {**dict.fromkeys(COMPLETE, PNG), **dict.fromkeys(DARK, EMPTY_FRAME), **v27.SAMPLES}
    v.require(len(expected) == 268 and {p.name for p in dest.iterdir()} ==
              {f"v33-{case}.png" for case in expected}, "V33 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v33-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in ("test_controller_queue.py", "test_controller_sender.py"):
        run(script, out, rom)
        run(script, out, rom, dest)
    check_frames(dest)
    print("PASS: 29 new controller and sender screenshots verified")


def previous(source, dest):
    # Optional fast path. Copy only verified captures to a new report tree.
    source = source.resolve()
    v.require(source.is_dir() and not dest.exists() and source not in dest.resolve().parents,
              "use a separate prior V32 suite directory")
    images = list(source.rglob("*.png"))
    # The earlier suites omit some legacy captures in the repository.
    names = "\n".join(sorted(p.name for p in images)).encode()
    v.require(len(images) == 1452 and sha256(names).hexdigest() ==
              "62a7ec498f3c0f9deb4a7cfed7f08830c83a2af2187a606df12874b7661e97a0",
              "unexpected V14–V32 history")
    for image in images:
        v.require(image.read_bytes() == (HERE / 'replay' / image.name).read_bytes(), image.name + " changed")
        target = dest / image.relative_to(source)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(image, target)
    v32.reports(dest)
    print("REUSED: 1452 V14–V32 captures matched the historical replay files. No historical rerun.")


def reports(root):
    v32.reports(root / "history")
    check_frames(root / "v33")
    images, rows = v24.observations(root, {f"v{n}" for n in range(24, 34)}, HELD)
    v.require(len(images) == 1720 and len(rows) == 504, "V14–V33 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **454 blank and 50 partial frames among 1,720 captures.**",
             "> V33 adds 268 captures. Its 67 blank and five partial frames require review.",
             "> 21 waited for the first reply, 11 suppressed the menu and one restored the background.",
             "> 34 had no ML window after incomplete startup or in stock controller comparisons.",
             "> Five partial frames show work in progress. Every anomaly has a rendered comparison.",
             "> An unexpected blank fails verification. Pixels cannot establish callback ownership.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 454 blank and 50 partial observations in", root / "README.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory with prism-v14 through prism-v33")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--compare", type=Path, action="append", default=[])
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 8))
    parser.add_argument("--history", type=Path, help="verify and reuse previous V32 suite captures")
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out, files, before = check_package(args.build, args.rom, verify_v33, "v32", compare=args.compare)
    history = args.captures / "history"
    if args.history:
        previous(args.history, history)
    else:
        subprocess.run([sys.executable, "-B", "-u", HERE / "test_v32_suite.py",
                        args.build, args.rom, history, "--jobs", str(args.jobs)], check=True)
    dest = args.captures / "v33"
    current(out, args.rom, dest, "v33", v32.DARK, BASE, v27.SAMPLES)
    followups(out, args.rom, dest)
    v.require(digests(out, files) == before, "V33 package modified")
    reports(args.captures)
    print("PASS: V33 offline suite. Review LIMIT and CONTROL lines before interpreting results.")


if __name__ == "__main__":
    main()
