/* SPDX-License-Identifier: GPL-2.0-or-later
 * EOS 5DS 1.1.4. Opt-in static window, serialized by GuiMainTask.
 * No timer, worker, second framebuffer, file lookup or property registration.
 */
#if !defined(PRISM_5DS_V10) || !defined(CONFIG_5DS_114) || CONFIG_FW_VERSION != 114 || \
    defined(CONFIG_MODULES) || defined(CONFIG_PROP_REQUEST_CHANGE)
#error Wrong static menu profile
#endif
static int display_idle(void);
#ifdef PRISM_5DS_V23
static int power_pending(void);
#endif
#include "static_menu.c"
#include "v10-shoot.inc"

struct event;
typedef void (*handler)(struct event *);
void v10_event(int type, int param, handler stock, struct event *event);
void v10_post_init(void);

#define WORD(a) (*(volatile u32 *)(a))
#define FN(type, a) ((type)((a) | 1u))
typedef void (*action)(void);
typedef void (*window_fn)(u32 *);
typedef u32 *(*allocator)(u32);

static struct menu panel;
static u32 attempted;
#ifdef PRISM_5DS_V23
/* Observe only the slots read by the 1.1.4 shutdown handlers. Never
 * dereference a sequence object, which may already have been released. */
static u32 deferred;
static int power_pending(void)
{
    return WORD(0x4908) || WORD(0x490c) || WORD(0x4910) || WORD(0x4918);
}

static int first_attempt(int type, int param)
{
    if (attempted || (type != GUI_INIT && !(deferred && type == 0))) return 0;
    if (type == 0 && (param == 6 || param == 11 || param == 0x50)) {
        deferred = 0;
        attempted = 1;
        return 0;
    }
    /* A request may be canceled. Recheck on a later ordinary input
     * after Canon has handled it. Execute and abort are terminal here. */
    if (power_pending()) {
        deferred = WORD(0x4908) && WORD(0x4918) == 1 &&
                   !WORD(0x490c) && !WORD(0x4910);
        attempted = !deferred;
        return 0;
    }
    deferred = 0;
    return 1;
}
#endif

/* A range check only. The caller must also establish ownership before use. */
static int span(u32 addr, u32 bytes)
{
    u32 phys = addr & ~0x40000000u;
    return !(addr & 3) && phys >= 0x2e8000 && phys <= 0x40000000u - bytes;
}

/* The stock ARM sender and the display processor share these two indices.
 * Never poll in the GUI task. An empty ring is a necessary condition only. */
static int display_idle(void)
{
    if (WORD(0xed94) != 0xbff00400 || WORD(0xbff00414) != 32 ||
        WORD(0xbff00420) != 0xfe1e30f5) return 0;
    u32 head = WORD(0xbff00410), tail = WORD(0xbff00428);
    __asm__ volatile ("dmb sy" ::: "memory");
    return head < 32 && head == tail && head == WORD(0xbff00410);
}

static int output_ok(const u32 *o)
{
    if (!span((u32)o, 44)) return 0;
    return o[0] == 0x5652414d && o[3] == 0x01000102 && o[4] == STRIDE && o[5] == ROWS &&
           o[6] == (u32)(o + 7) && o[7] == 0x4d454d50 &&
           !((o[1] | o[2]) & 255) && span(o[1], 2 * STRIDE * ROWS + 44) &&
           span(o[2], STRIDE * ROWS) && o[1] + 2 * STRIDE * ROWS == (u32)o;
}

static int separate(const struct menu *m)
{
    const u32 *a = m->output[0], *b = m->output[1];
    const u32 n = STRIDE * ROWS;
    u32 p[] = {(u32)m->pixels, a[1], a[2], b[1], b[2], (u32)m->root};
    const u32 len[] = {4*n+44, 2*n+44, n, 2*n+44, n, 48};
    for (unsigned i = 0; i < 6; i++) {
        p[i] &= ~0x40000000u;
        for (unsigned j = 0; j < i; j++)
            if (p[i] < p[j] + len[j] && p[j] < p[i] + len[i])
                return 0;
    }
    return 1;
}

#ifdef PRISM_5DS_PASSIVE
#include "passive.h"
#endif

/* FE4887F0 stores fields before checking the allocator result. Split the
 * same allocation and insertion so exhaustion can return without stores. */
static u32 *create_window(u32 x, u32 y, u32 w, u32 h, draw_fn draw, struct menu *m)
{
    u32 *node = FN(allocator, 0xfe45e9a8)(48);
    if (!node || !span((u32)node, 48)) return 0;
    if (!surface(m) || !display_idle() || m->manager[3] != (u32)m->root || m->manager[6] != 7 ||
        m->manager[8] || m->manager[9] || m->manager[11] || m->screen[6]) {
        FN(window_fn, 0xfe45ea4c)(node);
        return 0;
    }
#ifdef PRISM_5DS_PASSIVE
    if (!save_underlay(m) || !display_idle() || *m->ready != 1 || !surface(m) ||
#ifdef PRISM_5DS_V23
        power_pending() ||
#endif
        m->manager[3] != (u32)m->root || m->manager[4] != (u32)m->root ||
        m->manager[6] != 7 || m->manager[7] != 1 || m->manager[8] ||
        m->manager[9] || m->manager[11] || m->screen[6] || m->root[10]) {
        FN(window_fn, 0xfe45ea4c)(node);
        return 0;
    }
#endif
    node[0] = m->manager[5];
    node[1] = node[2] = node[3] = 0;
    node[4] = x;
    node[5] = y;
    node[6] = w;
    node[7] = h;
    node[8] = (u32)draw;
    node[9] = (u32)m;
    FN(window_fn, 0xfe4887ae)(node);
    return node;
}

static int bind_screen(struct menu *m)
{
    volatile u32 *s = (volatile u32 *)0xdb58;
    volatile u32 *g = (volatile u32 *)0xdbc4;
    const u32 *ctx = (const u32 *)0x5bb18;
    if (WORD(0x7384) != 1 || !WORD(0x517c) || s[0] != 1 || s[17] != 1 ||
        g[7] != 1 || g[3] != g[4] || g[5] != 0xfee984c2 || g[6] != 7 ||
        !span(g[4], 48) || !span(s[1], 44) || (s[1] & 0x40000000u) ||
        ctx[0] != 0x03c00000 || ctx[1] != 0x0100021c || ctx[2] != 0x00010100 ||
        ctx[0x44/4] != 0x01000000 || ctx[0x4c/4] != 1) return 0;

    if (!display_idle()) return 0;
    m->root = (const u32 *)g[4];
    m->screen = s;
    m->manager = g;
    m->clip = (volatile u32 *)0x5bb08;
    m->ready = (const volatile u32 *)0x7384;
    m->rgb = (const u32 *)s[1];
    m->output[0] = (const u32 *)s[2];
    m->output[1] = (const u32 *)s[3];
    m->source = ctx + 0x68/4;
    m->pixels = (u32 *)m->rgb[1];
    if (m->root[8] != 0xfe13f1b7 || m->root[10] || m->root[11] ||
        m->rgb[7] != 0x4d454d50 || !span((u32)m->pixels, 4 * STRIDE * ROWS + 44) ||
        !output_ok(m->output[0]) || !output_ok(m->output[1]) || !separate(m)) return 0;
    m->create = create_window;
#ifdef PRISM_5DS_PASSIVE
    m->show = stage_window;
#else
    m->show = FN(window_fn, 0xfe488f48);
#endif
    m->destroy = FN(window_fn, 0xfe488bf4);
    m->image = &shoot;
    m->size = SHOOT_BYTES;
    return 1;
}

/* Validate the back link before touching a retained window. New Canon
 * windows may be above it. Never remove a foreign or already freed node. */
static int linked(const struct menu *m)
{
    const u32 *w = m->window;
    volatile u32 *g = m->manager;
    if (!w || g[7] != 1 || g[6] != 7 || g[4] != (u32)m->root ||
        g[5] != 0xfee984c2 || m->root[10] != (u32)w ||
        w[0] != g[5] || w[8] != (u32)paint || w[9] != (u32)m ||
        w[11] != (u32)m->root) return 0;
    return w[10] ? span(w[10], 48) && ((u32 *)w[10])[11] == (u32)w : g[3] == (u32)w;
}

static void retire(struct menu *m, int quiet)
{
    if (m->phase != OPEN) return;
    m->phase = FINISHED;
    if (!linked(m)) return;
    volatile u32 *g = m->manager;
#ifdef PRISM_5DS_V24
    /* A dismissal can precede the queued stop. Do not start restoring
     * the old image when shutdown is already observable. */
    if (!quiet && power_pending()) quiet = 1;
#endif
    if (!quiet) quiet = g[8] || g[9] || g[11] || !*m->ready || !surface(m) ||
                       m->screen[6] || !display_idle();
    if (g[11] >= 0x7fffffffu) return;
#ifdef PRISM_5DS_PASSIVE
    if (!quiet && !m->window[10] && m->window[1] == 1 && m->paints &&
        m->window[4] == X && m->window[5] == Y &&
        m->window[6] == WIDTH && m->window[7] == HEIGHT)
        restore_underlay(m);
    quiet = 1;
#endif
    /* The stock nesting count suppresses the destroy-time repaint. In
     * particular, suspend and abort must never enqueue an extra frame. */
    if (quiet) FN(action, 0xfe488798)();
    m->destroy(m->window);
    if (quiet) FN(action, 0xfe48877c)();
    m->window = 0;
}

#ifdef PRISM_5DS_V12
#include "gui_wait.h"
#ifdef PRISM_5DS_V30
#include "early_owner.h"
#endif
static void dispatch_one(int type, int param, handler stock, struct event *event)
#else
void v10_event(int type, int param, handler stock, struct event *event)
#endif
{
    const int stopping = type == 3 && (param == 0x15 || param == 0x20);
#ifdef PRISM_5DS_V29
    int managed = stopping && param == 0x15 && lifecycle.token;
    u32 number = managed ? next_stop((u32)event) : 0;
#endif
#ifdef PRISM_5DS_V14
    if (stopping && retired_event((u32)event, param)) return;
#endif
    if (stopping || (type == GUI_INIT && attempted)) {
#ifdef PRISM_5DS_V23
        deferred = 0;
#endif
        attempted = 1;
        retire(&panel, 1);
    } else if (panel.phase == OPEN) {
        if (!linked(&panel) || !*panel.ready || !surface(&panel))
            retire(&panel, 1);
        else if (type == 0 && (param == 6 || param == 11 || param == 0x50))
            retire(&panel, 0);
    }

    /* The handler may consume its payload. Only the saved type survives. */
#ifdef PRISM_5DS_V12
#ifdef PRISM_5DS_V23
    /* Preserve ordinary display waits while the menu awaits cancellation. */
    int initialized = attempted;
    initialized |= deferred;
    int armed = initialized && !stopping && type != GUI_INIT && enter_wait();
#else
    int armed = attempted && !stopping && type != GUI_INIT && enter_wait();
#endif
#endif
#ifdef PRISM_5DS_V29
    if (managed) forward_stop((const struct gui_record *)event, stock, number);
    else
#endif
    stock(event);
#ifdef PRISM_5DS_V29
    if (!stopping) bind_power();
#endif
#ifdef PRISM_5DS_V12
    if (armed) leave_wait();
#endif
#ifdef PRISM_5DS_V23
    if (!first_attempt(type, param)) return;
#else
    if (type != GUI_INIT || attempted) return;
#endif
    attempted = 1;
    if (bind_screen(&panel)) {
        static_menu(&panel, GUI_INIT);
#ifdef PRISM_5DS_PASSIVE
        /* The ring or clip may have changed before the first callback. */
#ifdef PRISM_5DS_V24
        /* Let a started paint finish. Only retire after the draw callback
         * has returned ownership. Leave cancelable requests to dispatch
         * and never claim or acknowledge a queued event from here. */
        if (!panel.paints || WORD(0x490c) || WORD(0x4910)) retire(&panel, 1);
#else
        if (!panel.paints) retire(&panel, 1);
#endif
#endif
    }
}

#ifdef PRISM_5DS_V12
void v10_event(int type, int param, handler stock, struct event *event)
{
#ifdef PRISM_5DS_V32
    /* An incomplete constructor gives us no basis to own shutdown or
     * start drawing. Keep Canon's event pointer and handler intact. */
    if (!manager_started(0)) {
        stock(event);
        return;
    }
#endif
    dispatch_one(type, param, stock, event);
    /* Resume ordinary events in FIFO order on the original GUI task,
     * outside the sender and before its next receive. No recursion. */
    while (used) {
        struct gui_record e = backlog[first];
#ifdef PRISM_5DS_V16
        if (abort_record == (u32)&backlog[first]) abort_record = (u32)&e;
#endif
        first = (first + 1) % SAVED;
        used--;
        if (e.type < 7) {
            handler f = ((handler const *)0xfe743808)[e.type];
            if (f) dispatch_one(e.type, e.param, f, (struct event *)&e);
        }
    }
}
#endif

/* Leave the ordinary ML post-init worker and its registry dormant. */
void v10_post_init(void) {}
