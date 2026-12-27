# SPDX-License-Identifier: GPL-2.0-or-later
"""V14 through V29 offline replay, including the V28 comparison for callback ownership."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from test_v19_suite import HERE, EMPTY_FRAME, PNG, check_package, current, digests, run, v
import test_v24_suite as v24
import test_v27_suite as v27
import test_v28_suite as v28
import verify_v29

CONTROL = "test_ownership_control.py"
OWNED = {
    CONTROL: {"control-gui", "control-controller"},
    "test_ownership.py": {f"owner-{order}-{owner}"
                          for order in ("queued", "controller", "both", "reverse")
                          for owner in ("reuse", "fresh")},
    "test_owned_post.py": {f"post-{order}-{end}" for order in ("normal", "reverse")
                          for end in ("silent", "busy", "execute", "lost")},
    "test_owner_limits.py": {"limit-"+case for case in
                            ("late", "incomplete", "cancel", "duplicate", "missing", "full", "overflow")},
    "test_bound_abort.py": {"bound-abort-done", "bound-abort-lost"},
    "test_owned_wait.py": {"wait-owner-queued", "wait-owner-controller"},
}
COMPLETE = v28.COMPLETE.union(*OWNED.values())


def check_frames(dest):
    expected = {**dict.fromkeys(COMPLETE, PNG), **dict.fromkeys(v27.DARK, EMPTY_FRAME), **v27.SAMPLES}
    v.require(len(expected) == 152 and {p.name for p in dest.iterdir()} ==
              {f"v29-{case}.png" for case in expected}, "V29 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v29-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in OWNED:
        package = out.parent / "prism-v28" if script == CONTROL else out
        run(script, package, rom)
        run(script, package, rom, dest)
    check_frames(dest)
    print("PASS: 29 ownership and comparison screenshots verified")


def reports(root):
    v28.reports(root / "history")
    check_frames(root / "v29")
    images, rows = v24.observations(root, {"v24", "v25", "v26", "v27", "v28", "v29"})
    v.require(len(images) == 801 and len(rows) == 305, "V14–V29 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **275 blank and 30 partial frames among 801 captures.**",
             "> 192 stopped before the first reply. 77 reached readiness with the menu blocked.",
             "> Six show the restored dark background. Thirty show work in progress.",
             "> Each blank or partial capture has a rendered comparison below.",
             "> An unexpected blank fails verification. A completed frame cannot prove LCD output.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 275 blank and 30 partial observations in", root / "README.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory with prism-v14 through prism-v29")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--compare", type=Path, action="append", default=[])
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 8),
                        help="concurrent replays in the historical V22–V28 group")
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out, files, before = check_package(args.build, args.rom, verify_v29, "v28",
                                       v28.verify_v28.PINS["v28.bin"], args.compare)
    subprocess.run([sys.executable, "-B", "-u", HERE / "test_v28_suite.py",
                    args.build, args.rom, args.captures / "history", "--jobs", str(args.jobs)], check=True)
    dest = args.captures / "v29"
    current(out, args.rom, dest, "v29", v27.DARK, v28.COMPLETE, v27.SAMPLES)
    followups(out, args.rom, dest)
    v.require(digests(out, files) == before, "V29 package modified")
    reports(args.captures)
    print("PASS: V14–V29 offline suite. Review LIMIT lines and V28 controls before interpreting results.")


if __name__ == "__main__":
    main()
