/* SPDX-License-Identifier: GPL-2.0-or-later
 * V29, EOS 5DS 1.1.4 only. The normal stop record has no request ID.
 * The serialized property subscriber issues one number per normal GUI
 * stop. V29 and V30 consume them in FIFO order. V31 checks record identity.
 * A queued controller message owns its copy until its callback runs.
 */
enum { NORMAL_KEY = 0x80010001u, STOCK_SUBSCRIBER = 0xfe0f2c7b,
       NORMAL_OBJECT = 0x1c314, REPLIES = 32 };
typedef int (*power_subscriber)(u32, u32, const u32 *, u32);
typedef int (*resume_request)(u32, u32, u32);
struct stop_reply { u32 fn, number, lock_off; };
static struct {
    volatile u32 token, issued, active, consumed, exhausted;
    struct stop_reply replies[REPLIES];
} lifecycle;

static int owns_stop(u32 id)
{
    return id && id == lifecycle.active && !lifecycle.exhausted &&
        WORD(0x4914) == lifecycle.token && WORD(0x4918) == 1 &&
        WORD(0x4908) && !WORD(0x490c) && !WORD(0x4910);
}

/* deliver_gui calls this under its existing IRQ exclusion. */
static int current_delivery(void)
{
    return !lifecycle.token || owns_stop(lifecycle.consumed);
}

#ifdef PRISM_5DS_V31
#include "stop_records.h"
#endif

static int observe_power(u32 key, u32 arg, const u32 *value, u32 bytes)
{
#ifdef PRISM_5DS_V31
    u32 pending = 0;
#endif
    if (key == NORMAL_KEY && bytes == 4 && value) {
        u32 input = *value;
        if (input == 4) {
            /* Revoke before Canon tears down the request or its queue. */
            lifecycle.active = 0;
        } else if (!input && !WORD(0x4918) && WORD(0x7384)) {
            /* Duplicate requests with an active sequence produce no stop.
             * When the GUI is unavailable Canon calls back synchronously. */
            lifecycle.active = 0;
            u32 next = lifecycle.issued + 1;
            if (!next) lifecycle.exhausted = 1;
            else {
                lifecycle.issued = next;
                lifecycle.active = next;
#ifdef PRISM_5DS_V31
                pending = next;
                stop_records.start = WORD(0x4ba8);
                __asm__ volatile ("dmb sy" ::: "memory");
                stop_records.publishing = next;
#endif
            }
        }
    }
    int result = ((power_subscriber)STOCK_SUBSCRIBER)(key, arg, value, bytes);
#ifdef PRISM_5DS_V31
    if (pending) {
        record_stop(pending);
        stop_records.publishing = 0;
    }
#endif
    return result;
}

/* Only a complete, untouched 1.1.4 registration at a quiet GUI boundary.
 * The token and all six list nodes remain owned by the property manager.
 * Don't join an existing shutdown or adopt an older shared callback. */
static void bind_power(void)
{
    u32 p = WORD(0x4914);
    if (lifecycle.token || !span(p, 84) || !WORD(0x7384) ||
        !WORD(0x4924) || WORD(0x4934) != 1 || WORD(NORMAL_OBJECT) ||
        power_pending() || WORD(p) != 6 || WORD(p+4) != STOCK_SUBSCRIBER ||
        WORD(p+8)) return;
    for (u32 i = 0; i < 6; ++i) {
        u32 node = p+12+i*12;
        if (WORD(node+8) != p || !WORD(node) || !WORD(node+4)) return;
    }
    lifecycle.token = p;
    /* Publish only if the original handler is still installed. */
    u32 expected = STOCK_SUBSCRIBER;
    if (!__atomic_compare_exchange_n((u32 *)(p+4), &expected, (u32)observe_power,
                                     0, __ATOMIC_RELEASE, __ATOMIC_RELAXED))
        lifecycle.token = 0;
}

/* Called with the controller mutex already held. Keep the single-core
 * task scheduler from running cancellation between validation and post.
 * Leave interrupt processing to Canon. Do not repeat an attempted post. */
static int stop_reply(u32 number, u32 zero, u32 context)
{
    if (!number || zero) return 0;
    struct stop_reply *slot = 0;
    for (unsigned i = 0; i < REPLIES; ++i) {
        if (lifecycle.replies[i].number == number) {
            slot = &lifecycle.replies[i];
            break;
        }
    }
    if (!slot) return 0;
    slot->number = 0;
    if (!owns_stop(number) || WORD(0x44f8) || !WORD(0x44f4) ||
        !quiet_sequence_log() || ((dispatch_fn)0x1cc8)()) return 0;
    int rc = 0;
    if (owns_stop(number)) {
        lifecycle.active = 0;
        rc = ((resume_request)0xfe0f2b43)(0x8000, 0, context);
    }
    end_post();
    return rc;
}

static u32 next_stop(u32 address)
{
#ifdef PRISM_5DS_V31
    return receive_stop(address);
#else
    (void)address;
    if (lifecycle.consumed == lifecycle.issued) return 0;
    u32 number = ++lifecycle.consumed;
    return owns_stop(number) ? number : 0;
#endif
}

static void forward_stop(const struct gui_record *event, handler stock, u32 number)
{
    if (!owns_stop(number) || !shutdown_record(event)) return;
    for (unsigned i = 0; i < REPLIES; ++i) {
        struct stop_reply *slot = &lifecycle.replies[i];
        if (slot->number) continue;
        slot->fn = (u32)stop_reply;
        slot->lock_off = WORD(NORMAL_OBJECT+8);
        slot->number = number;
        struct gui_record copy = *event;
        copy.obj = (u32)slot;
        __asm__ volatile ("dmb sy" ::: "memory");
        stock((struct event *)&copy);
        return;
    }
    /* A missing controller reply must not cause slot reuse. */
    lifecycle.exhausted = 1;
}
