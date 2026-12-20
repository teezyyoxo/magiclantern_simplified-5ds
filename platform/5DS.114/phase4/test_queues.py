"""Replay 5DS.114 queue, semaphore and recursive lock veneers with a synthetic kernel."""
from check_platform import VENEERS
from test_application import inputs, v
from test_dispatch import machine

NAME, BUF, OUT, ID = 0x105000, 0x106000, 0x107000, 0x10021
HANDLE = ID << 1
ASSERT = (0x1da4, (), 0)


def run(rom):
    r = machine(rom)
    r.store(0x44d0, 0)
    r.store(0xbcd0, 0)
    r.cpu.mem_write(NAME, b"menu_redraw_mq\0")
    r.code = [(0x2f64, 0x2fea), (0x304c, 0x30d8), (0x31a0, 0x31d6),
              (0x19b6, 0x1a60), (0x32bc, 0x332c), (0x338a, 0x33ea)]

    def call(service, args, expected, *kernel):
        veneer = VENEERS[service][0]
        r.code.append((veneer, veneer + 4))
        r.call(veneer, args, expected, *kernel)
        r.code.pop()

    # A one-slot queue owns one word. The API shifts a kernel ID by one.
    call("msg_queue_create", (NAME, 1), HANDLE, (0x1b90, (4,), BUF),
         (0x1b88, (1, BUF, 0, NAME), ID))
    call("msg_queue_create", (NAME, 1), 5, (0x1b90, (4,), 0), ASSERT)
    call("msg_queue_create", (NAME, 1), 5, (0x1b90, (4,), BUF),
         (0x1b88, (1, BUF, 0, NAME), -1), ASSERT, (0x1b80, (BUF,), 0))
    for result, status in ((0, 0), (-2, 13)):
        call("msg_queue_post", (HANDLE, 1), status, (0x1b60, (ID, 1, 0, 0x8000cb1c), result))

    def verify_time(ptr, ms):
        if ms:
            v.require((r.load(ptr), r.load(ptr + 4)) == (ms // 1000, ms % 1000 * 1000000),
                      "DryOS seconds and nanoseconds")
        else:
            v.require(ptr == 0, "infinite wait")

    for ms in (0, 50, 200, 500, 1250):
        for result, status in ((0, 0), (-2, 9), (-4, 11)):
            def receive(handle, out, flags, timeout):
                verify_time(timeout, ms)
                if not status:
                    r.store(out, 1)
                return result

            def wait(handle, timeout):
                verify_time(timeout, ms)
                return result

            r.store(OUT, 0xdeadbeef)
            call("msg_queue_receive", (HANDLE, OUT, ms), status,
                 (0x1b68, (ID, OUT, 0, None), receive))
            v.require(r.load(OUT) == (0xdeadbeef if status else 1), "queue result word")
            call("take_semaphore", (HANDLE, ms), status, (0x1ce0, (ID, None), wait))
            call("AcquireRecursiveLock", (HANDLE, ms), status, (0x1b48, (ID, None), wait))

    call("give_semaphore", (HANDLE,), 0, (0x1cd8, (ID,), 0))
    call("ReleaseRecursiveLock", (HANDLE,), 0, (0x1b40, (ID,), 0))
    for invalid in (0, 5):
        call("msg_queue_post", (invalid, 1), 7, ASSERT)
        call("msg_queue_receive", (invalid, OUT, 50), 7, ASSERT)
        call("take_semaphore", (invalid, 50), 7, ASSERT)
        call("AcquireRecursiveLock", (invalid, 50), 7, ASSERT)
        call("ReleaseRecursiveLock", (invalid,), 7, ASSERT)
    print("PASS: stock DryOS queue creation and cleanup, shifted IDs, waits, return codes and invalid handles")


if __name__ == "__main__":
    run(inputs()[0])
