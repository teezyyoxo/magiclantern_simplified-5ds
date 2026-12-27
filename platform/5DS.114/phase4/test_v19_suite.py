# SPDX-License-Identifier: GPL-2.0-or-later
"""Release checks on the local V19 bundle plus the saved V14 through V18 controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from test_v17_suite import HERE, PNG, check_corruption, digests, v
from test_v18_suite import EMPTY_FRAME
import verify_v19 as profile

FILES = {*profile.OUTPUTS.values(), "replay.json", "SHA256SUMS"}
BLANK = {"before-services", "ordered-wait", "power-inline", "power-worker",
         "before-shoot", "pre-gui-normal", "pre-gui-abort"}
SHOOT = {"gui-only", "ordered-shoot", "registered", "no-token", "display-ready",
         "startup-arm", "startup-thumb", "shoot", "abort", "waiting", "resumed", "early-timer"}


def run(script, source, rom, dest=None):
    cmd = [sys.executable, "-B", "-u", HERE / script, source, rom]
    if dest:
        cmd.append(dest)
    print("RUN", script, dest or "full replay", flush=True)
    subprocess.run(cmd, check=True)


def current(out, rom, dest):
    run("test_v19.py", out, rom)
    run("test_v19.py", out, rom, dest)
    expected = {"v19-" + name + ".png": EMPTY_FRAME if name in BLANK else PNG
                for name in BLANK | SHOOT}
    v.require({p.name for p in dest.iterdir()} == set(expected), "V19 capture set")
    for name, digest in sorted(expected.items()):
        v.require(sha256((dest / name).read_bytes()).hexdigest() == digest, name + " changed")
        print("PASS: simulator PNG", name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path, help="directory containing prism-v14 through prism-v19")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path, help="fresh output directory")
    parser.add_argument("--compare", type=Path, action="append", default=[])
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out = args.build / "prism-v19"
    before = digests(out, FILES)
    compared = {out.resolve()}
    for other in args.compare:
        v.require(other.resolve() not in compared and digests(other, FILES) == before,
                  "duplicate or mismatched comparison directory")
        compared.add(other.resolve())
        print("PASS: eight matching files in", other)
    check_corruption(out, args.rom, profile, FILES)

    old = (args.build / "prism-v18" / "v18.bin").read_bytes()
    labels = b"V18 static Shoot\0v18.5DS.114"
    v.require(old.count(labels) == 1 and old.replace(labels, labels.replace(b"18", b"19"))
              == (out / "v19.bin").read_bytes(), "unexpected application change")
    print("PASS: V18 to V19 application changes limited to two label bytes")

    # Separate processes isolate capture settings. Give the historical runs
    # a separate directory and print their log as a unit, even on failure.
    args.captures.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=1) as executor:
        history = executor.submit(subprocess.run,
                                  [sys.executable, "-B", "-u", HERE / "test_v18_suite.py",
                                   args.build, args.rom, args.captures / "history"],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            current(out, args.rom, args.captures / "v19")
        finally:
            result = history.result()
            sys.stdout.buffer.write(result.stdout)
        result.check_returncode()
    v.require(digests(out, FILES) == before, "input package modified")
    print("PASS: V14-V19 offline suite. Review LIMIT lines before interpreting results.")


if __name__ == "__main__":
    main()
