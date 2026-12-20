"""Run the 5DS.114 assertion and formatted console path with a RAM-only sink."""
from hashlib import sha256
from pathlib import Path
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC

from run_fixture import read_image
from test_dispatch import machine
from test_services import FAIL
from verify import v

STREAM, BUF, FMT, MSG = 0x1b570, 0x110000, 0x111000, 0x112000
LOCK = (0xfe3f4358, (0x1234, 0), 0)
UNLOCK = (0xfe3f4388, (0x1234,), 0)


def reset_stream(r, flags=0x22):
    r.cpu.mem_write(BUF, b"\xa5" * 1024)
    r.store(STREAM, 1024)
    r.store(STREAM + 4, BUF)
    r.store(STREAM + 8, BUF)
    r.store(STREAM + 16, (1 << 16) | flags)  # fd 1, synthetic stream flags
    r.store(STREAM + 20, 0x1234)


def flush(r, expected, error=False):
    def write(fd, addr, size):
        v.require(r.cpu.mem_read(addr, size) == expected, "console bytes")
        v.require(r.cpu.mem_read(addr + size, 1) == b"\xa5", "output overrun")
        return FAIL if error else size
    return LOCK, UNLOCK, LOCK, (0xfe310b26, (1, BUF, len(expected)), write), UNLOCK


def check_debug(r, elf):
    entry, base, image = read_image(elf)
    r.cpu.mem_write(base, image)
    r.cpu.mem_protect(base, 0x10000, UC_PROT_READ | UC_PROT_EXEC | UC_PROT_WRITE)
    r.cpu.mem_map(0x1b000, 0x1000, UC_PROT_READ | UC_PROT_WRITE)
    r.code = [
        (base, base + len(image)),
        # vsnprintf veneer and bounded formatter
        (0x1d70, 0x1d74), (0x8000704c, 0x80007290),
        # Console, format and flush wrappers
        (0xfe465788, 0xfe4657a8), (0xfe127850, 0xfe127884),
        (0xfe1277d4, 0xfe1277fa), (0xfe12783e, 0xfe127848),
        # Format parsing, string conversion and length
        (0xfe3f42b0, 0xfe3f42b4), (0x80002f3c, 0x8000325a),
        (0x80002720, 0x80002770), (0x80002e4c, 0x80002f3c),
        (0x80002c92, 0x80002c96), (0x80002a1c, 0x80002a4e),
        (0x80003336, 0x800033a2), (0x800032d8, 0x800032dc),
        (0x80007034, 0x80007038), (0xfe48b700, 0xfe48b714),
        # Stream write callback and buffer flush, stopping at the fd backend
        (0xfe2d0c4c, 0xfe2d0cbc), (0xfe2d0a04, 0xfe2d0a40),
    ]
    r.cpu.mem_write(FMT, b"%s/%s/%s/%s\0")
    r.cpu.mem_write(MSG, b"ABCD\0")
    args = (FMT, MSG, MSG + 1, MSG + 2, MSG + 3)
    data = b"ABCD/BCD/CD/D"
    reset_stream(r, flags=0)
    r.call("uart_printf", args, FAIL, LOCK, UNLOCK)
    for error in (False, True):
        reset_stream(r)
        # A failed write marks a stream error but printf still returns its count.
        r.call("uart_printf", args, len(data), *flush(r, data, error), limit=5000)
        v.require(bool(r.load(STREAM + 16) & 8) == error, "flush error flag")
    print("PASS: register and stack arguments, closed stream, flush and write failure")

    for message in (b"100% %s", b"x" * 600):
        reset_stream(r)
        r.cpu.mem_write(MSG, message + b"\0")
        body = (b"ML ASSERT:\n" + message +
                b"\nat test.c:27 (sample), task fixture\nlv:1 mode:3\n\n")[:511]
        expected = b"[SJE] ml_assert_msg: " + body
        space = 512 - len(body) if len(body) < 511 else 0
        r.call(entry, (MSG,), space, *flush(r, expected), limit=30000)
    print("PASS: ML assertion, literal percent signs, 511-byte limit and trace space")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    check_debug(machine(rom), Path(sys.argv[2]))
