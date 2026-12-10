#!/usr/bin/env bash
set -euo pipefail
kit=$(cd "$(dirname "$0")" && pwd)
ml=$(cd "$kit/../../.." && pwd -P)
prism=${PRISM_TREE:-$(dirname "$ml")/prism}
export PRISM_TREE=$(cd "$prism" && pwd -P)
rom=${ROM:-$PRISM_TREE/research/5ds/roms/1.1.4/ROM1.BIN}
baseline=${V5_BASELINE:-$PRISM_TREE/research/5ds/artifacts/prism-v5-confirmed.bin}
rom=$(python3 -c 'import os, sys; print(os.path.abspath(sys.argv[1]))' "$rom")
baseline=$(python3 -c 'import os, sys; print(os.path.abspath(sys.argv[1]))' "$baseline")
export ARM_BINPATH=${ARM_BINPATH:-/Applications/ArmGNUToolchain/13.3.rel1/arm-none-eabi/bin}
make_cmd=${GMAKE:-gmake}
out=${1:?expected an output directory}
out=$(python3 -c 'import os, sys; print(os.path.abspath(sys.argv[1]))' "$out")
parent=$(dirname "$out")
mkdir -p "$parent"
# Stage on the destination filesystem for atomic directory publication.
work=$(mktemp -d)
publish=$(mktemp -d "$parent/.prism-build.XXXXXX")
trap 'rm -rf "$work" "$publish"' EXIT
# Use the working sources so code under review participates in the build.
(cd "$ml" && tar --exclude=platform/5DS.114/build -cf - \
    src include Makefile.globals build_tools platform/Makefile platform/5DS.114) | tar -xf - -C "$work"
cd -P "$work"
cd platform/5DS.114
make_diag() {
    "$make_cmd" -f Makefile -f diagnostics/minimal.mk CONFIG_MODULES=n CONFIG_TCC=n \
        READELF="$ARM_BINPATH/arm-none-eabi-readelf" "$@"
}
make_diag build/prism-core.bin
python3 - "$baseline" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys
baseline = Path(sys.argv[1]).read_bytes()
if sha256(baseline).hexdigest() != "c99a44bd323f43f4781e27452f469fe573540541830659b00eb472e82977da93":
    sys.exit("Wrong v5 reference")
payload = Path("build/prism-core.bin").read_bytes()
if payload != baseline[0x16c:0x6ac]:
    sys.exit("Rebuilt minimal payload differs from hardware-tested v5 image")
Path("build/magiclantern.bin").write_bytes(payload)
# Exact v5 banner between the ROM-entry literal and load_ok.
Path("build/version.bin").write_bytes(baseline[0x78:0x10c])
PY
stage=0
package() { make_diag STAGE="$stage" -o build/version.bin -o build/magiclantern.bin diagnostic; }
package
cmp build/autoexec.bin "$baseline"
cp build/prism-core.elf build/prism-core.bin "$publish/"
stage=0
for variant in v6a-xor v6b-signature v6c-handoff; do
    stage=$((stage + 1))
    printf '\nProject Prism %s | Canon 5DS 1.1.4\n' "$variant" > build/version.bin
    # Force reassembly even on filesystems with coarse timestamp resolution.
    rm build/reboot.o build/autoexec build/autoexec.bin
    package
    cp build/autoexec "$publish/$variant.elf"
    cp build/autoexec.bin "$publish/prism-$variant.bin"
done
python3 "$kit/validate.py" "$publish" "$rom"
python3 - "$publish" "$out" <<'PYTHON'
import errno
from pathlib import Path
import sys

staged, dest = map(Path, sys.argv[1:])
# POSIX rename publishes a complete directory atomically. Repeated or
# concurrent identical builds can reuse the already-published directory.
if not dest.exists():
    try:
        staged.rename(dest)
        sys.exit(0)
    except OSError as exc:
        if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
            raise
if dest.is_symlink() or not dest.is_dir():
    sys.exit(f"Invalid output directory: {dest}")
for path in staged.iterdir():
    existing = dest / path.name
    if not existing.is_file() or path.read_bytes() != existing.read_bytes():
        sys.exit(f"Different output exists at {dest}; select a new OUT directory")
print(f"Identical output already present at {dest}")
PYTHON
