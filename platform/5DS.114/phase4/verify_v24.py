"""Pinned paint and retirement application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v24"
PACKAGE = "5DS-114-v24-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred")
PINS = {
    "v24.bin": "dc35f264d5cb011b544012a71f8ecdfc07fbfdd23d0814b19e095c596285f0fc",
    PACKAGE: "adf3b349751fb95a5d7ecbfe0614ada6e4b812bbec1acf6bf30d6b927cb47e17",
}
RECORD_HASH = "e9ed43b2066d78eee2ef5e6132cf5fe93925d221ebdbf59c71878bf5a75ea992"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
