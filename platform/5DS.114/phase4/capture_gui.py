"""Save actual 960x540 CPU surface reads from the packaged V10-V12 replays."""
import json
from hashlib import sha256
from pathlib import Path
import sys

from test_display import preview
from test_static import W, H
from test_v10 import Boot, PIXELS, expected_pixels, stock
from test_v11 import Passive
from test_v12 import Cooperative
import test_static
import test_v10
import test_v11
import verify_v10
import verify_v11
import verify_v12

PROFILES = {"v10": (verify_v10, Boot), "v11": (verify_v11, Passive),
            "v12": (verify_v12, Cooperative)}


def capture(tag, out, rom_path, dest):
    profile, cls = PROFILES[tag]
    v = verify_v10.v
    rom, core, _ = verify_v10.inputs(out, rom_path, profile)
    raw = (out / verify_v10.RECORD).read_bytes()
    v.require(sha256(raw).hexdigest() == profile.RECORD_HASH and
              (out / "SHA256SUMS").read_bytes() == verify_v10.manifest(out, profile).encode(),
              "wrong record or bundle")
    s = json.loads(raw)["symbols"]
    r = cls(rom, core, s, stock(rom))
    pixels = expected_pixels(core, s)
    r.start(pixels)
    if tag == "v11":
        r.stock_refresh(pixels)
    elif tag == "v12":
        r.exercise(pixels, 0, mode="signal")
    frame = bytes(r.cpu.mem_read(PIXELS, 4 * W * H))
    v.require(frame == pixels, "snapshot mismatch")
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / (tag + "-shoot.png")
    preview(path, frame)
    print(tag, "surface", sha256(frame).hexdigest(), "PNG", sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    # Supply a neutral opaque root fill instead of the byte-ramp stress
    # fixture. The recorded CPU surface is serialized without overlays.
    bg = bytes.fromhex("121212ff") * (W * H)
    test_static.BACKGROUND = test_v10.BACKGROUND = test_v11.BACKGROUND = bg
    Passive.background = bg
    capture(sys.argv[1], *(Path(arg) for arg in sys.argv[2:]))
