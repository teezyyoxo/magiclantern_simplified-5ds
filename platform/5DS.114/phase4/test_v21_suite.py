# SPDX-License-Identifier: GPL-2.0-or-later
"""Verify V21 and the V14–V20 controls, with a blank-frame report."""
from hashlib import sha256

from test_v19_suite import BLANK, EMPTY_FRAME, PNG, SHOOT, main, v
import verify_v21

HELD = BLANK | {"busy-worker", "busy-inline", "cached-current", "cached-inactive",
                "inbox-before", "inbox-link", "owner-silent", "owner-execute", "wake-held"}
VISIBLE = SHOOT | {"timer-held", "timer-released", "wake-shoot"}


def reason(case):
    if case.startswith("peer-"):
        return "The registered power callbacks ran while the GUI awaited a frame. Check window state separately."
    if case.startswith("bridge-"):
        return "Property replies tested with the first frame held. No rendering was expected at this stop."
    if case == "media-held":
        return "First frame withheld while the file worker owed a normal shutdown reply."
    if case == "abort-wake-held":
        return "First frame withheld during abort. Closing the window left Shoot pixels behind."
    if case == "wake-held":
        return "The same GUI resumed after the missing frame reply was supplied."
    if case in {"before-services", "ordered-wait", "before-shoot"}:
        return "The first frame reply was withheld before Shoot could open."
    if case.startswith(("pre-gui-", "power-", "busy-")):
        return "Shutdown ran while the first display frame remained pending."
    if case.startswith(("cached-", "inbox-")):
        return "Registration was traced while the GUI awaited its first frame."
    if case.startswith("owner-"):
        return "Owner response traced before first paint. See the log for transfer status."
    raise AssertionError("unexplained blank frame " + case)


def report(root, *, held=HELD, total=96, dark=37):
    rows = []
    images = sorted(root.rglob("*.png"))
    for path in images:
        tag, case = path.stem.split("-", 1)
        digest = sha256(path.read_bytes()).hexdigest()
        if digest == PNG:
            v.require(case not in held, path.name + " unexpected first paint")
            continue
        v.require(digest == EMPTY_FRAME and case in held, path.name + " unexplained surface")
        name = case.removesuffix("-held")+"-shoot" if case.endswith("-held") else "display-ready"
        control = path.with_name(f"{tag}-{name}.png")
        v.require(sha256(control.read_bytes()).hexdigest() == PNG, "missing rendered control")
        link = path.relative_to(root).as_posix()
        ref = control.relative_to(root).as_posix()
        rows.append(f"| [{path.name}]({link}) | {reason(case)} | [Shoot]({ref}) |")
    v.require(len(images) == total and len(rows) == dark, "unexpected replay totals")
    lines = ["# Display observations", "", "> [!WARNING]",
             f"> **{len(rows)} blank frames out of {len(images)} captures.** "
             "The first frame was withheld. Only -held blanks link to the same run resuming.",
             "> A blank after display readiness fails verification. LCD scanout remains unknown.",
             "", "| Blank frame | Reason for the stop | Ready control |", "| --- | --- | --- |"]
    (root / "README.md").write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
    print("WARNING: review", len(rows), "blank observations in", root / "README.md")


if __name__ == "__main__":
    report(main(profile=verify_v21, prior="v20", blank=HELD, shoot=VISIBLE))
