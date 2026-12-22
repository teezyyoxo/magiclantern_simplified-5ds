"""Model one 5DS.114 type-5 GUI event. All addresses are fixture or pinned ROM1 values."""
from collections import deque

from unicorn import UC_HOOK_CODE, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1)
from test_lcd import (A, ALPHA_A, ALPHA_B, A_PIXELS, B, B_PIXELS, COPY, LOG, N, RGB,
                      RGB_PIXELS, RW, W, H, descriptor, words)
from test_services import STACK
from verify_v9 import CORE, v

READY, MANAGER = 0x7384, 0xdbc4
GUI, RING, QUEUE, PAYLOAD = 0x4b80, 0x1c7f0, 0x108000, 0x108100
SEM, TASK, CONTROL = 0x108200, 0x108300, 0x108400
ROOT, WIN = 0x1211000, 0x1211100
GUI_ARENA, OUTPUT = 0x02000000, 0x42000000
INPUT = GUI_ARENA + 0x87d000
IN_BYTES, OUT_BYTES = 0x1fa5dc, 0x2f7bb8
PIXELS = INPUT + 256
SOURCE = PIXELS + 4 * N


def prepare(r, rom, core, symbols, packets):
    """Replay stock producer with the five arguments from FE0F124E..FE0F125C."""
    m = r.cpu
    r.code.extend([(0xfe12b188, 0xfe12b1f0), (0xfe12b23c, 0xfe12b30c),
                   (0xfe12b8f4, 0xfe12b8fa), (0xfe461728, 0xfe46176c),
                   (0xfe13f5c6, 0xfe13f98a), (0xfe0f15bc, 0xfe0f15c6),
                   (0xfe2bf920, 0xfe2bf93c), (0xfe45b3f8, 0xfe45b4ba),
                   (0xfe2c09cc, 0xfe2c09fa)])
    m.mem_map(ROOT, 4096, RW)
    m.mem_map(0x4000, 4096, RW)
    m.mem_map(0x7000, 4096, RW)
    m.mem_map(0x1c000, 0x5000, RW)
    # Use the actual initial window globals, including the signature and owner sentinel.
    off = 0xeaa720 + 0xdb54 - 0x4000
    m.mem_write(0xdb54, rom[off:off + 0xa0])
    v.require(r.load(MANAGER + 24) == 7 and not r.load(MANAGER + 12), "initial manager")
    base = CORE & ~4095
    m.mem_map(base, ((symbols["_bss_end"] + 4095) & ~4095) - base, RW)
    m.mem_write(CORE, core)
    m.mem_protect(base, ((symbols["_text_end"] + 4095) & ~4095) - base,
                  UC_PROT_READ | UC_PROT_EXEC)
    r.gui = symbols["ml_gui_main_task"]
    r.stop_at_return = False
    if "v10_event" in symbols:
        r.boot(rom, symbols)
    else:
        r.code.extend([(r.gui, r.gui + 0x160), (0x1e1324, 0x1e132c),
                       (symbols["magic_is_off"], symbols["magic_is_off"] + 48)])
        m.hook_add(UC_HOOK_CODE, r.step, begin=base, end=symbols["_text_end"])
    v.require(r.load(0xfe0f144c) == 0xfe0f15bd, "GUI completion literal")
    r.call(0xfe12b23d, (0xfe0f15bd, 0x8000, 0x83, 0x17, 0x18), None,
           (LOG, (0x85, 3), 0), (0xfe3f4460, (None, 1024), QUEUE),
           (0xfe3f4478, (None, 0x17, 8192, 0xfe12b1f1, 0), TASK),
           (0xfe3f4510, (12,), PAYLOAD), (0xfe3f4440, (), 0x99), (0xfe3f4448, (0x99,), 0),
           (0xfe3f4490, (QUEUE, RING), 0))
    v.require(m.mem_read(RING, 16) == words(5, 0, PAYLOAD, 0) and
              m.mem_read(PAYLOAD, 12) == words(0xfe0f15bd, 0x8000, 0x18) and
              r.load(GUI + 12) == 1, "GUI init event")
    r.store(0x4bb8, 1)
    r.store(0x4c04, SEM)
    r.store(0x4520, CONTROL)
    # Synthetic underlying allocator. Keep pool sizes exact. Model 0x120 bytes
    # per allocation for alignment, headers and padding, never reuse the tail.
    r.blocks = []
    for pool, total, sizes in ((INPUT, IN_BYTES, [4 * N + 44]),
                               (OUTPUT, OUT_BYTES, [N, 2 * N + 44, N, 2 * N + 44])):
        m.mem_map(pool, (total + 4095) & ~4095, RW)
        raw = pool + 64
        for size in sizes:
            charged = (size + 0x120 + 3) & ~3
            aligned = (raw + 0x107) & ~255
            v.require(aligned + size <= raw + charged - 8 and raw + charged <= pool + total,
                      "pool bounds")
            r.blocks.append((pool, size, raw, charged, aligned))
            raw += charged
    src, a1, p1, a2, p2 = [b[-1] for b in r.blocks]
    v.require(src == PIXELS, "unexpected layout")
    r.surfaces = p1 + N * 2, p2 + N * 2
    # Rebase the stock templates to these contiguous synthetic pools.
    result = []
    for packet, old, new in zip(packets, [(A, A_PIXELS, ALPHA_A), (B, B_PIXELS, ALPHA_B)],
                                [(r.surfaces[0], p1, a1), (r.surfaces[1], p2, a2)]):
        packet = packet.replace(descriptor(RGB, RGB_PIXELS), descriptor(SOURCE, PIXELS))
        result.append(packet.replace(descriptor(*old), descriptor(*new)))
    return result


def services(r):
    """Expected calls around the real screen/manager and initial root refresh."""
    def receive(queue, out, timeout):
        r.event_type = r.load(RING)
        r.store(out, RING)
        return 0

    def arena(size, callback, out):
        r.store(out, GUI_ARENA | 0x40000000 if size == 0xa775dc else OUTPUT)
        return 0

    def pool(dst, data, size, align):
        r.store(dst, align)
        r.store(dst + 4, size)
        return 0

    def alloc(handle, size):
        owner, requested, raw, charge, _ = r.blocks.pop(0)
        v.require(handle == owner + 8 and size == requested, "screen allocation")
        r.store(raw - 8, charge)
        return raw

    def prop(key, ptr, length):
        r.store(ptr, 0x109000)
        r.store(length, 4)
        return 0

    # Unrelated subsystems return success at an ordered list of ROM boundaries.
    def skip(*offsets):
        return [(0xfe000000 + offset, (), 0) for offset in offsets]

    def request(addr, size):
        return [(0xfe3f44d0, (None, 0), SEM), (addr, (size, 0xfe13f5a7, None), arena),
                (0xfe3f44e0, (SEM, 0), 0), (0xfe3f44d8, (SEM,), 0)]

    before = [
        (0xfe3f44e0, (SEM, 0), 0), (0xfe3f4480, (SEM,), 0),
        (0xfe3f4498, (QUEUE, None, 0), receive), (LOG, (0x83, 3), 0),
        (0xfe3f4528, (None, PAYLOAD, 12), r.copy), (0xfe3f4520, (PAYLOAD,), 0),
        *skip(0x2d157e, 0x2e4df4, 0x61af20, 0x513512, 0x305be4, 0x481b08, 0x48ba68,
              0x1cc434, 0x1cd928, 0x1d4712, 0x1cf8da, 0x1d3204, 0x1c79f2, 0x1cffb6,
              0x1c9e18, 0x1c89f4, 0x1d40d8, 0x1d0ff8, 0x1ca3fa, 0x646e74, 0x1d6016,
              0x1d7be2, 0x1db7da, 0x1d9ce2, 0x1d9190, 0x1d9774, 0x1dc0f0, 0x1d571c,
              0x1dc418, 0x1cb9d6, 0x1dd422, 0x1dde54, 0x1de6b6, 0x4302e2, 0x1e314a,
              0x1e31ac, 0x198ee8, 0x198e1c, 0x5bb2be),
        *request(0xfe415254, 0xa775dc), (COPY, (None, 0xfe9e5394, 60), r.copy),
        *skip(0x1e320e, 0x1e33ac, 0x268ad0, 0x26886a, 0x2e55aa),
        (0xfe268f26, (GUI_ARENA + 0x800000, 0x7d000), 0),
        (0xfe2c0986, (INPUT, INPUT + 44, IN_BYTES - 44, 256), pool),
        *request(0xfe410aba, OUT_BYTES),
        (0xfe2c0986, (OUTPUT, OUTPUT + 44, OUT_BYTES - 44, 256), pool),
        *skip(0x46587a, 0x46587a, 0x46587a), *[(0xfe3f4218, (None, None), alloc)] * 5,
        *skip(0x29c10e, 0x29bf1a, 0x26888a, 0x2e5528, 0x2e56e0, 0x2bd8de, 0x466acc,
              0x5135a2, 0x5135ae, 0x5135ba, 0x305b28, 0x2e4f30),
        (0xfe45e9a8, (48,), ROOT), (0xfe4891f6, (ROOT, 0, 0, W, H), r.base_fill)]
    after = [
        *skip(0x6e3286, 0x67d9be, 0x67cdac, 0x1ba772, 0x60d464, 0x60d464, 0x60d464,
              0x4178f2, 0x4178e4, 0x418b8a, 0x5712c6, 0x4178ee, 0x610610, 0x4178f6,
              0x414a48, 0x2b048c, 0x46282c, 0x5abe7a),
        (0xfe46a386, (0x2040003, None, None), prop), (LOG, (0x83, 1), 0),
        (0xfe47589e, (5, 0), 0), (0xfe46a386, (0x2040002, None, None), prop),
        (LOG, (0x83, 1), 0), *skip(0x4785b4, 0x4785d8, 0x486348),
        (0xfe46a386, (0x2040000, None, None), prop),
        *skip(0x481250, 0x46587a, 0x46587a, 0x46587a, 0x46587a, 0x46587a, 0x465566, 0x465566),
        (0xfe0fcff6, (CONTROL, 0x8000), 0), (LOG, (0x83, 3), 0)]
    return before, after


def dispatch(r, calls):
    """Stop where the original function-table call returns to the V9 GUI loop."""
    cpu = r.cpu
    r.pending = deque(calls)
    r.stop_at_return = True
    cpu.mem_write(STACK - 8192, b"\xa5" * 8192)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.emu_start(r.gui, 0, count=50000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == r.gui + 0x64 and not r.pending and not r.blocks and
              r.load(GUI + 12) == 0 and r.load(READY) == 1 and r.load(0x4bbc) == 1 and
              cpu.reg_read(UC_ARM_REG_SP) == STACK - 56, "incomplete GUI startup")
    r.stop_at_return = False
    r.gui_context = cpu.context_save()
    r.gui_stack = bytes(cpu.mem_read(STACK - 56, 56))
    v.require(r.startup == [0xfe12b8f4, 0xfe13f5c6, 0xfe13f814, 0xfe13f96c,
                            0xfe0f15bc, 0xfe13f97a, 0xfe13f986], "init or callback order")

def after_dispatch(r, state, calls):
    """Model one call after f(event) without modifying V9 code or the ROM table."""
    cpu = r.cpu
    # The ring and OSD checks ran in between, borrowing the same fixture stack.
    cpu.context_restore(r.gui_context)
    r.gui_context = None
    cpu.mem_write(STACK - 8192, b"\xa5" * (8192 - 56) + r.gui_stack)
    pc = cpu.reg_read(UC_ARM_REG_PC)
    v.require(pc == r.gui + 0x64 and r.load(pc) == 0xeafffff4, "wrong GUI return")
    cpu.reg_write(UC_ARM_REG_LR, pc)
    cpu.reg_write(UC_ARM_REG_R0, state)
    cpu.reg_write(UC_ARM_REG_R1, r.event_type)
    r.pending = deque(calls)
    cpu.emu_start(r.entry, 0, count=8000000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe3f4498 and not r.pending and
              cpu.reg_read(UC_ARM_REG_SP) == STACK - 56 and
              cpu.reg_read(UC_ARM_REG_R0) == QUEUE and cpu.reg_read(UC_ARM_REG_R1) == STACK - 56,
              "did not resume the original GUI receive")
    stack = bytes(cpu.mem_read(STACK - 8192, 8192))
    v.require(stack[:64] == b"\xa5" * 64 and stack[-52:] == r.gui_stack[4:] and
              stack[-56:-52] == bytes(4), "GUI stack or function table changed")
    print("PASS: resumed V9 GUI receive, deepest changed stack byte",
          len(stack.lstrip(b"\xa5")), "of 8192 (mocked services)")
