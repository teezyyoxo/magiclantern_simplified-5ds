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


def current(out, rom, dest, tag, blank, shoot, samples=None):
    script = f"test_{tag}.py"
    run(script, out, rom)
    run(script, out, rom, dest)
    v.require(blank.isdisjoint(shoot), "ambiguous capture name")
    expected = {tag + "-" + name + ".png": EMPTY_FRAME if name in blank else PNG
                for name in blank | shoot}
    for case, digest in (samples or {}).items():
        name = f"{tag}-{case}.png"
        v.require(name not in expected and digest not in (EMPTY_FRAME, PNG), "ambiguous sample")
        expected[name] = digest
    v.require({p.name for p in dest.iterdir()} == set(expected), tag + " capture set")
    for name, digest in sorted(expected.items()):
        actual = sha256((dest / name).read_bytes()).hexdigest()
        v.require(actual != EMPTY_FRAME or digest == EMPTY_FRAME, name + " unexpectedly blank")
        v.require(actual == digest, name + " changed")
        print("PASS: simulator PNG", name)


def check_package(build, rom, profile, prior, prior_core=None, compare=()):
    """Check a single version independently of the replay scheduling order."""
    tag = profile.TAG
    files = {*profile.OUTPUTS.values(), "replay.json", "SHA256SUMS"}
    out = build / f"prism-{tag}"
    before = digests(out, files)
    compared = {out.resolve()}
    for other in compare:
        v.require(other.resolve() not in compared and digests(other, files) == before,
                  "duplicate or mismatched comparison directory")
        compared.add(other.resolve())
        print("PASS: eight matching files in", other)
    check_corruption(out, rom, profile, files)

    def labels(version):
        return f"{version.upper()} static Shoot\0{version}.5DS.114".encode("ascii")

    old = (build / f"prism-{prior}" / f"{prior}.bin").read_bytes()
    new = (out / f"{tag}.bin").read_bytes()
    if prior_core is None:
        v.require(old.count(labels(prior)) == 1 and old.replace(labels(prior), labels(tag))
                  == new, "unexpected application change")
        print("PASS:", prior, "to", tag, "application changes limited to version labels")
    else:
        v.require(sha256(old).hexdigest() == prior_core and
                  sha256(new).hexdigest() == profile.PINS[f"{tag}.bin"] and
                  old.count(labels(prior)) == new.count(labels(tag)) == 1 and
                  old.replace(labels(prior), labels(tag)) != new, "expected distinct pinned builds")
        print("PASS:", prior, "and", tag, "distinct application digests and labels")
    return out, files, before


def main(*, profile=profile, prior="v18", blank=BLANK, shoot=SHOOT, prior_core=None, samples=None,
         followups=None):
    tag = profile.TAG
    parser = argparse.ArgumentParser(description=f"Verify {tag} and earlier offline replays")
    parser.add_argument("build", type=Path, help=f"directory containing prism-v14 through prism-{tag}")
    parser.add_argument("rom", type=Path)
    parser.add_argument("captures", type=Path, help="fresh output directory")
    parser.add_argument("--compare", type=Path, action="append", default=[])
    args = parser.parse_args()
    v.require(not args.captures.exists(), "choose a fresh capture directory")
    out, files, before = check_package(args.build, args.rom, profile, prior, prior_core, args.compare)

    # Separate processes isolate capture settings. Give the historical runs
    # a separate directory and print their log as a unit, even on failure.
    args.captures.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=1) as executor:
        history = executor.submit(subprocess.run,
                                  [sys.executable, "-B", "-u", HERE / f"test_{prior}_suite.py",
                                   args.build, args.rom, args.captures / "history"],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            current(out, args.rom, args.captures / tag, tag, blank, shoot, samples)
            if followups:
                followups(out, args.rom, args.captures / tag)
        finally:
            result = history.result()
            sys.stdout.buffer.write(result.stdout)
        result.check_returncode()
    v.require(digests(out, files) == before, "input package modified")
    print(f"PASS: V14-{tag.upper()} offline suite. Review LIMIT lines before interpreting results.")
    return args.captures


if __name__ == "__main__":
    main()
