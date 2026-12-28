/* SPDX-License-Identifier: GPL-2.0-or-later
 * EOS 5DS 1.1.4 only. Cooperative receive during a GUI-owned display wait.
 * The original sender retains its semaphore, packet and completion test.
 */
#ifndef PRISM_5DS_PASSIVE
#error V12 requires passive composition
#endif

enum { RING = 0xbff00400u, ORIGINAL_WAIT = 0xfe1e3125u,
       RECORDS = 0x1c7f0, SLOTS = 1025, SAVED = 64, SLICE_MS = 50 };

struct gui_record { u32 type, param, obj, arg; };
_Static_assert(sizeof(struct gui_record) == 16, "FE12B1B8 event");
static struct gui_record backlog[SAVED];
static u32 first, used, stop_pending, in_service;
static volatile u32 owner, queue_id, flag_id;
extern void ml_gui_main_task(void);

typedef u32 (*wait_fn)(u32);
typedef u32 (*wait_flag_fn)(u32, u32, u32);
typedef u32 (*clear_flag_fn)(u32, u32);
typedef u32 (*try_receive_fn)(u32, struct gui_record **);

static int shutdown_record(const volatile struct gui_record *e)
{
    if (e->type != 3 || e->arg) return 0;
    u32 p = e->param, obj = e->obj;
    if (p == 0x15 && obj == 0x1c314) {
        if (WORD(obj) != 0xfe0f2b43) return 0;
    } else if (p == 0x20 && obj == 0x20800) {
        if (WORD(obj) != 0xfe0f2a9d) return 0;
    } else return 0;
    return WORD(obj+4) == 0x8000 && WORD(obj+8) <= 1;
}

#ifdef PRISM_5DS_V13
#include "idle_shutdown.h"
#endif

#ifdef PRISM_5DS_V29
#include "callback_owner.h"
#endif

/* Producer slots are only a hint. Only an actual dequeue authorizes
 * dispatch. Do not consume routine input just because a refresh is slow. */
static void service_shutdown(void)
{
#ifdef PRISM_5DS_V17
    if (media_hold.state) return;
#endif
#ifdef PRISM_5DS_V16
    /* Preserve the first held abort across timeouts and earlier keys.
     * No more polls until ordinary dispatch sees that exact record. */
    if (abort_record) return;
#endif
    u32 count = WORD(0x4b8c), slot = WORD(0x4ba8);
    if (!count || count >= SLOTS || slot >= SLOTS || used >= SAVED ||
        WORD(0x4bb0) != queue_id || WORD(0xfe743814) != 0xfe12b89b) return;
#ifdef PRISM_5DS_V15
    /* Find the oldest slot before limiting how many we can save.
     * Looking at the newest 64 while polling the oldest 64 could
     * route an earlier lifecycle record without watching it. */
    slot = (slot + SLOTS - count) % SLOTS;
#endif
    if (count > SAVED - used) count = SAVED - used;
    u32 scan = count;
#ifdef PRISM_5DS_V14
    /* Match the earliest visible lifecycle record, in dequeue order.
     * A later abort must not obscure an older cancelled request. */
#ifndef PRISM_5DS_V15
    slot = (slot + SLOTS - count) % SLOTS;
#endif
    while (scan) {
        if (shutdown_record((const volatile struct gui_record *)RECORDS + slot)) break;
        slot = slot + 1 == SLOTS ? 0 : slot + 1;
        scan--;
    }
#else
    while (scan) {
        slot = slot ? slot - 1 : SLOTS - 1;
        if (shutdown_record((const volatile struct gui_record *)RECORDS + slot)) break;
        scan--;
    }
#endif
    if (!scan) return;
#ifdef PRISM_5DS_V14
    if (defer_event(RECORDS + slot * sizeof(struct gui_record))) return;
#elif defined(PRISM_5DS_V13)
    /* Leave the event in its real queue during a brief, recoverable wait. */
    if (wait_count && wait_count < STALL_SLICES && idle_candidate()) {
        struct gui_record hint = ((const volatile struct gui_record *)RECORDS)[slot];
        if (shutdown_record(&hint) && gui_stage(&hint)) return;
    }
#endif

    /* FE3F42E0 is the zero-time queue poll. FE3F4498 with timeout 0
     * would block here. Copy ordinary messages before producer wrap. */
    while (count-- && used < SAVED && WORD(0x4bb0) == queue_id) {
        struct gui_record *p = 0;
        if (((try_receive_fn)0xfe3f42e0)(queue_id, &p)) break;
        if (WORD(0x4b8c)) WORD(0x4b8c)--;
        u32 offset = (u32)p - RECORDS;
        if (offset >= SLOTS * sizeof(*p) || (offset & 15)) break;
        struct gui_record e = *p;
        if (shutdown_record(&e)) {
#ifdef PRISM_5DS_V16
            /* A hint can disagree with the actual poll. Preserve an
             * unexpected abort for ordinary dispatch after recovery. */
            if (e.param == 0x20) {
                struct gui_record *copy = &backlog[(first + used) % SAVED];
                *copy = e;
                if (hold_abort((u32)copy)) {
                    used++;
                    break;
                }
            }
#endif
            stop_pending = 1;
#ifdef PRISM_5DS_V29
            if (e.param == 0x15 && lifecycle.token) {
                u32 number = next_stop((u32)p);
                if (!number) {
                    if (watch.record == (u32)p) watch.record = 0;
                    break;
                }
                if (!deliver_gui(&e, (u32)p))
                    forward_stop(&e, FN(handler, 0xfe12b89a), number);
                break;
            }
#endif
#ifdef PRISM_5DS_V14
            if (deliver_gui(&e, (u32)p)) break;
#elif defined(PRISM_5DS_V13)
            if (finish_idle_gui(&e)) break;
#endif
            /* Only the stock type-3 dispatcher. Never unlink the active
             * window, post a completion or call the display from here. */
            FN(handler, 0xfe12b89a)((struct event *)&e);
            break;
        }
        backlog[(first + used) % SAVED] = e;
        used++;
    }
}

static u32 gui_wait(u32 ring)
{
    u32 sp;
    __asm__ volatile ("mov %0, sp" : "=r"(sp));
    u32 task = owner;
    if (ring != RING || !task || WORD(0x44f4) != task ||
        (u32)__builtin_return_address(0) != 0xfe3f4831 || in_service ||
        WORD(0x44d0) || WORD(0xbcd0) || WORD(0xed98) != flag_id ||
        WORD(0xed94) != RING || WORD(RING+0x24) != (u32)gui_wait ||
        sp - WORD(task+28) < 2048 || sp - WORD(task+28) > 8192)
        return ((wait_fn)ORIGINAL_WAIT)(ring);

    u32 rc = ((wait_flag_fn)0xfe3f43d0)(flag_id, 1, SLICE_MS);
#ifdef PRISM_5DS_V13
    __asm__ volatile ("dmb sy" ::: "memory");
    observe_wait(rc);
#endif
    if (!rc) return ((clear_flag_fn)0xfe3f43c8)(flag_id, 1);
    /* The stock loop rereads both indices after every callback. A
     * timeout is never a reply. A late consumer advance wins the race. */
    __asm__ volatile ("dmb sy" ::: "memory");
    if ((rc == 9 || rc == 11) && WORD(RING+0x10) != WORD(RING+0x28)) {
        in_service = 1;
        service_shutdown();
        in_service = 0;
    }
    return rc;
}

/* Scope the RAM callback to a single post-init GUI dispatch. Check the
 * stock slot under the same local interrupt exclusion as FE12B194. */
static int change_wait(u32 from, u32 to)
{
    typedef u32 (*lock_fn)(void);
    typedef void (*unlock_fn)(u32);
    u32 saved = ((lock_fn)0xfe3f4440)();
    int owned = WORD(0xed94) == RING && WORD(RING+0x24) == from;
    if (owned && from == ORIGINAL_WAIT)
        owned = WORD(0x44f4) == owner && WORD(0xed98) == flag_id &&
                WORD(0x4bb0) == queue_id && display_idle();
    if (owned) {
        __asm__ volatile ("dmb sy" ::: "memory");
        WORD(RING+0x24) = to;
        __asm__ volatile ("dsb sy" ::: "memory");
    }
    ((unlock_fn)0xfe3f4448)(saved);
    return owned;
}

static int enter_wait(void)
{
    u32 task = WORD(0x44f4), queue = WORD(0x4bb0), flag = WORD(0xed98);
    if (owner || WORD(0x7384) != 1 || !task || (task & 3) ||
        WORD(task+48) != task || WORD(task+32) != 8192 ||
        WORD(task+12) != (u32)ml_gui_main_task || WORD(0x44d0) || WORD(0xbcd0) ||
        !queue || !flag || ((queue | flag) & 1) || !display_idle() ||
        WORD(RING+0x24) != ORIGINAL_WAIT || WORD(RING+0x18) != RING+0x68)
        return 0;
#ifdef PRISM_5DS_V13
    wait_count = 0;
#endif
#ifdef PRISM_5DS_V14
    watch.record = 0;
#endif
    owner = task;
    queue_id = queue;
    flag_id = flag;
    if (change_wait(ORIGINAL_WAIT, (u32)gui_wait)) return 1;
    owner = 0;
    return 0;
}

static void leave_wait(void)
{
    change_wait((u32)gui_wait, ORIGINAL_WAIT);
    owner = 0;
    if (stop_pending) {
        stop_pending = 0;
#ifdef PRISM_5DS_V23
        deferred = 0;
        attempted = 1;
#endif
        retire(&panel, 1);
    }
}
