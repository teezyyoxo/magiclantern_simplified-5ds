# SPDX-License-Identifier: GPL-2.0-or-later
"""V204. Compare the actual client and manager task wrappers."""
from test_services import Replay
from test_startup_address_views import COPIES
from test_startup_usb_client_gate import CLIENT
from test_startup_usb_manager_job import CREATE, JOB
from test_usb_replay import run, v

CLIENT_CREATE, WORKER = 0xfe3f4360, 0xfe4643c3
TASKS = [(CLIENT_CREATE, CLIENT_CREATE+4), (CREATE, CREATE+4), (0x227c, 0x229e),
         (0x203c, 0x20b0)]


def kernel(r):
    # Use the V74 ROM copy ranges and a separate synthetic task table.
    for index in (0, 1):
        source, lo, hi = COPIES[index]
        present = list(r.cpu.mem_regions())
        for page in range(lo & ~4095, hi, 4096):
            if not any(a <= page <= b for a, b, _ in present):
                r.cpu.mem_map(page, 4096)
        r.cpu.mem_write(lo, bytes(r.cpu.mem_read(0xfe000000+source, hi-lo)))
    for page in (0x4000, 0x5000, 0xb000):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    for word in (0x44d0, 0xbcd0, 0x46ec):
        r.store(word, 0)
    r.code = TASKS.copy()


def exercise(r):
    kernel(r)
    r.store(0x5c74, 4096)
    for veneer, entry, arg in ((CLIENT_CREATE, CLIENT+1, 0), (CREATE, WORKER, JOB)):
        for priority, size in ((24, 0), (25, 0), (26, 2048)):
            Replay.call(r, veneer, (0x110100, priority, size, entry, arg), 84,
                        (0x1c98, (entry, arg, 0, size or 4096, priority), 42),
                        (0x1c90, (42,), 0))


if __name__ == "__main__":
    run("v204", exercise, [], "384 task wrapper calls with three priorities and two stack settings")
