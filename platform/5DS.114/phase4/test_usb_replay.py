# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared V67+ offline menu and worker controls for the 5DS USB tests."""
from gc import collect
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from test_startup_usb_decision import (FLAGS, PNG, PROFILES, Decision, bundle, expected_pixels,
                                       neutral, snapshot, stock, v, verify_v33)
from test_startup_usb_exchange import CASES, run_pair


def check_gallery(dest, version):
    names = {f"{version}-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require(len(names) == 8 and {p.name for p in dest.iterdir()} == names, "capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def menus(version, data, packets, exercise, dest):
    pixels = expected_pixels(*data[1:3])
    starts = 0
    for label in PROFILES:
        class Probe(Decision):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            # As in V66, use the service checker only for the additional calls.
            r.testing = True
            exercise(r)
            r.testing = False
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", version)
            starts += 1
            del r
            collect()
    v.require(starts == 64, "menu coverage")
    if dest:
        check_gallery(dest, version)


def run(version, exercise, workers, summary):
    if len(sys.argv) not in (3, 4):
        raise SystemExit("Expected V33 directory, ROM1 path and optional new screenshot directory")
    dest = Path(sys.argv[3]) if len(sys.argv) == 4 else None
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)
    packets = stock(data[0])
    menus(version, data, packets, exercise, dest)
    print("PASS:", version, "64 verified menus")
    for cls in workers:
        starts = 0
        for name, times in CASES.items():
            for r in run_pair(cls, data, packets, name, times):
                v.require(getattr(r, "checked", False), "missing worker check")
                starts += 1
            del r
            collect()
        v.require(starts == 4, "worker coverage")
        print("PASS:", cls.__name__, starts, "worker starts")
    print("PASS:", summary)
    print("LIMIT: supplied inputs and schedules in the simulator. No physical timing inferred.")
