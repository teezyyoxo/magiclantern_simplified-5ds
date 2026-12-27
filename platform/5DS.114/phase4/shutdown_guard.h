/* SPDX-License-Identifier: GPL-2.0-or-later
 * EOS 5DS 1.1.4 V14. Preserve Canon's timer and transport ownership.
 * Only the original GUI callback can advance the sequence here.
 * V15 also defers dispatch and reserves this path for normal shutdown.
 */
enum { ABORT_GRACE_MS = 420, MAX_CHECKS = 16 };
static struct {
    u32 record, kind, state, task, queue, start, checks;
} watch;

#ifdef PRISM_5DS_V15
#include "deferred_post.h"
#endif
typedef u32 (*save_fn)(void);
typedef void (*restore_fn)(u32);
#ifdef PRISM_5DS_V16
#include "abort_wait.h"
#endif

/* FE0F2B3A requests 400 ms. FE46D934 adds 10 ms, and FE46D9CA
 * runs expiries on the 10 ms clock. Give the timer one extra tick.
 * Subtraction remains valid across the 32-bit millisecond wrap. */
static int waiting_for_timer(void)
{
    return watch.kind == 0x20 && WORD(0x5c98) - watch.start < ABORT_GRACE_MS;
}

/* Pure DryOS handle lookup, also used by Take/GiveSemaphore. Avoid
 * FE3F4258, whose public wrapper asserts on a stale handle and folds
 * negative counts (waiters) into zero. Read only the signed count.
 * IPCCom creates the ownership and completion objects at 1 and 0. */
static int transfer_idle(u32 owner_id, u32 done_id)
{
    typedef u32 (*lookup_fn)(u32);
    lookup_fn lookup = FN(lookup_fn, 0x80004da4);
    u32 pool = WORD(0x5d38);
    if (!pool || (pool & 3) || pool >= 0x40000000) return 0;
    u32 owner_sem = lookup(owner_id >> 1);
    u32 done_sem = lookup(done_id >> 1);
    return owner_sem && done_sem && owner_sem != done_sem &&
        WORD(owner_sem+8) == 1 && !WORD(done_sem+8) &&
        WORD(0xaf4c) == owner_id && WORD(0xaf50) == done_id;
}

/* 80008694 installs INT_LM_SM at IRQ 8A or CA. Read the same ready
 * bit as SendIPCMasterCommand (800088F0) only after identifying the
 * initialized PIO path. This is a sample, never a reservation or ACK. */
static int transfer_ready(void)
{
    u32 sem = WORD(0xaf4c), done = WORD(0xaf50);
    u32 line = WORD(0xb050), irq;
    if (line == 0xd4013020) irq = 0x8a;
    else if (line == 0xd4013030) irq = 0xca;
    else return 0;
    return sem && done && sem != done && !((sem | done) & 1) &&
        WORD(0xaf60) == 0x800088cb && WORD(0xb058) == 1 &&
        !WORD(0xaf70) && !WORD(0xaf74) && !WORD(0xaf7c) &&
        WORD(0x1a770 + 8*irq) == 0x8000864d &&
        transfer_idle(sem, done) && (WORD(0xd0034020) & 0x10);
}

/* Only discard a request previously seen alive in this queue slot.
 * Never direct a stale event at a replacement sequence. The abort
 * timer can post and retire its task while the display stays blocked. */
static int expired(void)
{
    int aborting = watch.kind == 0x20;
    u32 s = watch.state;
    if (WORD(aborting ? 0x4910 : 0x4908) != s ||
        (!aborting && (!WORD(0x4918) || WORD(0x4910) || WORD(0x490c)))) return 1;
#ifdef PRISM_5DS_V15
    /* FE0FCF20 deletes this queue before FE0FCF26 releases s.
     * The global abort pointer alone can still name retired memory. */
    if (!stage_queue()) return 1;
#endif
    return WORD(s) != 0xfee9336c || WORD(s+8) != watch.task ||
        WORD(s+12) != watch.queue || WORD(s+16) != 1 ||
        WORD(s+28) != (u32)aborting || WORD(s+32) != 0x8000;
}

#ifdef PRISM_5DS_V15
static int inspect_event(u32 address)
#else
static int defer_event(u32 address)
#endif
{
    struct gui_record hint = *(const volatile struct gui_record *)address;
    if (!shutdown_record(&hint)) return 0;
    if (watch.record != address || watch.kind != hint.param) {
        watch.record = 0;
        if (!wait_count || !idle_candidate() || !gui_stage(&hint)) return 0;
        u32 s = WORD(hint.param == 0x20 ? 0x4910 : 0x4908);
        if (!span(s, 36)) return 0;
        watch.state = s;
        watch.task = WORD(s+8);
        watch.queue = WORD(s+12);
#ifdef PRISM_5DS_V15
        if (!stage_queue()) return 0;
#endif
        watch.kind = hint.param;
        watch.start = WORD(0x5c98);
        watch.checks = 0;
        watch.record = address;
    }
    if (expired() || !idle_candidate() || !gui_stage(&hint)) return 0;
    if (++watch.checks >= MAX_CHECKS) return 0;
#ifndef PRISM_5DS_V15
    return wait_count < STALL_SLICES || waiting_for_timer() || !transfer_ready();
}
#else
    return 1;
}

static int defer_event(u32 address)
{
#ifdef PRISM_5DS_V16
    if (hold_abort(address)) return 1;
#endif
    /* Serialize only the local observations. The sender and the
     * real queue poll must run outside this section. */
    if (!watch.record && !WORD(0x4908) && !WORD(0x4910)) return 0;
    u32 saved = ((save_fn)0xfe3f4440)();
    int live = inspect_event(address);
    ((restore_fn)0xfe3f4448)(saved);
    return live && (wait_count < STALL_SLICES || waiting_for_timer() || !transfer_ready());
}

static int checked_expiry(void)
{
    u32 saved = ((save_fn)0xfe3f4440)();
    int done = expired();
    ((restore_fn)0xfe3f4448)(saved);
    return done;
}
#endif

static int quiet_sequence_log(void)
{
    /* FE3F4530 -> 268. Require the fast return for channel 0,
     * including the error level. Avoid formatting in the guard. */
    u32 p = WORD(0x549c);
    return !p || (span(p, 40) && (!WORD(p+12) || (WORD(p+36) & 255) > 6));
}

/* A real reply may resume the ordinary event loop between the first
 * observation and the poll. Only the exact watched slot can be stale. */
static int retired_event(u32 address, u32 kind)
{
#ifdef PRISM_5DS_V17
    if (media_hold.state) {
        /* A second lifecycle record cannot authorize a second send.
         * A different sequence invalidates the old pending work. */
        if (kind == 0x20 && WORD(0x4910) == media_hold.state) return 1;
        media_hold.state = 0;
    }
#endif
#ifdef PRISM_5DS_V16
    if (kind == 0x20 && abort_record == address) return retired_abort();
#endif
    if (watch.record != address || watch.kind != kind) return 0;
    watch.record = 0;
#ifdef PRISM_5DS_V15
    return checked_expiry();
#else
    return expired();
#endif
}

/* Canon's task and timer both reach FE0FCFF6. Without exclusion a
 * cancellation can clear 4908 between validation and FE0F2B46, or
 * two callbacks can both pass the mask test at FE0FD036. Keep mutex
 * acquisition and the readiness probe outside local IRQ exclusion.
 * Never send a second notification after attempting the original one. */
#ifdef PRISM_5DS_V29
static int current_delivery(void);
#endif
static int deliver_gui(const struct gui_record *e, u32 address)
{
    typedef int (*take_fn)(u32, u32);
    typedef int (*release_fn)(u32);
    typedef int (*notify_fn)(u32, u32, u32);
    if (watch.record != address || watch.kind != e->param) return 0;
    watch.record = 0;
#ifdef PRISM_5DS_V15
    if (checked_expiry()) return 1;
    /* A delayed abort timer can outlive a direct GUI completion.
     * Leave a live abort to Canon even after the grace interval. */
    if (e->param != 0x15) return 0;
#else
    if (expired()) return 1;
#endif
    u32 lock = WORD(0xda6c);
    if (wait_count < STALL_SLICES || !idle_candidate() || waiting_for_timer() ||
        !lock || (lock & 1) || !transfer_ready()) return 0;
    if (((take_fn)0xfe3f4328)(lock, 1)) {
#ifdef PRISM_5DS_V15
        return checked_expiry();
#else
        return expired();
#endif
    }
    int ready = transfer_ready();
    u32 saved = ((save_fn)0xfe3f4440)();
    u32 ctrl = WORD(0xda74), slot = 0;
    int handled = expired();
#ifdef PRISM_5DS_V15
    int held = 0;
#endif
    if (!handled && !saved && ready &&
#ifdef PRISM_5DS_V29
        current_delivery() &&
#endif
        quiet_sequence_log() && WORD(0xda6c) == lock && idle_candidate() &&
        ctrl == WORD(0xda74) && WORD(ctrl) == 0xfe6dd797 && !WORD(ctrl+4) &&
        !WORD(ctrl+8) && shutdown_record(e) && gui_stage(e) &&
        outstanding(&slot) == previous_message && slot == previous_slot
#ifdef PRISM_5DS_V15
        && (held = begin_post())
#endif
        ) {
        u32 cb = e->param == 0x15 ? 0xfe0f2b43 : 0xfe0f2a9d;
        ((notify_fn)cb)(0x8000, 0, WORD(0x4bac));
        handled = 1;
    }
    ((restore_fn)0xfe3f4448)(saved);
    ((release_fn)0xfe3f4330)(lock);
#ifdef PRISM_5DS_V15
    /* The awakened sequencer can run as soon as dispatch resumes. */
    if (held) end_post();
#endif
    return handled;
}
