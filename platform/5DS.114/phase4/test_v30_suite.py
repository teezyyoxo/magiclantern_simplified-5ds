# SPDX-License-Identifier: GPL-2.0-or-later
"""V14 through V30 with the actual startup registration path and separate V29 controls."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from test_v19_suite import HERE, EMPTY_FRAME, PNG, check_package, current, digests, run, v
import test_v24_suite as v24
import test_v27_suite as v27
import test_v29_suite as v29
import verify_v30

CONTROL = "test_registration_order.py"
HELD = {
    ("v30", "publication-direct-"+case): (
        f"First {case} request before display readiness. Separate first-paint control.",
        "publication-before")
    for case in ("normal", "abort")
}
BASE = v29.COMPLETE - v29.OWNED[v29.CONTROL]
EXTRA = {
    "test_startup_stream.py": {"stream-before", "stream-during"},
    CONTROL: {"original-gui", "original-controller"},
    "test_early_owner.py": {"early-"+key for key in v29.OWNED["test_ownership.py"]},
    "test_first_owner.py": {"publication-"+point for point in
                            ("before", "token", "link", "linked", "after", "direct-normal", "direct-abort")},
    "test_inline_owner.py": {"inline-post", "inline-return"},
    "test_publication_limits.py": {"admission-"+case for case in ("valid", "allocation", "raced", "limit")},
    "test_first_transfer.py": {"early-"+case for case in
                               ("abort-lost", "abort-done", "post-busy", "post-silent",
                                "post-execute", "post-lost")},
    "test_restored_dispatch.py": {f"routed-{point}-{order}" for point in ("before", "during")
                                  for order in ("queued", "reverse")},
}
DARK = v27.DARK | {name for tag, name in HELD}
COMPLETE = BASE.union(*EXTRA.values()) - DARK


def check_frames(dest):
    expected = {**dict.fromkeys(COMPLETE, PNG), **dict.fromkeys(DARK, EMPTY_FRAME), **v27.SAMPLES}
    v.require(len(expected) == 185 and {p.name for p in dest.iterdir()} ==
              {f"v30-{case}.png" for case in expected}, "V30 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v30-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in EXTRA:
        package = out.parent / "prism-v29" if script == CONTROL else out
        run(script, package, rom)
        run(script, package, rom, dest)
    check_frames(dest)
    print("PASS: 35 new registration and comparison screenshots verified")


def reports(root):
    v29.reports(root / "history")
    check_frames(root / "v30")
    images, rows = v24.observations(root, {f"v{n}" for n in range(24, 31)}, HELD)
    v.require(len(images) == 986 and len(rows) == 343, "V14–V30 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **308 blank and 35 partial frames among 986 captures.**",
             "> 213 stopped before the first display reply. 88 reached readiness with the menu blocked.",
             "> Seven show the restored dark background. Thirty-five show work in progress.",
             "> Each blank or partial capture has a rendered comparison below.",
             "> An unexpected blank fails verification. A completed frame cannot prove LCD output.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 308 blank and 35 partial observations in", root / "README.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory with prism-v14 through prism-v30")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--compare", type=Path, action="append", default=[])
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 8),
                        help="concurrent versions in the historical V22–V28 group")
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out, files, before = check_package(args.build, args.rom, verify_v30, "v29",
                                       v29.verify_v29.PINS["v29.bin"], args.compare)
    subprocess.run([sys.executable, "-B", "-u", HERE / "test_v29_suite.py",
                    args.build, args.rom, args.captures / "history", "--jobs", str(args.jobs)], check=True)
    dest = args.captures / "v30"
    current(out, args.rom, dest, "v30", v27.DARK, BASE, v27.SAMPLES)
    followups(out, args.rom, dest)
    v.require(digests(out, files) == before, "V30 package modified")
    reports(args.captures)
    print("PASS: V14–V30 offline suite. Review LIMIT lines and V29 controls before interpreting results.")


if __name__ == "__main__":
    main()
