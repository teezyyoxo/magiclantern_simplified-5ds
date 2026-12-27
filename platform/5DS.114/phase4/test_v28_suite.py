# SPDX-License-Identifier: GPL-2.0-or-later
"""Run V14 through V28 without starting every version of Unicorn at once."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from test_v19_suite import HERE, EMPTY_FRAME, PNG, check_package, current, digests, run, v
import test_v22_suite as v22
import test_v23_suite as v23
import test_v24_suite as v24
import test_v25_suite as v25
import test_v26_suite as v26
import test_v27_suite as v27
import verify_v28

PEER = {
    "test_peer_link.py": {f"link-{edge}-{n}" for edge in ("separate", "pending") for n in (0, 1)},
    "test_peer_reply.py": {"peer-normal-0", "peer-normal-1"} |
                          {"peer-cancel-"+s for s in ("00", "01", "10", "11")},
    "test_peer_words.py": {f"words-{order}-{n}" for order in ("early", "delivered", "queued")
                           for n in (0, 1)},
}
COMPLETE = v27.COMPLETE.union(*PEER.values())


def check_frames(dest):
    expected = {**dict.fromkeys(COMPLETE, PNG), **dict.fromkeys(v27.DARK, EMPTY_FRAME), **v27.SAMPLES}
    v.require(len(expected) == 123 and {p.name for p in dest.iterdir()} ==
              {f"v28-{case}.png" for case in expected}, "V28 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v28-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in PEER:
        run(script, out, rom)
        run(script, out, rom, dest)
    check_frames(dest)
    print("PASS: 16 V28 peer screenshots verified")


# Each baseline uses the original version's expected frames. Follow-up scripts
# add their own screenshots only after the baseline has been verified.
PROFILES = {
    22: (v22.verify_v22, v22.DARK, v22.SHOOT, None, None),
    23: (v23.verify_v23, v23.DARK, v23.SHOOT, None, None),
    24: (v24.verify_v24, v24.DARK, v24.SHOOT, v24.PARTIAL, v24.followups),
    25: (v25.verify_v25, v25.DARK, v25.VISIBLE, v25.SAMPLES, v25.followups),
    26: (v26.verify_v26, v26.DARK, v26.BASE, v26.SAMPLES, v26.followups),
    27: (v27.verify_v27, v27.DARK, v27.VISIBLE, v27.SAMPLES, v27.followups),
    28: (verify_v28, v27.DARK, v27.COMPLETE, v27.SAMPLES, followups),
}


def folder(root, version):
    return root.joinpath(*(["history"] * (28-version)))


def inputs(build, rom, version, compare):
    profile = PROFILES[version][0]
    prior = f"v{version-1}"
    changed = PROFILES[version-1][0].PINS[prior+".bin"] if version in (23, 24) else None
    return check_package(build, rom, profile, prior, changed, compare if version == 28 else ())


def replay(args, version):
    root = folder(args.captures, version)
    root.mkdir(parents=True, exist_ok=True)
    profile, dark, menu, samples, extra = PROFILES[version]
    out, files, before = inputs(args.build, args.rom, version, args.compare)
    dest = root / profile.TAG
    current(out, args.rom, dest, profile.TAG, dark, menu, samples)
    if extra:
        extra(out, args.rom, dest)
    v.require(digests(out, files) == before, profile.TAG + " package modified")


def report(root):
    check_frames(root / "v28")
    images, rows = v24.observations(root, {"v24", "v25", "v26", "v27", "v28"})
    v.require(len(images) == 649 and len(rows) == 269, "V14–V28 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **244 blank and 25 partial frames among 649 captures.**",
             "> 173 stopped before the first reply. 66 reached readiness with the menu blocked.",
             "> Five show the restored dark background. Twenty-five show work in progress.",
             "> Each blank or partial capture has a rendered comparison below.",
             "> An unexpected blank fails verification. A completed frame cannot prove LCD output.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 244 blank and 25 partial observations in", root / "README.md")


def reports(root):
    v22.report(folder(root, 22), held=v22.DARK, total=141, dark=59)
    for version, suite in enumerate((v23, v24, v25, v26, v27), start=23):
        suite.report(folder(root, version))
    report(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory with prism-v14 through prism-v28")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--compare", type=Path, action="append", default=[])
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 8),
                        help="concurrent V22–V28 replays after the archived V14–V21 group")
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    subprocess.run([sys.executable, "-B", "-u", HERE / "test_v21_suite.py",
                    args.build, args.rom, folder(args.captures, 21)], check=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda version: replay(args, version), sorted(PROFILES, reverse=True)))
    reports(args.captures)
    print("PASS: V14–V28 offline suite. Review LIMIT lines before interpreting results.")


if __name__ == "__main__":
    main()
