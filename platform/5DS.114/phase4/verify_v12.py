"""Pinned cooperative GUI wait application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v12"
PACKAGE = "5DS-114-v12-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending")
PINS = {
    "v12.bin": "03a300c3092e8eb26354a66d2dd7997f4dabeb6fdd16418d3bde470f16359b8e",
    PACKAGE: "859182de82d17a82def27f540233886e1d36f8c99b4b4c3e921575c2d3c0ee7a",
}
RECORD_HASH = "5655a9b0c470adffb21701988dafd813fcb84df8b34738aeb6644e11b70d7e91"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
