"""Offline, single-layer presentation using the real ARM menu frames.

The sender and the owner run serially. Device completion is injected in
this test only. Unknown or missing completion keeps the surface pinned.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from unicorn import UC_HOOK_CODE, UC_PROT_READ
from test_display import preview
from test_lcd import (A, B, H, MARV, ML, N, PRIVATE, RAW, RECORD, RECORD_HASH,
                      RGB_PIXELS, RW, SIZE, STATE, Screen, W, check_active, descriptor,
                      inputs, put, snapshot, stock, v, words)

PREPARE, PUBLISH, CANCEL, TILE_DONE, REPLY_OK, REPLY_ERROR, PUBLISH_STILL, REPEAT = range(8)
FREE, READY, SENT, RETIRING, PINNED, STILL = range(6)
OWNER, EVENT = PRIVATE - (7 + 35) * 4, 0x10b800
# Separate snapshots for the CPU, the shared display input and the test peer.
SOURCE, FRAME = 0x02800000, 4 * N
TILES = [(0, 256), (224, 256), (448, 256), (672, 256), (896, 64)]


def background(seed):
    # Synthetic BGRA test pattern. Each tile has different columns, with
    # partially transparent grid lines and an opaque field behind the menu.
    lines = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            band = (x // 32 + y // 32 + seed) % 2
            edge = (x % 32 == 0 or y % 32 == 0)
            level = 16 + 4 * band + 12 * edge + y // 60
            row.extend((level + 14 + (x % 11), level + 7 + seed, level, 160 if edge else 255))
        lines.append(bytes(row))
    return b"".join(lines)


def reference(base, pixels):
    result = bytearray(base)
    visible = 0
    for i, alpha in enumerate(pixels[3::4]):
        if alpha == 255:
            result[4*i:4*i+4] = pixels[4*i:4*i+4]
            visible += 1
        elif alpha:
            raise ValueError("non-binary menu")
    v.require(visible > 0 and visible < N, "missing coverage control")
    return bytes(result)


def completion_trace(log, records):
    """Only accept complete, ordered Ghidra traces from this exact ring set."""
    lines = log.read_text(encoding="utf8").splitlines()
    v.require(sum("LCD-PASS" in line for line in lines) == 1 and
              not any("STOP at" in line for line in lines), "incomplete peer run")
    rows = [line.split("LCD-FENCE ", 1)[1].split()[:5] for line in lines if "LCD-FENCE " in line]
    v.require(len(rows) == 35, "missing or extra completion")
    result = []
    for i in range(7):
        digest = sha256((records / f"frame-{i}.dat").read_bytes()).hexdigest()
        tiles = []
        for key, index, count, x, width in rows[i*5:i*5+5]:
            v.require(key == digest and int(index) == i and count == "1", "different ring or layer")
            tiles.append((int(x), int(width)))
        v.require(tiles == TILES, "incorrect tile sequence")
        result.append(tiles)
    return result


def reconstruct(pixels, tiles):
    # Check all input pixels, including the four overlaps and the final
    # columns. This is the raster sent to the mixer, before YUV conversion.
    result = bytearray(FRAME)
    coverage = [0] * W
    for x, width in tiles:
        for col in range(x, x + width):
            coverage[col] += 1
        for y in range(H):
            first = (y * W + x) * 4
            last = first + width * 4
            result[first:last] = pixels[first:last]
    v.require(coverage.count(1) == 832 and coverage.count(2) == 128, "tile coverage")
    return result


class Presenter(Screen):
    def __init__(self, rom, elf, export=None):
        super().__init__(rom, elf, export)
        m = self.cpu
        m.mem_map(SOURCE, 0x200000, UC_PROT_READ)
        m.mem_map(RGB_PIXELS, 0x200000, UC_PROT_READ)
        m.mem_write(OWNER, bytes(PRIVATE - OWNER + SIZE))
        m.mem_write(ML - 16, b"@" * 16)
        self.guard = bytes(m.mem_read(MARV, 44))
        self.ticket = 0
        self.epoch = 1
        self.target = A

    def phase(self):
        return self.load(OWNER + 12)

    def event(self, action, ok, *, ticket=None, epoch=None, target=None,
              source=SOURCE, tile=(0, 0), conversion=False):
        m = self.cpu
        m.mem_write(EVENT, words(action, self.ticket if ticket is None else ticket,
                                self.epoch if epoch is None else epoch,
                                self.target if target is None else target, source, *tile))
        if action == REPEAT or (action == PREPARE and (ok or conversion)):
            # No Python hook per pixel. Bound the standalone ARM loop by
            # instruction count, and protect both input images against writes.
            if action == PREPARE:
                m.mem_protect(ML, 0x200000 - 4096, RW)
            m.hook_del(self.step_hook)
            try:
                self.call(self.entry, (OWNER, EVENT, STATE, RAW), int(ok), limit=18000000)
            finally:
                self.step_hook = m.hook_add(UC_HOOK_CODE, self.step)
                m.mem_protect(ML, 0x200000 - 4096, UC_PROT_READ)
        else:
            self.call(self.entry, (OWNER, EVENT, STATE, RAW), int(ok), limit=18000)
        v.require(m.mem_read(ML - 16, 16) == b"@" * 16 and
                  m.mem_read(MARV, 44) == self.guard, "surface guard or MARV")

    def stage(self, raw, target, base, pixels):
        self.ticket += 1
        self.target = target
        m = self.cpu
        m.mem_write(RAW, raw)
        m.mem_write(STATE, put(put(snapshot(target), 16, self.ticket), 20, self.ticket))
        m.mem_write(SOURCE, pixels)
        m.mem_write(RGB_PIXELS, base)
        self.event(PREPARE, True)
        v.require(self.phase() == READY and m.mem_read(SOURCE, FRAME) == pixels and
                  m.mem_read(RGB_PIXELS, FRAME) == base, "input modified")
        want = raw[:0x68] + descriptor(MARV, ML) + raw[0x84:]
        v.require(m.mem_read(PRIVATE, SIZE) == want, "unexpected single-layer packet")
        return want

    def visible(self, templates, index, pixels, folder, trace):
        base = background(index)
        expected = reference(base, pixels)
        current = A if index % 2 == 0 else B
        packet = self.stage(templates[index % 2], current, base, pixels)
        m = self.cpu
        v.require(m.mem_read(ML, FRAME) == expected, "pixel mismatch")
        self.event(PUBLISH, True)
        self.event(PUBLISH, False)
        self.event(PREPARE, False, ticket=self.ticket + 1)
        # A new CPU redraw can overwrite the original menu immediately.
        m.mem_write(SOURCE, b"\x5a" * FRAME)
        self.send(templates, index, expected, packet, True, 0x68, stalls=2 if index == 2 else 0)
        tiles = trace[index] if trace else TILES
        actual = bytes(m.mem_read(ML, FRAME))
        v.require(reconstruct(actual, tiles) == expected, "tiled raster")
        self.event(REPLY_OK, True)
        self.event(REPLY_OK, False)
        self.event(TILE_DONE, False, tile=TILES[1])
        self.event(TILE_DONE, False, tile=TILES[0], epoch=self.epoch + 1)
        self.event(TILE_DONE, False, tile=TILES[0], ticket=self.ticket - 1)
        self.event(TILE_DONE, False, tile=TILES[0], target=B if current == A else A)
        if index == 2:
            self.event(CANCEL, True)
            v.require(self.phase() == RETIRING, "early close release")
        for tile in tiles[:4]:
            self.event(TILE_DONE, True, tile=tile)
            self.event(TILE_DONE, False, tile=tile)
        self.event(TILE_DONE, False, tile=(896, 256))
        for _ in range(32):
            self.event(PREPARE, False, ticket=self.ticket + 1)
        v.require(self.phase() in (SENT, RETIRING) and m.mem_read(ML, FRAME) == expected,
                  "surface changed before final tile")
        self.event(TILE_DONE, True, tile=tiles[-1])
        v.require(self.phase() == FREE, "completed surface unavailable")
        self.event(PREPARE, False)
        if folder:
            preview(folder / f"composed-{index}.png", actual)
        print("PASS: single-layer input", index, sha256(expected).hexdigest()[:16])

    def still(self, templates, pixels):
        # No tile completion, even at close. The single image is immutable
        # for this entire independent synthetic session. Repeated replies
        # allow new queue records with the same input and current A/B output.
        base = background(3)
        expected = reference(base, pixels)
        packet = self.stage(templates[0], A, base, pixels)
        self.event(PUBLISH_STILL, True)
        self.event(REPEAT, False, ticket=2)
        m = self.cpu
        for i in range(6):
            target = (A, B)[i % 2]
            if i:
                raw = templates[i % 2]
                m.mem_write(RAW, raw)
                self.store(STATE + 24, target)
                if i == 1:
                    self.event(REPEAT, False, target=target, ticket=2, epoch=2)
                    self.event(REPEAT, False, target=target, ticket=2, source=ML)
                    # A one-bit change under transparency must force fallback.
                    transparent = pixels[3::4].index(0) * 4
                    m.mem_write(RGB_PIXELS + transparent, bytes([base[transparent] ^ 1]))
                    self.event(REPEAT, False, target=target, ticket=2)
                    m.mem_write(RGB_PIXELS + transparent, base[transparent:transparent+1])
                    opaque = pixels[3::4].index(255) * 4
                    m.mem_write(SOURCE + opaque, bytes([pixels[opaque] ^ 1]))
                    self.event(REPEAT, False, target=target, ticket=2)
                    m.mem_write(SOURCE + opaque, pixels[opaque:opaque+1])
                self.ticket += 1
                self.target = target
                self.event(REPEAT, True)
                packet = raw[:0x68] + descriptor(MARV, ML) + raw[0x84:]
                self.event(REPLY_OK, False, ticket=self.ticket - 1)
            v.require(m.mem_read(PRIVATE, SIZE) == packet, "stale output during hold")
            self.send(templates, i, expected, packet, True, 0x68)
            self.event(REPLY_OK, True)
            self.event(TILE_DONE, False, tile=TILES[0])
            self.event(PREPARE, False, ticket=self.ticket + 1)
            v.require(self.phase() == STILL and m.mem_read(ML, FRAME) == expected,
                      "immutable picture changed")
        self.event(CANCEL, True)
        self.event(REPEAT, False, ticket=self.ticket + 1)
        self.event(PREPARE, False, ticket=self.ticket + 1)
        self.send(templates, 6, expected, templates[0], False, 0x68)
        v.require(self.phase() == PINNED, "released unproven storage")
        print("PASS: six immutable Shoot submissions, A/B rotation and stock close without reuse")

    def faults(self, templates, pixels):
        raw = templates[0]
        base = background(7)
        self.epoch += 1
        self.stage(raw, A, base, pixels)
        self.event(CANCEL, True)
        self.event(PUBLISH, False)
        self.event(PREPARE, False, ticket=0)
        for bad in (bytes(FRAME), pixels[:-1] + b"\x7f"):
            self.ticket += 1
            self.cpu.mem_write(SOURCE, bad)
            self.event(PREPARE, False, conversion=True)
            self.event(PUBLISH, False)
            v.require(self.phase() == FREE, "invalid coverage published")
        for bad in (ML, (ML ^ 0x40000000) + 4, RGB_PIXELS, STATE, PRIVATE, A - 8, 0x7ffff000):
            self.event(PREPARE, False, ticket=self.ticket + 1, source=bad)
        for offset in (0, 4, 8, 12, 16, 24, 32):
            self.stage(raw, A, base, pixels)
            self.store(STATE + offset, self.load(STATE + offset) ^ 1)
            self.event(PUBLISH, False)
            v.require(self.phase() == FREE, "stale snapshot")
        self.stage(raw, A, base, pixels)
        self.store(RAW + 0x84, 1)
        self.event(PUBLISH, False)
        self.stage(raw, A, base, pixels)
        self.event(PUBLISH, True)
        for tile in TILES:
            self.event(TILE_DONE, True, tile=tile)
        v.require(self.phase() == SENT, "missing queue reply")
        self.event(REPLY_ERROR, True)
        self.event(REPLY_OK, False)
        self.event(CANCEL, False)
        self.event(PREPARE, False, ticket=self.ticket + 1)
        v.require(self.phase() == PINNED, "error did not pin storage")
        print("PASS: cancellation, alias, replacement, stale result, missing reply and error")


def main(out, rom_path, elf, folder=None, log=None):
    rom, core, _ = inputs(out, rom_path)
    record = (out / RECORD).read_bytes()
    v.require(sha256(record).hexdigest() == RECORD_HASH, "V9 symbols")
    gallery = check_active((rom, core, json.loads(record)["symbols"]))
    templates = stock(rom)
    v.require(not log or folder, "trace requires the exported ring folder")
    trace = completion_trace(log, folder) if log else None
    if folder and not trace:
        folder.mkdir()
    r = Presenter(rom, elf, folder if not trace else None)
    r.expected_records = folder if trace else None
    for index, (tab, pixels) in enumerate(gallery.items()):
        if tab == "closed":
            v.require(not any(pixels), "menu did not clear")
            r.cpu.mem_write(RGB_PIXELS, background(index))
            r.send(templates, index, bytes(r.cpu.mem_read(ML, FRAME)), templates[index % 2],
                   False, 0x68)
            v.require(r.phase() == FREE, "close")
        else:
            r.visible(templates, index, pixels, r.export, trace)
    r.export = None
    r.faults(templates, gallery["shoot"])
    Presenter(rom, elf).still(templates, gallery["shoot"])
    print("PASS: 35 replayed tile waits for matching ring records" if trace else
          "OFFLINE: CPU composition checked. Tile completions supplied by the test.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("out", "rom", "elf"):
        parser.add_argument(name, type=Path)
    parser.add_argument("folder", nargs="?", type=Path, help="private synthetic records")
    parser.add_argument("--trace", type=Path, help="replay composed Ghidra log for this folder")
    args = parser.parse_args()
    main(args.out, args.rom, args.elf, args.folder, args.trace)
