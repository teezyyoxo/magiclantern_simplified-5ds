"""5DS.114 stock screen lifetime and compositor handoff in private memory."""
import struct

from unicorn import UC_PROT_READ, UC_PROT_WRITE

from test_application import inputs, SYMBOLS, v
from test_services import Replay

W, H = 960, 540
N = W * H
SLOT, CONTEXT = 0xdb5c, 0x5bb18
RGBA, YUV = 0x05000004, 0x01000102
RGB_PIXELS, A_PIXELS, B_PIXELS = 0x41000000, 0x41400000, 0x41800000
RGB, A, B = RGB_PIXELS + N * 4, A_PIXELS + N * 2, B_PIXELS + N * 2
ALPHA_A, ALPHA_B = 0x41c00000, 0x41d00000
MSG, POOL, XIMR = 0x10c000, 0x10d000, 0x10e000
COPY, LOG = 0xfe3f44e8, 0xfe3f4530


def descriptor(addr, pixels, alpha=0):
    return struct.pack("<7I", 0x5652414d, pixels, alpha, YUV if alpha else RGBA,
                       W, H, addr + 28)


def osd(r, surface, index, wait=0):
    """Trace UpdateOSDVram down to the queue and semaphore veneers."""
    display, control = 0x10f000, 0x10f100
    r.store(0xa4bc, display)
    r.store(0xa4b4, control)
    expected = (r.load(surface + 4), r.load(surface + 8))
    sequence = []
    for step, (obj, command, line) in enumerate((
            (display, 0x15, 0x5b), (control, 0x15, 0x82), (display, 0, 0x68))):
        queue, sem = obj + 0x40, obj + 0x44
        r.store(obj + 4, queue)
        r.store(obj + 0x14, sem)
        if obj == display:
            arg = 0x110000 + index * 32 + step * 8
            sequence.append((0xfe3f4510, (8,), arg))
            callback = 0xfe52fc1d
        else:
            arg, callback = 0xfe52f781, 0
        sequence.extend([(0xfe3f4418, (queue, obj, command, arg, callback), 0),
                         (LOG, (0x51, 3, None, None, line), 0),
                         (0xfe3f44e0, (sem, 0), wait)])
    return sequence, expected


def completion(r, index, expected):
    # Replay the captured callbacks separately. Artificial ordering and
    # kernel returns let us check handles, never the timing of completion.
    for step, (callback, loc, line) in enumerate((
            (0xfe52fc1d, 0xa4bc, 0x29), (0xfe52f781, 0xa4b4, 0x33),
            (0xfe52fc1d, 0xa4bc, 0x29))):
        if loc == 0xa4bc:
            addr = 0x110000 + index * 32 + step * 8
            v.require((r.load(addr), r.load(addr + 4)) == expected, "queued pixels and alpha")
        logs = [(LOG, (0x51, 3), 0)] if step == 1 else []
        r.call(callback, (), 0, *logs, (LOG, (0x51, 3, None, None, line), 0),
               (0xfe3f4480, (r.load(r.load(loc) + 0x14),), 0))


def stock(rom):
    r = Replay(rom)
    m = r.cpu
    v.require(SYMBOLS["_rgb_vram_info"] == SLOT and SYMBOLS["bmp_vram_info"] == SLOT + 4
              and SYMBOLS["XimrExe"] == 0xfe268b15, "display bindings")
    for addr in (0xa000, 0xd000, 0xe000, 0x5b000, RGB & ~4095, A & ~4095, B & ~4095,
                 RGB_PIXELS - 4096, A_PIXELS - 4096, B_PIXELS - 4096):
        m.mem_map(addr, 4096, UC_PROT_READ | UC_PROT_WRITE)
    r.code = [(0xfe45b3f8, 0xfe45b4de), (0xfe2bf93c, 0xfe2bfa88),
              (0xfe2f585c, 0xfe2f5896), (0xfe45ce42, 0xfe45cfc6),
              (0xfe29ac80, 0xfe29b166), (0xfe29b324, 0xfe29b37a),
              (0xfe29b414, 0xfe29b43e), (0xfe268b14, 0xfe268b5a),
              (0xfe594a9e, 0xfe594aba), (0xfe52fcae, 0xfe52fd28),
              (0xfe52f8dc, 0xfe52f90a), (0xfe553830, 0xfe55389e),
              (0xfe553944, 0xfe553980), (0xfe52fc1c, 0xfe52fc30),
              (0xfe52f780, 0xfe52f7a4)]
    alloc = 0xfe2c09cc
    r.call(0xfe45b3f9, (POOL, POOL + 4), 0, *[(0xfe46587a, (), 0)] * 3,
           (alloc, (POOL, 4 * N + 44), RGB_PIXELS),
           (alloc, (POOL + 4, N), ALPHA_A), (alloc, (POOL + 4, 2 * N + 44), A_PIXELS),
           (alloc, (POOL + 4, N), ALPHA_B), (alloc, (POOL + 4, 2 * N + 44), B_PIXELS),
           (0xfe29c10e, (0xf4, 0xf5), 0), (0xfe29bf1a, (1,), 0),
           (0xfe26888a, (0,), 0), (0xfe2e5528, (0x5bec0,), 0), (0xfe2e56e0, (0x5bec0, 1), 0))
    surfaces = {RGB: descriptor(RGB, RGB_PIXELS), A: descriptor(A, A_PIXELS, ALPHA_A),
                B: descriptor(B, B_PIXELS, ALPHA_B)}
    for addr, expected in surfaces.items():
        v.require(m.mem_read(addr, 28) == expected and r.load(addr + 28) == 0x4d454d50,
                  "stock MARV and PMEM")
    v.require(tuple(r.load(SLOT + off) for off in (-4, 0, 4, 8, 12)) == (1, RGB, A, B, A)
              and (r.load(CONTEXT - 8), r.load(CONTEXT - 4)) == (W, H), "initial surfaces")

    def copy(dst, src, size):
        m.mem_write(dst, bytes(m.mem_read(src, size)))
        return dst

    def zero(dst, size):
        m.mem_write(dst, bytes(size))
        return dst

    r.store(0xed94, XIMR)
    snapshots = {}
    for index, (current, other) in enumerate(((A, B), (B, A), (A, B), (B, A))):
        msg = MSG + index * 0x400
        # Third submission returns 1. Fourth injects failed semaphore takes.
        post = int(index == 2)
        extra = [(LOG, (4, 6), 0)] if post else []
        calls, expected = osd(r, current, index, wait=int(index == 3))
        r.store(SLOT + 0x14, 1)  # fRefreshDisplay
        setup = [(0xfe3f4518, (CONTEXT, 0x300), zero),
                 (COPY, (CONTEXT + 0x68, RGB, 28), copy),
                 (COPY, (CONTEXT + 0x68, RGB, 28), copy)] if index == 0 else []
        r.call(0xfe45cf59, (), None, (0xfe5bb2ca, (), 0), *setup,
               (COPY, (CONTEXT + 12, current, 28), copy),
               (0xfe3f4676, (XIMR, 0x13, 0x24, 0x304), msg),
               (COPY, (msg + 16, CONTEXT, 0x300), copy),
               (0xfe3f476a, (XIMR, msg), post), *extra,
               (LOG, (4, 3, None, current), 0), *calls, limit=4000)
        v.require(r.load(msg + 12) == msg + 16 and
                  m.mem_read(msg + 16 + 0x68, 28) == surfaces[RGB] and
                  m.mem_read(msg + 16 + 12, 28) == surfaces[current], "Ximr descriptor copy")
        snapshots[msg] = bytes(m.mem_read(msg + 16, 0x300))
        completion(r, index, expected)
        v.require(r.load(SLOT + 12) == other and not r.load(SLOT + 0x14), "YUV alternation")

    # With a simulated message allocation failure, the wrapper returns zero
    # and the outer routine still calls UpdateOSDVram and switches targets.
    r.store(SLOT + 0x14, 1)
    calls, expected = osd(r, A, 4)
    r.call(0xfe45cf59, (), None, (0xfe5bb2ca, (), 0),
           (COPY, (CONTEXT + 12, A, 28), copy),
           (0xfe3f4676, (XIMR, 0x13, 0x24, 0x304), 0),
           (LOG, (4, 3, None, A), 0), *calls)
    completion(r, 4, expected)
    v.require(r.load(SLOT + 12) == B and not r.load(SLOT + 0x14), "advance on failed submit")

    # The stock teardown clears the active state but leaves stale pointers.
    free = 0xfe2c09fa
    r.call(0xfe45b4bb, (), None, (free, (POOL, RGB_PIXELS), 0),
           (free, (POOL + 4, ALPHA_A), 0), (free, (POOL + 4, A_PIXELS), 0),
           (free, (POOL + 4, ALPHA_B), 0), (free, (POOL + 4, B_PIXELS), 0))
    v.require(not r.load(SLOT - 4) and not r.load(SLOT + 12) and r.load(SLOT) == RGB and
              all(not r.load(ptr + 12) for ptr in surfaces), "released surfaces")
    v.require(all(m.mem_read(address + 16, 0x300) == data for address, data in snapshots.items()),
              "retained copies contain stale surface addresses after teardown")
    print("PASS: stock A/B rotation, 15 OSD commands and paired semaphore paths, stale copies")
    # Immutable packet templates for a separate synthetic screen lifetime.
    return snapshots[MSG], snapshots[MSG + 0x400]


if __name__ == "__main__":
    stock(inputs()[0])
