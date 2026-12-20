"""Exercise the ordinary 5DS menu tasks on the private ML canvas."""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from test_callbacks import Callbacks
from test_delivery import Events, GUI, MODE, TERMINATE, word
from test_display import FRAME, SIZE, install_fonts, preview
from test_tasks import LOCK, MENU, QUEUES, UNLOCK
from test_worker import context, inputs, v

UI = "menu_task"


class Menu(Events):
    depth = 0
    busy = 0
    fail_release = False
    counters = None

    def start(self, data):
        self.subscribe(data)
        install_fonts(data, self)
        # Use the same stock cached RTC path as test_clock. A fixed
        # day exercises both the startup warning and acknowledgement.
        self.code.append((0xfe460fa0, 0xfe461008))
        self.cpu.mem_write(0x22918, struct.pack("<10i", 0, 0, 12, 20, 11, 126, 0, 353, 0, 0))
        self.tick()
        for name in (UI, MENU):
            self.advance(name)
            self.check_wait(name, 500)
        v.require(not self.shown() and not self.held and not self.pending_words,
                  "initial menu state")

    def respond(self, pc, a, b, c, d):
        # debug_menu_init registers entries on the menu task's first turn.
        if self.active and self.active.name == UI and pc in (self.s["__mem_malloc"], self.s["memset"]):
            v.require(not self.locked and not self.batch[UI].saved, "late menu allocation")
            if pc == self.s["memset"]:
                v.require((a, c) == self.allocations[-1], "menu allocation clear")
            return Callbacks.respond(self, pc, a, b, c, d)
        if self.active and self.active.name == MENU:
            if pc == self.s["__mem_malloc"]:
                # The first menu flags reload computes the Recent tab from
                # the registered entries using a temporary array of floats.
                v.require(self.depth and not self.counters and a == 30 * 4, "usage counters")
                self.counters = Callbacks.respond(self, pc, a, b, c, d)
                return self.counters
            if pc == self.s["__mem_free"]:
                v.require(self.depth and a == self.counters, "usage counter free")
                self.counters = None
                return Callbacks.respond(self, pc, a, b, c, d)
        if pc == 0xfe3f44e8 and b == 0x22918:
            v.require(c == 40, "calendar copy")
            self.cpu.mem_write(a, bytes(self.cpu.mem_read(b, c)))
            return a
        if self.active and self.active.name == MENU and pc in (LOCK, UNLOCK):
            v.require(a == 0x120, "menu drawing lock")
            if pc == LOCK:
                v.require(b == (0 if self.depth else 20), "unbounded first acquisition")
                if self.locked:
                    self.busy += 1
                    return 9
                self.depth += 1
            else:
                v.require(self.depth > 0, "extra menu unlock")
                self.depth -= 1
                if not self.depth and self.fail_release:
                    return 7
            return 0
        return super().respond(pc, a, b, c, d)

    def paint(self):
        self.advance(MENU, limit=18000000)
        self.check_wait(MENU, 500)
        v.require(not self.depth and not self.held and not self.counters, "menu lock leak")

    def pixels(self):
        v.require(self.load(self.valid) and not self.load(self.dirty) and
                  self.owns and self.load(self.frame) == FRAME, "invalid menu frame")
        return bytes(self.cpu.mem_read(FRAME, SIZE))

    def key(self, key, handler="handle_ml_menu_keys"):
        address = 0x10b000
        self.cpu.mem_write(address, struct.pack("<4I", 0, key, 0, 0))
        return self.invoke(handler, address)

    def shown(self):
        return self.invoke("gui_menu_shown")


def check_pending(data):
    r = context(*data, replay_type=Menu)
    r.start(data)
    r.invoke("menu_redraw")
    r.send(GUI, word(0))
    v.require(r.posts == [(QUEUES[MENU], False)], "property delivery lost queue history")
    r.advance(MENU)
    v.require(not r.pending_words and not r.owns, "closed menu drew")
    r.invoke("gui_open_menu")
    v.require(r.signals[r.batch[UI].wait[1]] == 1 and not r.shown(), "menu wakeup")
    r.send(TERMINATE, word(0))
    for name in (UI, MENU):
        r.advance(name)
        v.require(r.batch[name].exited, "menu survived shutdown")
    v.require(not r.shown() and not r.pending_words, "cancelled entry ran")
    print("PASS: closed menu, independent queue history and shutdown before entry")


def transition(r, opening):
    """Run both menu tasks halfway through the renderer's locked conversion."""
    def interrupt(r):
        if opening:
            r.invoke("gui_open_menu")
            r.invoke("gui_open_menu")
        else:
            v.require(r.key(0x06) == 0, "MENU not consumed")
            r.invoke("gui_stop_menu")
        r.advance(UI)
        r.check_wait(UI, 500)
        v.require(r.shown() == opening and r.pending_words == {QUEUES[MENU]: 1},
                  "menu request or queue")
        if not opening:
            v.require(r.posts[-1] == (QUEUES[MENU], True), "close missed full queue")
        r.paint()  # bounded lock request must fail while conversion owns it

    before = r.busy
    r.interleave(interrupt)
    v.require(r.busy == before + 1 and not r.pending_words, "busy menu painter")
    r.tick()
    v.require(r.load(r.dirty) and not r.load(r.valid), "published before menu retry")
    r.paint()  # timeout with no queued message must recover the transition
    r.tick()
    v.require(r.load(r.valid) and not r.load(r.dirty), "unpublished menu retry")


def check_active(data):
    r = context(*data, replay_type=Menu)
    r.start(data)
    r.invoke("bmp_fill", 8, 0, 0, 8, 1)
    transition(r, True)
    warning = r.pixels()
    gallery = {"warning": warning}
    v.require(any(warning) and not r.load(r.s["beta_warn"]), "missing startup warning")
    # Pass synthetic ML events directly to the linked handlers. There is
    # no injection into the Canon queue or claim of physical button capture.
    v.require(r.key(0x04) == 0 and r.load(r.s["beta_warn"]) == 20, "SET on warning")
    r.paint()
    r.tick()
    gallery["help"] = r.pixels()
    v.require(gallery["help"] != warning, "Help tab")
    for key in (0x03, 0x1d):  # wheel right to Shoot, Q for Shoot Preferences
        v.require(r.key(key) == 0, "menu navigation")
        r.paint()
        r.tick()
        v.require(r.load(r.valid), "missing menu frame")
    gallery["shoot-preferences"] = r.pixels()
    v.require(sha256(gallery["shoot-preferences"]).hexdigest() ==
              "cc5903b647a4e8877895391ad3b0c4ef8b057af493be180d027f4266e05b98b3",
              "Shoot Preferences pixels")
    v.require(r.key(0x06) == 0 and r.shown(), "MENU did not return to Shoot")
    r.paint()
    r.tick()
    gallery["shoot"] = r.pixels()
    v.require(sha256(gallery["shoot"]).hexdigest() ==
              "172d94f80cd688b6cde67507d11aeeb71f8d8c2261ec31bcbb887257707003a8",
              "Shoot tab pixels")
    for tab, digest in (
        ("focus", "51b090e4b519216916df7873307c9cef8f2aabf0a074269be615b227d1de2b54"),
        ("prefs", "a4aec56b629787842e9bef176a280d40f151ece779c157d32e788b90aec1b88e"),
    ):
        v.require(r.key(0x03) == 0, "wheel")
        r.paint()
        r.tick()
        gallery[tab] = r.pixels()
        v.require(sha256(gallery[tab]).hexdigest() == digest, tab + " pixels")
    transition(r, False)
    gallery["closed"] = r.pixels()
    v.require(not r.shown() and not any(gallery["closed"]), "stale menu pixels")
    print("PASS: locked entry and exit, warning, Help, Shoot, submenu, Focus, Prefs and transparent return")
    return gallery


def check_dismissal(data):
    r = context(*data, replay_type=Menu)
    r.start(data)
    r.invoke("gui_open_menu")
    r.invoke("gui_stop_menu")
    r.advance(UI)
    v.require(not r.shown() and not r.pending_words, "cancelled open")
    for cause in ("shutter", "screen", "mode", "playback", "warning"):
        r.send(GUI, word(0))
        v.require(r.key(0x0d, "handle_ml_menu_erase") == 0, "synthetic erase event")
        r.advance(UI)
        r.paint()
        v.require(r.shown(), "reopen")
        if cause == "shutter":
            r.store(0x5d8c, 1)
        elif cause == "screen":
            r.screen(False)
        elif cause == "mode":
            r.send(MODE, word(3))
        else:
            r.send(GUI, word(1 if cause == "playback" else 2))
        r.advance(UI)  # timeout detects dismissal
        r.advance(UI)  # signal consumed
        r.paint()
        v.require(not r.shown() and not r.pending_words and
                  set(r.cpu.mem_read(r.canvas, SIZE // 4)) == {3}, f"stale canvas after {cause}")
        if cause != "mode":
            r.invoke("gui_open_menu")
            r.advance(UI)
            v.require(not r.shown() and not r.pending_words, f"opened during {cause}")
        r.store(0x5d8c, 0)
        r.screen(True)
    r.send(GUI, word(0))
    r.invoke("gui_open_menu")
    r.advance(UI)
    r.paint()
    r.interleave(lambda r: r.send(TERMINATE, word(0)))
    for name in (UI, MENU):
        r.advance(name)
        v.require(r.batch[name].exited, "menu task exit")
    v.require(not r.shown() and not r.owns and not r.load(r.frame), "shutdown with open menu")
    print("PASS: reversal, half-shutter, display loss, mode change, playback, GUI warning and shutdown")


def check_paint_failures(data):
    r = context(*data, replay_type=Menu)
    r.start(data)
    r.store(r.s["menu_redraw_blocked"], 1)
    r.invoke("gui_open_menu")
    r.advance(UI)
    r.paint()
    r.tick()
    v.require(r.invoke("eos5ds_menu_pending") and not r.owns, "paint blocked")
    r.store(r.s["menu_redraw_blocked"], 0)
    r.paint()
    r.tick()
    v.require(any(r.pixels()), "deferred repaint")
    r.invoke("gui_stop_menu")
    r.advance(UI)
    r.fail_release = True
    r.advance(MENU)
    r.tick()
    v.require(r.batch[MENU].exited and r.invoke("eos5ds_menu_pending") and
              not r.load(r.valid), "converted after unknown bitmap lock ownership")
    print("PASS: blocked repaint recovery and failed unlock stops publication")


def save_gallery(directory, gallery):
    directory.mkdir()
    for name, pixels in gallery.items():
        preview(directory / (name + ".png"), pixels)
        print(name, sha256(pixels).hexdigest())
    # Expose transparency in readers that use a black background. This
    # visualization is separate from the unmodified, all-zero closed PNG.
    from test_display import H, W
    tile = (b"\x33\x38\x3e\xff", b"\x45\x4b\x52\xff")
    inspection = bytearray(gallery["closed"])
    for i in range(H * W):
        if not inspection[i * 4 + 3]:
            y, x = divmod(i, W)
            inspection[i * 4:i * 4 + 4] = tile[(x // 20 + y // 20) % 2]
    preview(directory / "closed-grid.png", inspection)


if __name__ == "__main__":
    data = inputs()
    check_pending(data)
    gallery = check_active(data)
    check_dismissal(data)
    check_paint_failures(data)
    if len(sys.argv) > 3:
        v.require(len(sys.argv) == 5 and sys.argv[3] == "--gallery", "expected --gallery NEW_DIRECTORY")
        save_gallery(Path(sys.argv[4]), gallery)
