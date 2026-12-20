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
package() { make_diag STAGE="$stage" -o build/version.bin -o build/magiclantern.bin diagnostic; }
build_reference() {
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
    package
    cmp build/autoexec.bin "$baseline"
    cp build/prism-core.elf build/prism-core.bin "$publish/"
}

series=${2:-v6}
case "$series" in
    v6)
        build_reference
        variants=(v6a-xor v6b-signature v6c-handoff)
        ;;
    v7a|v7b|v7c|v7d|v7e|v7f|v7g|v7h|v7i|v7j|v7k)
        if [[ $series != v7a ]]; then
            # Require the normal entry and boot code to still reproduce V5.
            make_diag build/prism-core.bin
            python3 - <<'PYTHON'
from hashlib import sha256
from pathlib import Path
if sha256(Path("build/prism-core.bin").read_bytes()).hexdigest() != "03edca6777b6aadb60a2c49e0bceed0ee180856b77666491a34a170628b12755":
    raise SystemExit("Uninstrumented core does not match the V5/V6 payload")
PYTHON
            rm -f build/boot-d678.o build/prism-core.{elf,bin,map}
            if [[ $series == v7b ]]; then
                make_diag STAGE=5 build/prism-core.bin
                variants=(v7b-restart)
            elif [[ $series == v7c ]]; then
                make_diag STAGE=6 build/prism-core.bin
                variants=(v7c-bss-end)
            elif [[ $series == v7d ]]; then
                make_diag STAGE=7 build/prism-core.bin
                variants=(v7d-romcopy)
            elif [[ $series == v7e ]]; then
                make_diag STAGE=8 build/prism-core.bin
                variants=(v7e-patches)
            elif [[ $series == v7f ]]; then
                make_diag STAGE=9 build/prism-core.bin
                variants=(v7f-syncend)
            elif [[ $series == v7g ]]; then
                make_diag STAGE=10 build/prism-core.bin
                variants=(v7g-startup)
            elif [[ $series == v7h ]]; then
                make_diag STAGE=11 build/prism-core.bin
                variants=(v7h-creator)
            elif [[ $series == v7i ]]; then
                make_diag STAGE=12 build/prism-core.bin
                variants=(v7i-taskrun)
            else
                # Drop the baseline hook object in the temporary build tree.
                rm -f build/boot_hooks.o
                if [[ $series == v7j ]]; then
                    make_diag STAGE=13 build/prism-core.bin
                    variants=(v7j-preinit)
                else
                    make_diag STAGE=14 build/prism-core.bin
                    variants=(v7k-postinit)
                fi
            fi
        else
            make_diag STAGE=4 build/prism-core.bin
            variants=(v7a-entry)
        fi
        cp build/prism-core.bin build/magiclantern.bin
        for ext in elf bin map; do
            cp "build/prism-core.$ext" "$publish/prism-$series-core.$ext"
        done
        # All V7 variants use the unchanged stage 4 outer loader.
        stage=3
        ;;
    *) echo "Unknown diagnostic series" >&2; exit 1 ;;
esac
for variant in "${variants[@]}"; do
    stage=$((stage + 1))
    printf '\nProject Prism %s | Canon 5DS 1.1.4\n' "$variant" > build/version.bin
    # Force reassembly even on filesystems with coarse timestamp resolution.
    rm -f build/reboot.o build/autoexec build/autoexec.bin
    package
    cp build/autoexec "$publish/$variant.elf"
    cp build/autoexec.bin "$publish/prism-$variant.bin"
    if [[ $stage == 4 ]]; then
        cp build/autoexec.map "$publish/$variant.map"
    fi
done
set -- "$publish" "$rom"
if [[ $series != v6 ]]; then set -- "$@" "--$series"; fi
if [[ $series == v7[b-k] ]]; then
    (cd "$publish" && python3 - <<'PYTHON' > SHA256SUMS
from hashlib import sha256
from pathlib import Path
for path in sorted(Path(".").glob("*.bin")):
    print(sha256(path.read_bytes()).hexdigest(), path.name, sep="  ")
PYTHON
    )
fi
python3 -B "$kit/validate.py" "$@"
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
