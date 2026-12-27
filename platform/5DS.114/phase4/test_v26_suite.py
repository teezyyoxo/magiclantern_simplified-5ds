# SPDX-License-Identifier: GPL-2.0-or-later
"""Replay V14 through V26 and check the complete receiver capture set."""
from hashlib import sha256

from test_v19_suite import EMPTY_FRAME, PNG, main, run, v
from test_v24_suite import observations
from test_v25_suite import CONTROLS, DARK, SAMPLES, VISIBLE
import verify_v26

BASE = VISIBLE | {f"{prefix}-{case}" for prefix, cases in CONTROLS.values() for case in cases}
DELIVERY = {
    "test_receiver.py": ("receiver", ("serial", "lost", "pending", "cancel", "replace", "in-flight")),
    "test_receiver_batch.py": ("batch", ("together", "active", "behind-ack", "after-ack")),
    "test_receiver_reply.py": ("reply", ("closed", "ack", "change", "both")),
}
EXTRA = {f"{prefix}-{case}" for prefix, cases in DELIVERY.values() for case in cases}


def check_frames(dest):
    expected = {**dict.fromkeys(BASE | EXTRA, PNG), **dict.fromkeys(DARK, EMPTY_FRAME), **SAMPLES}
    v.require(len(expected) == 90 and {p.name for p in dest.iterdir()} ==
              {f"v26-{case}.png" for case in expected}, "V26 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v26-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in DELIVERY:
        run(script, out, rom)
        run(script, out, rom, dest)
    check_frames(dest)
    print("PASS: 14 V26 delivery screenshots verified")


def report(root):
    check_frames(root / "v26")
    images, rows = observations(root, {"v24", "v25", "v26"})
    v.require(len(images) == 419 and len(rows) == 197, "V14–V26 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **182 blank and 15 partial frames among 419 captures.**",
             "> 135 stopped before the first reply. 44 reached readiness with the menu blocked.",
             "> Three show the restored dark background. Fifteen show work in progress.",
             "> Each blank or partial capture has a rendered comparison below.",
             "> An unexpected blank fails verification. A completed frame cannot prove LCD output.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 182 blank and 15 partial observations in", root / "README.md")


if __name__ == "__main__":
    report(main(profile=verify_v26, prior="v25", blank=DARK, shoot=BASE,
                samples=SAMPLES, followups=followups))
