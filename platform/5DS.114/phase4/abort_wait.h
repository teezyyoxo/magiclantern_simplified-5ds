/* SPDX-License-Identifier: GPL-2.0-or-later
 * 5DS.114 V16. CtrlSrv can outlive the abort sequence if the timer
 * wins. While the display is blocked leave the record with the GUI.
 * Never follow the published pointer on this path: it can survive free.
 */
static u32 abort_record, abort_state;
#ifdef PRISM_5DS_V17
static int abort_timer_clear(void);
static u32 observed_fm, observed_service;
#endif

static int hold_abort(u32 address)
{
    const volatile struct gui_record *e = (const volatile struct gui_record *)address;
    if (e->param != 0x20 || !shutdown_record(e)) return 0;
    u32 s = WORD(0x4910);
    if (!s) return 0;
    abort_record = address;
    abort_state = s;
#ifdef PRISM_5DS_V17
    /* FE46DA1A unlinks before FE46DA28 invokes. Even the first empty
     * list could have a callback in flight. Restrict recovery to an
     * observed busy-to-idle transition on the same abort service. */
    u32 saved = ((save_fn)0xfe3f4440)();
    u32 fm = WORD(0x50b0);
    observed_fm = 0;
    if (WORD(0x4910) == s && span(fm, 0x214) && WORD(fm+0x208) == 1 &&
        WORD(fm+0x210) == 1 && WORD(fm+4) && abort_timer_clear()) {
        observed_fm = fm;
        observed_service = WORD(fm+4);
    }
    ((restore_fn)0xfe3f4448)(saved);
#endif
    return 1;
}

/* Once the display really returns, identify the recipient independently
 * of the possibly retired state. Scan only the fixed-size DryOS task
 * pool, with interrupts enabled. The result is a hint for revalidation. */
static u32 abort_receiver(u32 s)
{
    u32 pool = WORD(0x467c), count = WORD(0x46b0);
    if (!span(s, 36) || !pool || (pool & 3) || count > 1024 ||
        pool >= 0x40000000u - 84*count) return 0;
    u32 match = 0;
    for (u32 i = 0; i < count; i++) {
        u32 t = pool + 84*i;
        if (WORD(t+12) == 0xfe0fce89 && WORD(t+16) == s &&
            *(volatile unsigned char *)(t+0x49) == 1) {
            if (match) return 0;
            match = t;
        }
    }
    return match;
}

/* FE46D9F6 traverses the expiry list through +4. A linked timer can
 * still call the same sequence. Treat an incomplete walk as ambiguous.
 * Absence cannot exclude a callback already unlinked at FE46DA1A. */
static int abort_timer_clear(void)
{
    const u32 head = 0x5ccc;
    u32 prev = head, p = WORD(head+4);
    for (unsigned i = 0; p != head && i < 32; i++) {
        if (!span(p, 32) || WORD(p) != prev || WORD(p+24) == 0xfe0f2a81) return 0;
        prev = p;
        p = WORD(p+4);
    }
    return p == head && WORD(head) == prev;
}

/* 80001632 resolves a task ID. 80005648 records wait type 4 and the
 * queue address. Require the exact waiting task on the ten-slot queue
 * before touching the sequence. A wake or an ambiguous identity vetoes
 * forwarding. No service call or dispatch while locally masked. */
#ifdef PRISM_5DS_V17
static int abort_waiting(u32 t, u32 s, const struct gui_record *event)
#else
static int abort_waiting(u32 t, u32 s)
#endif
{
    typedef u32 (*lookup_fn)(u32);
    u32 id = WORD(t+0x40);
    if (id >= 0x80000000 || FN(lookup_fn, 0x80001632)(id) != t ||
        WORD(t+12) != 0xfe0fce89 || WORD(t+16) != s ||
        *(volatile unsigned char *)(t+0x49) != 1 ||
        *(volatile unsigned char *)(t+0x4d) != 4 || WORD(0x4910) != s) return 0;

    u32 q = WORD(t+20), pool = WORD(0x5d50), count = WORD(0x46bc);
    if (!pool || (pool & 3) || count > 65535 || pool >= 0x40000000u - count*44 ||
        q < pool || q - pool >= count*44 || (q - pool) % 44 ||
        WORD(q) != t || WORD(q+4) != t || WORD(q+12) != 1 || WORD(q+16) != 10) return 0;
    /* FE31D76C clears busy after the callback. Preserve V16 read order. */
    u32 fm = WORD(0x50b0);
#ifdef PRISM_5DS_V17
    if (!span(fm, 0x214) || !abort_timer_clear()) return 0;
#else
    if (!span(fm, 0x214) || WORD(fm+0x208) || !abort_timer_clear()) return 0;
#endif
    u32 queue = WORD(s+12);
    return WORD(s+8) == id*2 && queue && !(queue & 1) &&
        FN(lookup_fn, 0x800052d2)(queue >> 1) == q &&
#ifdef PRISM_5DS_V17
        gui_stage(event);
#else
        gui_stage((const struct gui_record *)abort_record);
#endif
}

#ifdef PRISM_5DS_V17
#include "media_hold.h"
#else
static int retired_abort(void)
{
    u32 s = abort_state, t = abort_receiver(s);
    int live = 0;
    if (t) {
        u32 saved = ((save_fn)0xfe3f4440)();
        live = shutdown_record((const volatile struct gui_record *)abort_record) &&
            abort_waiting(t, s);
        ((restore_fn)0xfe3f4448)(saved);
    }
    abort_record = 0;
    return !live;
}
#endif
