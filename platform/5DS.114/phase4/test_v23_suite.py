# SPDX-License-Identifier: GPL-2.0-or-later
"""V23. Verify the changed application and explain every dark capture in V14–V23."""
from hashlib import sha256

from test_v19_suite import EMPTY_FRAME, PNG, main, v
from test_v21_suite import HELD, VISIBLE, reason
from test_v22_suite import DARK as PREVIOUS
import verify_v22
import verify_v23

GUARDED = {"guard-linked-normal-owner", "guard-linked-normal-worker", "guard-native-normal-worker",
           "guard-linked-abort-worker", "guard-native-abort-worker", "guard-linked-abort-direct",
           "guard-native-abort-direct"}
ARRIVALS = {"arrival-allocation", "arrival-stage", "arrival-paint"}
DARK = HELD | GUARDED | ARRIVALS | {"bridge-echo", "bridge-execute", "cancel-held", "cancel-pending"}
SHOOT = VISIBLE | {"cancel-shoot", "cancel-resumed", "arrival-store"}


def explain(case):
    if case == "cancel-held":
        return "Canceled before the first display reply. The same GUI resumes.", "cancel-shoot"
    if case == "cancel-pending":
        return "Ready GUI, request pending. The same GUI resumes after cancel and input.", "cancel-resumed"
    if case in GUARDED:
        return "Ready GUI. Power state suppressed the window. Check the replay trace.", "display-ready"
    if case in ARRIVALS:
        return "Power state changed during creation. The node was released before painting.", "arrival-store"
    control = case.removesuffix("-held")+"-shoot" if case.endswith("-held") else "display-ready"
    return reason(case), control


def report(root):
    rows = []
    images = sorted(root.rglob("*.png"))
    for path in images:
        tag, case = path.stem.split("-", 1)
        dark = case in (DARK if tag == "v23" else PREVIOUS)
        digest = sha256(path.read_bytes()).hexdigest()
        v.require(digest == (EMPTY_FRAME if dark else PNG), path.name + " unexpected surface")
        if not dark:
            continue
        detail, name = explain(case)
        control = path.with_name(f"{tag}-{name}.png")
        v.require(sha256(control.read_bytes()).hexdigest() == PNG, "missing rendered control")
        link = path.relative_to(root).as_posix()
        ref = control.relative_to(root).as_posix()
        rows.append(f"| [{path.name}]({link}) | {detail} | [Shoot]({ref}) |")
    v.require(len(images) == 189 and len(rows) == 89, "unexpected V14–V23 capture totals")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **89 blank frames among 189 captures.** 78 stopped before the first frame reply.",
             "> The other 11 were ready with the initial menu suppressed or deferred.",
             "> Only pairs marked as resuming show the same GUI. A blank where Shoot is expected fails.",
             "> The first-store control shows a timing limit. LCD scanout remains unknown.",
             "", "| Blank frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review", len(rows), "blank observations in", root / "README.md")


if __name__ == "__main__":
    report(main(profile=verify_v23, prior="v22", blank=DARK, shoot=SHOOT,
                prior_core=verify_v22.PINS["v22.bin"]))
