"""Offline 5DS.114 GUI replay. No real input, display or task dispatcher."""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE

from test_services import Replay
from verify import v


def check_queue(r):
    # Real GUI_Control and the stock type-zero producer. Stop at the
    # diagnostic logger, critical-section helpers and DryOS queue boundary.
    r.code = [(0xfe12b396, 0xfe12b3bc), (0xfe12b188, 0xfe12b1f0)]
    gui, ring, queue = 0x4b80, 0x1c7f0, 0x900
    r.store(gui + 0x30, queue)
    r.store(gui + 0x28, 0x400)
    for slot, key, obj, arg in ((0x400, 4, 0, 1), (0, 6, 0x102000, -123456)):
        ptr = ring + slot * 16
        r.call("GUI_Control", (key, obj, arg & 0xffffffff, 0x5555), None,
               (0xfe3f4530, (0x85, 3, 0xfe12b6f4, key, obj), 0),
               (0xfe3f4440, (), 0x99), (0xfe3f4448, (0x99,), 0),
               (0xfe3f4490, (queue, ptr), 0))
        v.require(bytes(r.cpu.mem_read(ptr, 16)) == struct.pack("<IIIi", 0, key, obj, arg),
                  "event record")
        v.require(r.load(gui + 0x28) == (slot + 1) % 0x401, "ring wrap")
    v.require(r.load(gui + 12) == 2, "event count")
    # Type zero uses the first of the seven GUI handlers. Follow the
    # queued SET through the stock handler up to the button dispatcher.
    r.code = [(0xfe12b53a, 0xfe12b580), (0xfe12b7e8, 0xfe12b800)]
    r.call(0xfe12b53b, (ring + 0x400 * 16,), None,
           (0xfe3f4530, (0x84, 1, 0xfe12b914, 4), 0),
           (0xfe2fc618, (4, 0, 1), 0))
    print("PASS: event arguments, ring wrap, queue pointer, count and type-zero dispatch")


def check_dialog(r, rom):
    # Use the stock signature pointers, with synthetic allocation and locks.
    src, base, end = struct.unpack_from("<III", rom, 0xa0120)
    v.require((src, base, end) == (0xfeeaa720, 0x4000, 0x1a770), "initialized data copy")
    offset = src - 0xfe000000
    r.cpu.mem_write(base, rom[offset:offset + end - base])
    task, old, dialog, window = 0x101000, 0x102000, 0x103000, 0x104000
    manager, lock = 0xda6c, 0x42
    r.store(manager, lock)
    r.store(manager + 8, old)
    r.cpu.mem_write(task, b"\xaa" * 24)
    r.store(window, r.load(0xdbd8))
    r.code = [(0xfe48ccfa, 0xfe48cef2), (0xfe61afa2, 0xfe61b01a),
              (0xfe61af00, 0xfe61af02)]
    take = (0xfe3f4328, (lock, 0), 0)
    give = (0xfe3f4330, (lock,), 0)
    handler = 0xfe4250cf
    # CreateDialogBox and CreateController both execute. Simulate the
    # window, subscriptions and delivery of the initial controller event.
    r.call(0xfe48ccfb, (0, 0, handler, 0x197, 0), dialog,
           (0xfe2bd6d0, (12, 1), 0), (0xfe2bd786, (1,), 0),
           (0xfe45e9a8, (0x110,), dialog), (0xfe61b3bc, (), 0), (0xfe61b3c2, (), 0),
           (0xfe4887f0, (0, 0, 10, 10), window),
           (0xfe2bd754, (1,), 0), (0xfe45e9a8, (24,), task), take, give,
           (0xfe61aef0, (task, 0x802, 0, 0), 0), (0xfe61b480, (old, task), 0),
           (0xfe2bd754, (0,), 0),
           (0xfe481b40, (None, dialog), 0x80), (0xfe30533e, (None, None, dialog), 0x90),
           (0xfe30b276, (0x197,), 0), (0xfe3f4530, (), 0), (0xfe481b8a, (), 0),
           (0xfe30b084, (dialog, 0x197), 0), (0xfe61b438, (), 0),
           (0xfe2bd786, (0,), 0), (0xfe2bd6d0, (12, 0), 0))
    v.require(r.load(manager + 8) == task and
              struct.unpack("<6I", r.cpu.mem_read(task, 24)) ==
              (0xfe48c779, dialog, old, r.load(manager + 16), 0, 0), "controller layout")
    v.require(r.load(dialog) == r.load(0xda9c) and r.load(dialog + 4) == window and
              r.load(dialog + 0x3c) == task and r.load(dialog + 0x64) == handler,
              "dialog identity, owner and callback")

    # Controller dispatch loads handler and private data from the task.
    r.code = [(0xfe61aef0, 0xfe61af20)]
    r.store(manager + 0x28, 1)
    r.call(0xfe61aef1, (task, 0x802, 0x22, 0x33), 1,
           (0xfe61b458, (task,), 0), (0xfe48c778, (dialog, 0x802, 0x22, 0x33), 1))
    v.require(r.load(manager + 0x28) == 0, "dispatch depth")

    # The real redraw and window routines run up to the drawing boundary.
    r.code = [(0xfe48cef2, 0xfe48cf40), (0xfe488f48, 0xfe488f7e)]
    for i in range(4):
        r.store(dialog + 0x18 + 4*i, i + 1)
    r.call("dialog_redraw", (dialog,), 0, (0xfe2bd786, (1,), 0),
           (0xfe4889fa, (window,), 0), (0xfe2bd786, (0,), 0))
    v.require(r.load(window + 4) == 1 and not any(r.cpu.mem_read(dialog + 0x18, 16)),
              "window update and cleared refresh region")
    r.call("dialog_redraw", (0,), 7, (0xfe54d084, (None, None, 0x219), 0))

    # DeleteController unlinks the task and invalidates its signature.
    r.code = [(0xfe61b01a, 0xfe61b0c8), (0xfe61af00, 0xfe61af02)]
    r.call(0xfe61b01b, (task,), 0, (0xfe2bd754, (1,), 0), take, give,
           (0xfe61aef0, (old, 0x800, 0, 0), 0),
           (0xfe45ea4c, (task,), 0), (0xfe2bd754, (0,), 0))
    v.require(r.load(manager + 8) == old and r.load(task + 12) == 0, "controller removal")
    print("PASS: dialog creation, controller stack, event dispatch, redraw and removal")


def check_liveview_error(r):
    # Reproduce an odd creation result in the Live View slot. It is
    # stored before the stock error branch and must never be dereferenced.
    r.code = [(0xfe395c6c, 0xfe395cbe)]
    r.store(0xff30, 0)
    r.call(0xfe395c6d, (), 5, (0xfe489162, (), 0), (0xfe396af4, (), 0),
           (0xfe6f6ed4, (), 0), (0xfe3f4530, (0x83, 3, 0xfe395e74, 0), 0),
           (0xfe48ccfa, (0, 0, 0xfe3945f5, 0x20, 0), 5),
           (0xfe3f4530, (0x83, 6, 0xfe395e90, 5), 0))
    v.require(r.load(0xff30) == 5, "Live View error slot")
    print("PASS: Live View creation failure and slot address")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = Replay(rom)
    replay.cpu.mem_map(0x4000, 0x21000, UC_PROT_READ | UC_PROT_WRITE)
    check_queue(replay)
    check_dialog(replay, rom)
    check_liveview_error(replay)
