# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline EOS 5DS 1.1.4 release checks, including V14 through V17 controls."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

import verify_v18 as profile
from test_v17_suite import HERE, PNG, check_corruption, digests, v

FILES = {*profile.OUTPUTS.values(), "replay.json", "SHA256SUMS"}
EMPTY_FRAME = "48501297dc1733a2e12fbbe18bf5b68da357303aecd48f304424a7e327677b85"


def check_captures(folder, tag, names):
    expected = {tag + "-" + name + ".png" for name in names}
    v.require({p.name for p in folder.iterdir()} == expected, "capture set " + tag)
    for name in sorted(expected):
        blank = name == "v18-before-shoot.png" or name.startswith("v18-pre-gui-")
        digest = EMPTY_FRAME if blank else PNG
        v.require(sha256((folder / name).read_bytes()).hexdigest() == digest, name + " changed")
        print("PASS: simulator PNG", name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory containing prism-v14 through prism-v18")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path, help="fresh output directory")
    parser.add_argument("--compare", type=Path, action="append", default=[])
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out = args.build / "prism-v18"
    prior = args.build / "prism-v17"
    before = digests(out, FILES)
    compared = {out.resolve()}
    for other in args.compare:
        v.require(other.resolve() not in compared and digests(other, FILES) == before,
                  "duplicate or mismatched comparison directory")
        compared.add(other.resolve())
        print("PASS: eight matching files in", other)
    check_corruption(out, args.rom, profile, FILES)

    old = (prior / "v17.bin").read_bytes()
    labels = b"V17 static Shoot\0v17.5DS.114"
    v.require(old.count(labels) == 1 and old.replace(labels, labels.replace(b"17", b"18"))
              == (out / "v18.bin").read_bytes(), "unexpected application change")
    print("PASS: V17 to V18 application changes limited to two label bytes")

    def run(name, source, dest=None):
        cmd = [sys.executable, "-B", "-u", HERE / (name + ".py"), source, args.rom]
        if dest:
            cmd.append(dest)
        print("RUN", name, source, dest or "replay", flush=True)
        subprocess.run(cmd, check=True)

    # Capture mode shortens the schedule and changes the synthetic background.
    # Run full replays in fresh processes before collecting any screenshots.
    run("test_v18", out)
    run("test_first_display", out)
    run("test_early_shutdown", out)
    baseline = args.captures / "baseline"
    current = args.captures / "v18"
    run("test_startup_chain", prior, baseline)
    run("test_v18", out, current)
    run("test_first_display", out, current)
    run("test_early_shutdown", out, current)
    check_captures(baseline, "v17", ("startup-arm", "startup-thumb"))
    check_captures(current, "v18", ("startup-arm", "startup-thumb", "before-shoot",
                                   "display-ready", "shoot", "abort", "waiting", "resumed",
                                   "early-timer", "pre-gui-normal", "pre-gui-abort"))
    run("test_v17_suite", args.build, args.captures / "history")
    v.require(digests(out, FILES) == before, "input package modified")
    print("PASS: V14-V18 offline suite. Review LIMIT lines before interpreting results.")


if __name__ == "__main__":
    main()
