# SPDX-License-Identifier: GPL-2.0-or-later
"""V14 through V27, including sender defaults and replies before and after cancellation."""
from hashlib import sha256

from test_v19_suite import EMPTY_FRAME, PNG, main, run, v
from test_v24_suite import observations
from test_v26_suite import BASE, DARK, EXTRA, SAMPLES
import verify_v27

VISIBLE = BASE | EXTRA
SENDERS = {
    "test_sender_defaults.py": {"sender-default-0", "sender-default-1"},
    "test_sender_cancel.py": {"sender-cancel-"+label for label in ("00", "000", "010", "111")},
    "test_sender_followup.py": {"after-change-silent-0"} | {
        f"after-change-{case}-{flag}" for case in ("echo", "cancel", "execute", "lost", "media")
        for flag in (0, 1)},
}
COMPLETE = VISIBLE.union(*SENDERS.values())


def check_frames(dest):
    expected = {**dict.fromkeys(COMPLETE, PNG), **dict.fromkeys(DARK, EMPTY_FRAME), **SAMPLES}
    v.require(len(expected) == 107 and {p.name for p in dest.iterdir()} ==
              {f"v27-{case}.png" for case in expected}, "V27 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v27-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")


def followups(out, rom, dest):
    for script in SENDERS:
        run(script, out, rom)
        run(script, out, rom, dest)
    check_frames(dest)
    print("PASS: 17 V27 sender screenshots verified")


def report(root):
    check_frames(root / "v27")
    images, rows = observations(root, {"v24", "v25", "v26", "v27"})
    v.require(len(images) == 526 and len(rows) == 233, "V14–V27 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **213 blank and 20 partial frames among 526 captures.**",
             "> 154 stopped before the first reply. 55 reached readiness with the menu blocked.",
             "> Four show the restored dark background. Twenty show work in progress.",
             "> Each blank or partial capture has a rendered comparison below.",
             "> An unexpected blank fails verification. A completed frame cannot prove LCD output.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 213 blank and 20 partial observations in", root / "README.md")


if __name__ == "__main__":
    report(main(profile=verify_v27, prior="v26", blank=DARK, shoot=VISIBLE,
                samples=SAMPLES, followups=followups))
