"""Replay the 5DS startup font loader with real RBF files and simulated FileIO."""
import gc
import struct
from pathlib import Path

from unicorn import UC_PROT_READ, UC_PROT_WRITE

from test_worker import context, expect_name, inputs, intercept, v, worker, FAIL, SERVICES

FONTS = Path(__file__).resolve().parents[3] / "data" / "fonts"
NAMES = ("term12", "term20", "argnor23", "argnor28", "argnor32")
HANDLE, BASE, DMA = 0x50000, 0x500000, 0x40500000


def replay(data, failure=None, drive="B", base=BASE):
    r, s = context(*data), data[2]
    alloc, free = s["__mem_malloc"], s["__mem_free"]
    intercept(r, (alloc, free))
    r.cpu.mem_map(base, 0x50000, UC_PROT_READ | UC_PROT_WRITE)
    r.cpu.mem_map(DMA, 0x6000, UC_PROT_READ | UC_PROT_WRITE)
    calls, complete = [], []

    def service(key, args, result):
        calls.append((SERVICES[key][0], args, result))

    def release(*ptrs):
        calls.extend((free, (p,), 0) for p in ptrs)

    def stage(index, name, error):
        # Fail in the fifth font to check cleanup of the first four as well.
        b = bytearray((FONTS / (name + ".rbf")).read_bytes())
        path = drive + ":/ML/FONTS/" + name + ".RBF"
        obj = base + index * 0x10000
        table, label = obj + 0x200, obj + 0x190
        if error == "magic":
            b[0] ^= 1
        if error in ("height", "first", "last", "offset", "size"):
            offset, value = {"height": (80, 0), "first": (88, -1), "last": (92, 256),
                             "offset": (104, 100), "size": (72, 0x7fffffff)}[error]
            struct.pack_into("<i", b, offset, value)
        if error == "width":
            b[116] = 255

        def stat(addr, out):
            r.store(out, len(b))
            return expect_name(r, path, FAIL if error == "missing" else 0)(addr)

        service("_FIO_GetFileSize", (None, None), stat)
        if error == "missing":
            return
        calls.append((alloc, (392, 0), 0 if error == "object" else obj))
        if error == "object":
            return
        service("_FIO_OpenFile", (None, 0o10000), expect_name(r, path, FAIL if error == "open" else HANDLE))
        if error == "open":
            return release(obj)

        def read(part, buf):
            calls.append((alloc, (len(buf), 3), 0 if error == part + "_oom" else DMA))
            if error == part + "_oom":
                return False

            def transfer(fd, ptr, count):
                n = count - (error == part + "_short")
                r.cpu.mem_write(ptr, bytes(buf[:n]))
                return n

            service("_FIO_ReadFile", (HANDLE, DMA, len(buf)), transfer)
            release(DMA)
            return error != part + "_short"

        def close():
            service("FIO_CloseFile", (HANDLE,), 0)

        if not read("header", b[:116]) or error in ("magic", "height", "first", "last", "offset", "size"):
            close()
            return release(obj)
        calls.append((alloc, (len(b) - 244, 0), 0 if error == "table" else table))
        if error == "table":
            close()
            return release(obj)
        ok = read("widths", b[116:244]) and error != "width" and read("glyphs", b[244:])
        close()
        if ok:
            calls.append((alloc, (len(name) + 1, 0), 0 if error == "name" else label))
        if not ok or error == "name":
            return release(table, obj)
        complete.append((table, obj, label))

    for i, name in enumerate(NAMES):
        stage(i, name, failure if i == 4 else None)
    if failure:
        for ptrs in reversed(complete):
            release(*ptrs)
    result = int(not failure)
    worker(data, dirs=drive, fonts=bool(result), font_io=(r, calls))
    r.call(s["_load_fonts"], (), result)  # idempotent, including failure
    v.require(r.load(s["dyn_fonts"]) == result * 5, "published font count")
    entries = r.cpu.mem_read(s["font_dynamic"], 8 * 12)
    if failure:
        v.require(not any(entries), "partially published font")
        return
    for i in range(8):
        j = min(i, 4)
        table, obj, label = complete[j]
        b = (FONTS / (NAMES[j] + ".rbf")).read_bytes()
        expected = (struct.unpack_from("<I", b, 80)[0], b[132], obj)
        v.require(struct.unpack_from("<3I", entries, i * 12) == expected, "font metrics")
        v.require(r.load(obj + 380) == table and r.cpu.mem_read(table, len(b) - 244) == b[244:],
                  "glyph bytes")
        expect_name(r, NAMES[j], 0)(label)
    return r


if __name__ == "__main__":
    data = inputs()
    for slot in "AB":
        replay(data, drive=slot)
    for fault in ("missing", "open", "object", "table", "name", "header_oom", "widths_oom",
                  "glyphs_oom", "header_short", "widths_short", "glyphs_short", "magic",
                  "height", "size", "first", "last", "offset", "width"):
        replay(data, fault)
        gc.collect()
    print("PASS: five bundled RBF fonts on CF and SD, fallback metrics, 18 failure and cleanup cases")
