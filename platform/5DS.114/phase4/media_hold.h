/* SPDX-License-Identifier: GPL-2.0-or-later
 * 5DS.114 V17. GuiMainTask owns this one copy. Neither a timeout nor
 * receipt of a key acknowledges the abort. No writes to stock queues.
 */
static struct {
    u32 state, task, task_id, stage_id, fm, fm_task, gui, gui_queue, lock_off;
    struct gui_record event;
} media_hold;

enum { INVALID_ABORT, WAIT_MEDIA, MEDIA_RETURNED };

static int held_status(void)
{
    typedef u32 (*lookup_fn)(u32);
    u32 s = media_hold.state;
    if (!s || WORD(0x4910) != s || WORD(0x44f4) != media_hold.gui ||
        WORD(0x4bb0) != media_hold.gui_queue || WORD(0x50b0) != media_hold.fm ||
        WORD(0xfe743814) != 0xfe12b89b || !shutdown_record(&media_hold.event) ||
        WORD(media_hold.event.obj+8) != media_hold.lock_off) return INVALID_ABORT;

    /* Recheck the original generation before following the sequence.
     * The queue slot may have been recycled while the GUI slept. */
    u32 t = media_hold.task, n = WORD(0x46bc), pool = WORD(0x5d50);
    if (!n || n > 65535 || !pool || (pool & 3) || pool >= 0x40000000u - n*44 ||
        WORD(t+0x40) != media_hold.task_id ||
        !FN(lookup_fn, 0x800052d2)(media_hold.stage_id >> 1) ||
        !abort_waiting(t, s, &media_hold.event) || WORD(s+12) != media_hold.stage_id)
        return INVALID_ABORT;

    u32 fm = media_hold.fm;
    if (WORD(fm+4) != media_hold.fm_task || WORD(fm+0x210) != 1) return INVALID_ABORT;
    u32 busy = WORD(fm+0x208);
    return busy == 1 ? WAIT_MEDIA : busy == 0 ? MEDIA_RETURNED : INVALID_ABORT;
}

static int retired_abort(void)
{
    u32 s = abort_state;
    const struct gui_record *e = (const struct gui_record *)abort_record;
    abort_record = 0;
    if (!observed_fm) return 1;
    u32 t = abort_receiver(s);
    if (!t) return 1;
    u32 saved = ((save_fn)0xfe3f4440)();
    int live = !saved && shutdown_record(e) && WORD(0x50b0) == observed_fm &&
        WORD(observed_fm+4) == observed_service && WORD(observed_fm+0x210) == 1 &&
        WORD(0x4bb0) == queue_id && WORD(0xfe743814) == 0xfe12b89b &&
        abort_waiting(t, s, e);
    if (live) {
        u32 fm = WORD(0x50b0), busy = WORD(fm+0x208);
        if (busy == 1) {
            media_hold.task = t;
            media_hold.task_id = WORD(t+0x40);
            media_hold.stage_id = WORD(s+12);
            media_hold.fm = fm;
            media_hold.fm_task = WORD(fm+4);
            media_hold.gui = WORD(0x44f4);
            media_hold.gui_queue = queue_id;
            media_hold.lock_off = WORD(e->obj+8);
            media_hold.event = *e;
            media_hold.state = s;
        }
        live = !busy;
    }
    ((restore_fn)0xfe3f4448)(saved);
    return !live;
}

struct msg_queue;
u32 v17_gui_timeout(struct msg_queue *queue);

/* Called only between GUI events. An empty queue blocks for one slice
 * while media is outstanding. A real event returns immediately. */
u32 v17_gui_timeout(struct msg_queue *queue)
{
    if (!media_hold.state) return 0;
    u32 t = abort_receiver(media_hold.state);
    u32 saved = ((save_fn)0xfe3f4440)();
    int status = !saved && t == media_hold.task && (u32)queue == media_hold.gui_queue ?
        held_status() : INVALID_ABORT;
    if (status == INVALID_ABORT) media_hold.state = 0;
    ((restore_fn)0xfe3f4448)(saved);
    if (status != MEDIA_RETURNED) return status == WAIT_MEDIA ? SLICE_MS : 0;

    /* Destruction can yield. Check again before using the stock type-3
     * dispatcher. Clear the pending copy before any possible handoff.
     * A failed or ambiguous controller post must never be retried. */
    retire(&panel, 1);
    saved = ((save_fn)0xfe3f4440)();
    status = !saved ? held_status() : INVALID_ABORT;
    media_hold.state = 0;
    ((restore_fn)0xfe3f4448)(saved);
    if (status == MEDIA_RETURNED)
        FN(handler, 0xfe12b89a)((struct event *)&media_hold.event);
    return 0;
}
