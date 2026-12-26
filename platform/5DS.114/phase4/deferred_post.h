/* SPDX-License-Identifier: GPL-2.0-or-later
 * EOS 5DS 1.1.4 V15, called with local IRQs masked.
 */

/* FE0FCF5C asks for ten slots. Check generation with the same pure
 * lookup as the nonblocking post at 8000236C. Offsets 12 and 16
 * each contain two little-endian halfwords: receivers/senders and
 * capacity/occupancy. Reject existing stages or blocked senders. */
static u32 stage_queue(void)
{
    typedef u32 (*lookup_fn)(u32);
    u32 pool = WORD(0x5d50), count = WORD(0x46bc);
    if (!pool || (pool & 3) || count > 65535 ||
        pool >= 0x40000000u - count * 44) return 0;
    return FN(lookup_fn, 0x800052d2)(watch.queue >> 1);
}

static int stage_queue_empty(void)
{
    u32 q = stage_queue();
    return q && WORD(q+12) <= 1 && WORD(q+16) == 10;
}

/* Interrupt exclusion alone cannot stop 800054DA waking a higher
 * priority task and switching from inside the post. 1CC8/1CA8 are
 * the stock ARM veneers for the per-task dispatch nesting pair.
 * Only take a new hold in ordinary, unnested GUI task context. */
typedef int (*dispatch_fn)(void);
static int begin_post(void)
{
    u32 task = owner;
    if (!task || WORD(0x44f4) != task || WORD(0x44f8) ||
        *(volatile unsigned char *)(task+0x4b) ||
        watch.kind != 0x15 ||
        !stage_queue_empty()) return 0;
    return !((dispatch_fn)0x1cc8)();
}

static void end_post(void)
{
    ((dispatch_fn)0x1ca8)();
}
