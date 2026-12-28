# SPDX-License-Identifier: GPL-2.0-or-later
"""V14 through V32 with stock manager startup, shutdown and V31 controls."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys

from test_v19_suite import HERE, EMPTY_FRAME, PNG, check_package, current, digests, run, v
from test_manager_passive import CASES
from test_owned_post import OUTCOMES
import test_v24_suite as v24
import test_v27_suite as v27
import test_v31_suite as v31
import verify_v32

CONTROLS = {"test_manager_failure.py", "test_manager_prior.py"}
POWER = (*OUTCOMES, "abort", "abort-lost")
BASE = (v31.COMPLETE - v31.EXTRA[v31.CONTROL]) | {"stage0-current-first", "stage0-current-last"}
EXTRA = {
    "test_manager_failure.py": {"stage0-prior-first", "stage0-prior-last"},
    "test_manager_completion.py": {f"completion-{kind}-{where}" for kind in (0, 14)
                                   for where in ("first", "last")},
    "test_manager_power.py": {"power-"+case for case in POWER},
    "test_manager_prior.py": {"unguarded-"+case for case in CASES},
    "test_manager_passive.py": {"passive-"+case for case in CASES},
    "test_manager_stock.py": {"stock-only-"+case for case in (*POWER, "replacement")},
}
HELD = dict(v31.HELD)
for (version, case), detail in v31.HELD.items():
    if version == "v31":
        HELD["v32", case] = detail
for case in CASES:
    HELD["v32", "passive-"+case] = (
        f"Forced GUI after {case}. ML declined to draw. Separate V31 comparison.", "unguarded-"+case)
for case in (*POWER, "replacement"):
    HELD["v32", "stock-only-"+case] = (
        f"Stock subscriber, {case}. ML rejected the missing mask. Separate V32 control.",
        "power-"+case if case in POWER else "stage0-current-first")
DARK = v31.DARK | {case for version, case in HELD if version == "v32"}
COMPLETE = BASE.union(*EXTRA.values()) - DARK


def check_frames(dest):
    expected = {**dict.fromkeys(COMPLETE, PNG), **dict.fromkeys(DARK, EMPTY_FRAME), **v27.SAMPLES}
    v.require(len(expected) == 247 and {p.name for p in dest.iterdir()} ==
              {f"v32-{case}.png" for case in expected}, "V32 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v32-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in EXTRA:
        package = out.parent / "prism-v31" if script in CONTROLS else out
        run(script, package, rom)
        run(script, package, rom, dest)
    check_frames(dest)
    print("PASS: 31 new manager and comparison screenshots verified")


def previous(source, dest):
    # Optional fast path. Copy only verified captures to a new report tree.
    source = source.resolve()
    v.require(source.is_dir() and not dest.exists() and source not in dest.resolve().parents,
              "use a separate prior V31 suite directory")
    images = list(source.rglob("*.png"))
    # The earlier suites omit some legacy captures in the repository.
    names = "\n".join(sorted(p.name for p in images)).encode()
    v.require(len(images) == 1205 and sha256(names).hexdigest() ==
              "a822151d73520abcae0cd8b4c6654a82fbea2043be93897accfd73f81ab11085",
              "unexpected V14–V31 history")
    for image in images:
        v.require(image.read_bytes() == (HERE / 'replay' / image.name).read_bytes(), image.name + " changed")
        target = dest / image.relative_to(source)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(image, target)
    v31.reports(dest)
    print("REUSED: 1205 V14–V31 captures matched the historical replay files. No historical rerun.")


def reports(root):
    v31.reports(root / "history")
    check_frames(root / "v32")
    images, rows = v24.observations(root, {f"v{n}" for n in range(24, 33)}, HELD)
    v.require(len(images) == 1452 and len(rows) == 432, "V14–V32 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **387 blank and 45 partial frames among 1,452 captures.**",
             "> 255 stopped before the first display reply. 110 reached readiness with the menu blocked.",
             "> Nine show the restored dark background. Thirteen show V32 declining to draw.",
             "> Forty-five partial frames show work in progress.",
             "> Each blank or partial capture has a rendered comparison below.",
             "> An unexpected blank fails verification. A completed frame cannot prove LCD output.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 387 blank and 45 partial observations in", root / "README.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory with prism-v14 through prism-v32")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--compare", type=Path, action="append", default=[])
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 8))
    parser.add_argument("--history", type=Path, help="verify and reuse previous V31 suite captures")
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out, files, before = check_package(args.build, args.rom, verify_v32, "v31",
                                       v31.verify_v31.PINS["v31.bin"], args.compare)
    history = args.captures / "history"
    if args.history:
        previous(args.history, history)
    else:
        subprocess.run([sys.executable, "-B", "-u", HERE / "test_v31_suite.py",
                        args.build, args.rom, history, "--jobs", str(args.jobs)], check=True)
    dest = args.captures / "v32"
    current(out, args.rom, dest, "v32", v31.DARK, BASE, v27.SAMPLES)
    followups(out, args.rom, dest)
    v.require(digests(out, files) == before, "V32 package modified")
    reports(args.captures)
    print("PASS: V32 offline suite. Review LIMIT and CONTROL lines before interpreting results.")


if __name__ == "__main__":
    main()
