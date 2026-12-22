"""Pinned passive Shoot application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v11"
PACKAGE = "5DS-114-v11-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window")
PINS = {
    "v11.bin": "59b4832c7d10ee70c4ae5f9cc9a766428ef6479c005e196d4cdc625104482e75",
    PACKAGE: "495c7f75db17a274c3c6a57af07bc2e90aa5695b62ab982d6c37fa696536194e",
}
RECORD_HASH = "bb9e500fb535461a92ac252b63443942ab6ab7eb97414fac4ef0566a96bde955"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
