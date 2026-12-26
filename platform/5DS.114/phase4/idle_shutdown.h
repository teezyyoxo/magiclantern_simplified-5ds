/* SPDX-License-Identifier: GPL-2.0-or-later
 * 5DS.114, V13. A GUI-only fallback for a stalled display on the idle
 * screen. No writes to Canon's state machine, display queue or media.
 */
enum { STALL_SLICES = 4 };
static u32 wait_count, previous_slot, previous_message;

/* Count only consecutive real timeouts for ONE unconsumed stock command.
 * A command change, normal event wake or new GUI dispatch starts over. */
static u32 outstanding(u32 *slot)
{
    u32 head = WORD(RING+0x10), tail = WORD(RING+0x28);
    if (head >= 32 || tail >= 32 || head != ((tail + 1) & 31) ||
        WORD(RING+0x18) != RING+0x68) return 0;
    u32 p = WORD(RING+0x68+4*head);
    if ((p & 3) || p < RING+0xe8 || p > RING+0x1400-12) return 0;
    if (WORD(p) == 3 && WORD(p+4) == 1 && !WORD(p+8)) {
        /* FE5BB2CA synchronization. */
    } else if (WORD(p) != 0x24 || p > RING+0x1400-0x310 ||
               WORD(p+4) != 0x13 || WORD(p+8) != 0x304 || WORD(p+12) != p+16)
        return 0;
    *slot = head;
    return p;
}

static void observe_wait(u32 rc)
{
    u32 slot = 0;
    u32 p = rc == 9 ? outstanding(&slot) : 0;
    if (!p || slot != previous_slot || p != previous_message) wait_count = 0;
    previous_slot = slot;
    previous_message = p;
    if (p && wait_count < STALL_SLICES) wait_count++;
}

/* FE0FCF2C layout, with the initial data tables at 4938 and 4980.
 * In the abort sequence, Canon must already have advanced past the file
 * manager stage. Reject mismatched sequence state. */
static int gui_stage(const struct gui_record *e)
{
    int aborting = e->param == 0x20;
    u32 state = WORD(aborting ? 0x4910 : 0x4908);
    u32 table = aborting ? 0x4980 : 0x4938;
    u32 row = table + (aborting ? 12 : 0);
    /* FE0F2BC6 / FE0F3192 convert AUTO_POWEROFF to bLockOff. */
    if (!span(state, 36) || WORD(0x490c) || WORD(e->obj+8) != !!WORD(0x4920) ||
        (aborting && WORD(0x492c) != 0x8000) ||
        (!aborting && (WORD(0x4918) != 1 || WORD(0x4910)))) return 0;
    return WORD(state) == 0xfee9336c && WORD(state+4) == 0xfee957fe &&
        WORD(state+12) && !(WORD(state+12) & 1) && WORD(state+16) == 1 &&
        WORD(state+20) == table && WORD(state+24) == (aborting ? 2u : 3u) &&
        WORD(state+28) == (u32)aborting && WORD(state+32) == 0x8000 &&
        WORD(row) == 0x8000 && WORD(row+4) == (aborting ? 0xfe0f30f7u : 0xfe0f2d8bu) &&
        WORD(row+8) == 0x8000 && WORD(aborting ? 0x4910 : 0x4908) == state;
}

static int idle_candidate(void)
{
    /* No recording, pending idle callback, history timer or controller
     * dispatch. Match the root installed by FE6E3286, with no dialog. */
    return WORD(0x7384) == 1 && !WORD(0x7008) && WORD(0xd2b4) == 0x17 &&
        !WORD(0xd2cc) && !WORD(0xd2d0) && !WORD(0xda94) &&
        WORD(0xda74) == WORD(0xd2a0) && span(WORD(0xda74), 24);
}

#ifdef PRISM_5DS_V14
#include "shutdown_guard.h"
#else
static int finish_idle_gui(const struct gui_record *e)
{
    typedef int (*take_fn)(u32, u32);
    typedef int (*release_fn)(u32);
    typedef void (*notify_fn)(u32, u32, u32);
    u32 lock = WORD(0xda6c);
    if (wait_count < STALL_SLICES || !idle_candidate() || !lock || (lock & 1) ||
        ((take_fn)0xfe3f4328)(lock, 1)) return 0;
    u32 ctrl = WORD(0xda74), slot = 0;
    int ok = WORD(0xda6c) == lock && idle_candidate() && ctrl == WORD(0xda74) &&
        WORD(ctrl) == 0xfe6dd797 && !WORD(ctrl+4) && !WORD(ctrl+8) &&
        shutdown_record(e) && gui_stage(e) &&
        outstanding(&slot) == previous_message && slot == previous_slot;
    if (ok) {
        /* Use the original producer's GUI callback, as in FE12B388 and
         * FE12B342. Never also send this event to CtrlSrv. The idle
         * controller would otherwise wait for TurnOffDisplay at FE462638.
         * Do not signal the display semaphore or touch its live frame. */
        u32 cb = e->param == 0x15 ? 0xfe0f2b43 : 0xfe0f2a9d;
        ((notify_fn)cb)(0x8000, 0, WORD(0x4bac));
    }
    ((release_fn)0xfe3f4330)(lock);
    return ok;
}
#endif
