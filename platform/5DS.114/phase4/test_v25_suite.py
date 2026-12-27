# SPDX-License-Identifier: GPL-2.0-or-later
"""V14 through V25. Include controller and registered property ordering controls."""
from hashlib import sha256

from test_v19_suite import EMPTY_FRAME, PNG, main, run, v
from test_v24_suite import DARK, EXTRA, PARTIAL, SHOOT, observations
import verify_v25

VISIBLE = SHOOT | {k for k, digest in EXTRA.items() if digest == PNG}
SAMPLES = {**PARTIAL, **{k: digest for k, digest in EXTRA.items() if digest != PNG}}
CONTROLS = {
    "test_cancel_controller.py": ("controller", ("live", "canceled", "in-flight", "before-gui",
                                                 "before-controller", "after-gui")),
    "test_manager_order.py": ("manager", ("serial", "lost", "pending", "cancel", "replace", "in-flight")),
}


def check_frames(dest):
    visible = VISIBLE | {f"{prefix}-{case}" for prefix, cases in CONTROLS.values() for case in cases}
    expected = {**dict.fromkeys(visible, PNG), **dict.fromkeys(DARK, EMPTY_FRAME), **SAMPLES}
    v.require(len(expected) == 76 and {p.name for p in dest.iterdir()} ==
              {f"v25-{case}.png" for case in expected}, "V25 capture set")
    for case, digest in sorted(expected.items()):
        path = dest / f"v25-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")
        if case.startswith(("controller-", "manager-")):
            print("PASS: simulator PNG", path.name)


def followups(out, rom, dest):
    for script in CONTROLS:
        run(script, out, rom)
        run(script, out, rom, dest)
    check_frames(dest)


def report(root):
    check_frames(root / "v25")
    images, rows = observations(root, {"v24", "v25"})
    v.require(len(images) == 329 and len(rows) == 161, "V14–V25 observations")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **151 blank and 10 partial frames among 329 captures.**",
             "> 116 stopped before the first reply. 33 reached readiness with the menu blocked.",
             "> Two show the restored dark test background. Ten show work in progress.",
             "> Every blank or partial capture is listed below with a rendered comparison.",
             "> A blank at a completed Shoot checkpoint fails. The CPU frame cannot prove LCD scanout.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 151 blank and 10 partial observations in", root / "README.md")


if __name__ == "__main__":
    report(main(profile=verify_v25, prior="v24", blank=DARK, shoot=VISIBLE,
                samples=SAMPLES, followups=followups))
