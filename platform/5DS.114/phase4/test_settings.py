"""Linked 5DS configuration and read-only module discovery on simulated drives."""
import gc
import struct
from unicorn import UC_PROT_READ, UC_PROT_WRITE

from test_worker import context, expect_name, inputs, intercept, probe, v, SERVICES, FAIL, DIR

DMA, FILE, PATH = 0x40500000, 0x70000, 0x105000
VALID = b"# settings\r\nmenu.upside.down = 1\r\nunknown = 7\nmenu.first\t= -2"


def settings(data, body=None, status=0, fault="", drive="A", entries=(), expected=0):
    r, s = context(*data), data[2]
    r.cpu.mem_map(DMA, 0x5000, UC_PROT_READ | UC_PROT_WRITE)
    alloc, free = s["__mem_malloc"], s["__mem_free"]
    intercept(r, (alloc, free))
    r.call(s["_find_ml_card"], (), 1, *probe(r, drive, ""), limit=20000)
    calls = []

    def service(name, args, result):
        calls.append((SERVICES[name][0], args, result))

    path = drive + ":/ML/SETTINGS/magic.cfg"

    def stat(addr, out):
        if body is not None:
            r.store(out, len(body))
        return expect_name(r, path, 0 if body is not None else FAIL)(addr)

    def transfer(fd, ptr, count):
        if fault == "read":
            return FAIL
        n = count - (fault == "short")
        r.cpu.mem_write(ptr, body[:n])
        return n

    service("_FIO_GetFileSize", (None, None), stat)
    if body and len(body) <= 16384:
        calls.append((alloc, (len(body) + 1, 3), 0 if fault == "alloc" else DMA))
        if fault != "alloc":
            service("_FIO_OpenFile", (None, 0o10000),
                    expect_name(r, path, FAIL if fault == "open" else FILE))
            if fault != "open":
                service("_FIO_ReadFile", (FILE, DMA, len(body)), transfer)
                service("FIO_CloseFile", (FILE,), 0)
            calls.append((free, (DMA,), 0))

    def entry(index):
        def emit(addr, out):
            if not index:
                expect_name(r, drive + ":/ML/MODULES/", 0)(addr)
            if index >= len(entries):
                return FAIL
            name, mode = entries[index]
            r.store(out, mode)
            r.cpu.mem_write(out + 16, name.ljust(128, b"\0"))
            return DIR if not index else 0
        return emit

    service("_FIO_FindFirstEx", (None, None), entry(0))
    if entries:
        for i in range(1, min(len(entries) + 1, 128)):
            service("FIO_FindNextEx", (DIR, None), entry(i))
        service("FIO_FindClose", (DIR,), 0)
    r.call(s["config_load"], (), None, *calls, limit=500000)
    info = struct.unpack("<4I", r.cpu.mem_read(s["startup_inventory"], 16))
    v.require(info == (status, min(128, len(entries)), expected, int(len(entries) >= 128)),
              f"inventory {info}")
    first, = [r.load(p + 4) for p in range(s["_config_vars_start"], s["_config_vars_end"], 16)
              if r.cpu.mem_read(r.load(p), 11) == b"menu.first\0"]
    v.require(r.load(first) == ((-2 if status == 1 else -10) & FAIL)
              and r.load(s["menu_upside_down"]) == (status == 1), "atomic menu settings")
    v.require(not r.load(s["config_autosave"]), "autosave")
    r.call(s["config_save"], (), None)
    r.call(s["config_save_at_shutdown"], (), None)


def no_writes(data):
    r, s = context(*data), data[2]
    r.cpu.mem_write(PATH, b"B:/ML/SETTINGS/magic.cfg\0")
    for mode in (1, 2, 0o100, 0o1000, 0o2000, 0o10002, FAIL):
        r.call(s["FIO_OpenFile"], (PATH, mode), 0)
    for k in ("FIO_CreateFile", "FIO_CreateFileOrAppend"):
        r.call(s[k], (PATH,), 0)
    for k in ("FIO_RemoveFile", "FIO_CreateDirectory"):
        r.call(s[k], (PATH,), FAIL)
    r.call(s["FIO_WriteFile"], (FILE, PATH, 8), FAIL)


if __name__ == "__main__":
    data = inputs()
    settings(data)
    items = [(b"abc.mo", 0), (b"TEST.MO", 32), (b"a.mo", 16), (b"LOADING.LCK", 0),
             (b"_demo.mo", 0), (b".mo", 0), (b"123456789.mo", 0), (b"a" * 128, 0)]
    settings(data, VALID, 1, drive="B", entries=items, expected=2)
    settings(data, VALID, 1, entries=[(b"test.mo", 0)] * 129, expected=128)
    for bad in (b"", b"a" * 16385, VALID + b"\0", VALID + b"\nmenu.first=-9",
                VALID + b"x", b"menu.upside.down=2", b"menu.first=-11", b"no delimiter"):
        settings(data, bad, 2)
        gc.collect()
    for fault in ("alloc", "open", "short", "read"):
        settings(data, VALID, 3, fault)
    no_writes(data)
    print("PASS: read-only menu settings, rollback, 128-entry module limit and FileIO write rejection")
