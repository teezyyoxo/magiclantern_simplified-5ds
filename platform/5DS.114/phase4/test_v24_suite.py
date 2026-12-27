# SPDX-License-Identifier: GPL-2.0-or-later
"""Check V14 through V24, with separate expectations for partial and blank frames."""
from hashlib import sha256

from test_v19_suite import EMPTY_FRAME, PNG, main, run, v
from test_v23_suite import DARK as EARLIER, PREVIOUS, SHOOT as VISIBLE, explain
import verify_v23
import verify_v24

DARK = EARLIER | {"dismiss-restore-retired"}
SHOOT = VISIBLE | {"paint-normal-returned", "paint-normal-retired", "paint-abort-returned",
                   "paint-abort-retired", "dismiss-start", "dismiss-before-retired"}
HALF = "64d83ee8896e2610f5299d6c3f8db5f3af40a4f2925c3f5fcab36891097e5233"
PARTIAL = {"paint-normal-partial": HALF, "paint-abort-partial": HALF,
           "dismiss-restore-partial": "4b367b62649d1a84e836ac90f855b8b8a43beb69b2710b77d69ee17f26327ef2"}


EXTRA = {"redraw-partial": "783e815bfc445f0174ad024c934fe8a6dcbbafbd0b3c8bde48565af8b841ad62",
         "cancel-paint-partial": HALF, "cancel-paint-returned": PNG, "cancel-paint-delivered": PNG,
         "redraw-returned": PNG, "redraw-retired": PNG}


def followups(out, rom, dest):
    for script in ("test_cancel_paint.py", "test_active_redraw.py"):
        run(script, out, rom)
        run(script, out, rom, dest)
    for case, digest in EXTRA.items():
        path = dest / f"v24-{case}.png"
        v.require(sha256(path.read_bytes()).hexdigest() == digest, path.name + " changed")
        print("PASS: simulator PNG", path.name)


def observations(root, paint_tags, extra_dark=None):
    rows = []
    images = sorted(root.rglob("*.png"))
    partial = set()
    expected = {**PARTIAL, **{k: d for k, d in EXTRA.items() if d != PNG}}
    for path in images:
        tag, case = path.stem.split("-", 1)
        digest = sha256(path.read_bytes()).hexdigest()
        if extra_dark and (tag, case) in extra_dark:
            v.require(digest == EMPTY_FRAME, path.name + " expected a held display")
            detail, name = extra_dark[tag, case]
        elif tag in paint_tags and case in expected:
            v.require(digest == expected[case], path.name + " partial surface changed")
            partial.add((tag, case))
            detail = "Paused halfway through the first paint. Same run after return."
            name = case.replace("-partial", "-returned")
            if case == "redraw-partial":
                detail = "Paused halfway through a clipped redraw. Same run after return."
            if case == "dismiss-restore-partial":
                detail, name = "Halfway through restoration. Same run before dismissal.", "dismiss-start"
        else:
            cases = DARK if tag in paint_tags else EARLIER if tag == "v23" else PREVIOUS
            v.require(digest == (EMPTY_FRAME if case in cases else PNG), path.name + " unexpected surface")
            if digest == PNG:
                continue
            if case == "dismiss-restore-retired":
                detail, name = "Restored dark test background. Same run before dismissal.", "dismiss-start"
            else:
                detail, name = explain(case)
        ref = path.with_name(f"{tag}-{name}.png")
        v.require(sha256(ref.read_bytes()).hexdigest() == PNG, "missing rendered control")
        link = path.relative_to(root).as_posix()
        target = ref.relative_to(root).as_posix()
        rows.append(f"| [{path.name}]({link}) | {detail} | [Shoot]({target}) |")
    v.require(partial == {(t, c) for t in paint_tags for c in expected}, "partial capture set")
    return images, rows


def report(root):
    images, rows = observations(root, {"v24"})
    v.require(len(images) == 253 and len(rows) == 125,
              "unexpected V14–V24 capture totals")
    lines = ["# Display observations", "", "> [!WARNING]",
             "> **120 blank and five partial frames among 253 captures.**",
             "> 97 stopped before the first reply. 22 reached readiness with the menu blocked.",
             "> One returned to the dark test background during dismissal. Five show work in progress.",
             "> Only the listed stops may be incomplete. A blank where Shoot is expected fails.",
             "> Check ownership separately from pixels. Physical scanout remains unknown.",
             "", "| Blank or partial frame | Reason for the stop | Rendered comparison |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review 120 blank and 5 partial observations in", root / "README.md")


if __name__ == "__main__":
    report(main(profile=verify_v24, prior="v23", blank=DARK, shoot=SHOOT, samples=PARTIAL,
                prior_core=verify_v23.PINS["v23.bin"], followups=followups))
