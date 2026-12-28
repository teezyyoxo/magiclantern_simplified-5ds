/* SPDX-License-Identifier: GPL-2.0-or-later
 * EOS 5DS 1.1.4. A received pointer identifies the producer's GUI slot.
 * Record only a single unambiguous normal stop in the observed span.
 * Never reassign a stop slot within this boot: after wrap a delayed copy
 * of that pointer and a new one would be indistinguishable.
 */
static struct {
    volatile u32 publishing, start;
    u32 tag[SLOTS];
} stop_records;

/* The serialized subscriber brackets the stock producer. GuiMainTask may
 * already be running by the time the queue-post call returns. In that
 * case resolve the same publication from the actual receive path. */
static void record_stop(u32 number)
{
    u32 slot = stop_records.start;
    u32 end = WORD(0x4ba8);
    if (slot >= SLOTS || end >= SLOTS) return;
    u32 n = (end + SLOTS - slot) % SLOTS;
    if (!n || n > SAVED) return;
    __asm__ volatile ("dmb sy" ::: "memory");
    u32 match = SLOTS;
    while (n--) {
        const volatile struct gui_record *r =
            (const volatile struct gui_record *)(RECORDS + 16*slot);
        if (r->type == 3 && r->param == 0x15 && r->obj == NORMAL_OBJECT && !r->arg) {
            if (match != SLOTS) return;
            match = slot;
        }
        if (++slot == SLOTS) slot = 0;
    }
    if (match == SLOTS || stop_records.publishing != number || !owns_stop(number)) return;
    u32 empty = 0;
    __atomic_compare_exchange_n(&stop_records.tag[match], &empty, number,
                                0, __ATOMIC_RELEASE, __ATOMIC_RELAXED);
}

static u32 receive_stop(u32 address)
{
    u32 offset = address - RECORDS;
    if (offset >= 16*SLOTS || (offset & 15)) return 0;
    u32 publishing = stop_records.publishing;
    if (publishing) record_stop(publishing);
    u32 number = __atomic_load_n(&stop_records.tag[offset/16], __ATOMIC_ACQUIRE);
    /* The high-water mark only rejects duplicate or late deliveries.
     * It never supplies an identity to a different event. */
    if (number <= lifecycle.consumed || number > lifecycle.issued) return 0;
    lifecycle.consumed = number;
    return owns_stop(number) ? number : 0;
}
