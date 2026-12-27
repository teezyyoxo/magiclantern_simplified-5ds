"""Pinned startup replay application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v18"
PACKAGE = "5DS-114-v18-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout")
PINS = {
    "v18.bin": "7d91b72cf1ddf80fc8c59fde2bd4d879e1e70145b68fd612facede753f6c0e81",
    PACKAGE: "c18909b1c761129c1cc41347555ef44dc0114ccc636353055905ef0ac6554d77",
}
RECORD_HASH = "b56b655aa4bb77b5d05020d959563233553c81b9cb42384bd9d6db497913444d"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
