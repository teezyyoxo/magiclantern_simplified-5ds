/* SPDX-License-Identifier: GPL-2.0-or-later */
/* 5DS.114 shared painter for the isolated replay and opt-in V10 build.
 * Services, immutable asset and borrowed screen lifetime come from the caller.
 * The caller must serialize on the GUI owner from create through destroy.
 */
#include <stdint.h>

enum { X = 120, Y = 30, WIDTH = 720, HEIGHT = 480, STRIDE = 960, ROWS = 540 };
enum { WAITING, OPEN, FINISHED, BUSY, FAILED };
enum { GUI_INIT = 5, DISMISS = 8, CANCEL = 9 };

typedef uint32_t u32;
struct menu;
typedef void (*draw_fn)(u32 *, struct menu *, u32, u32, u32, u32);

struct image {
    u32 palette[16];
    uint16_t offsets[HEIGHT + 1];
    uint16_t runs[];
};

struct menu {
    u32 phase, paints;
    u32 *window;
    const struct image *image;
    u32 size;
    volatile u32 *screen, *manager, *clip;
    const u32 *rgb;
    u32 *pixels;
    const u32 *root;
    u32 *(*create)(u32, u32, u32, u32, draw_fn, struct menu *);
    void (*show)(u32 *);
    void (*destroy)(u32 *);
    const u32 *source;
    const volatile u32 *ready;
    const u32 *output[2];
};

_Static_assert(sizeof(struct menu) == 72, "ARM32 replay ABI");

static int valid_image(const struct image *im, u32 bytes)
{
    const u32 start = __builtin_offsetof(struct image, runs);
    if (!im || bytes < start || bytes > 16384 || (bytes & 1) ||
        im->offsets[0] || im->offsets[HEIGHT] != (bytes - start) / 2)
        return 0;
    for (unsigned y = 0; y < HEIGHT; y++) {
        u32 end = im->offsets[y + 1], width = 0;
        if (end > im->offsets[HEIGHT] || end <= im->offsets[y])
            return 0;
        for (u32 j = im->offsets[y]; j < end; j++) {
            u32 run = im->runs[j];
            if (!(run >> 4) || (im->palette[run & 15] >> 24) != 255)
                return 0;
            width += run >> 4;
        }
        if (width != WIDTH)
            return 0;
    }
    return 1;
}

/* Require a previously initialized stock layer and its exact data pointer.
 * No computed alias, second layer, replacement destination or spare pool.
 */
static int surface(const struct menu *m)
{
    volatile u32 *s = m->screen;
    const u32 *r = m->rgb;
    if (s[0] != 1 || !r || s[1] != (u32)r || !s[2] || !s[3] || s[2] == s[3] ||
        s[2] != (u32)m->output[0] || s[3] != (u32)m->output[1] ||
        (s[4] != s[2] && s[4] != s[3]) || s[17] != 1 ||
        !m->pixels || ((u32)m->pixels & 255) || r[0] != 0x5652414d ||
        (u32)r != (u32)m->pixels + 4 * STRIDE * ROWS ||
        r[1] != (u32)m->pixels || r[2] || r[3] != 0x05000004 ||
        r[4] != STRIDE || r[5] != ROWS || r[6] != (u32)(r + 7))
        return 0;
    for (unsigned i = 0; i < 7; i++)
        if (r[i] != m->source[i])
            return 0;
    return 1;
}

static void paint(u32 *window, struct menu *m, u32 x, u32 y, u32 w, u32 h)
{
    volatile u32 *clip = m->clip;
    if (m->phase != OPEN || window != m->window ||
        m->manager[6] != (u32)window || !window[1] ||
        window[4] != X || window[5] != Y || window[6] != WIDTH || window[7] != HEIGHT ||
        !w || !h || x >= WIDTH || y >= HEIGHT || w > WIDTH - x || h > HEIGHT - y ||
        clip[0] != X + x || clip[1] != Y + y || clip[2] != w || clip[3] != h ||
        !surface(m))
        return;

#ifdef PRISM_5DS_V10
    if (!display_idle()) return;
#endif
#ifdef PRISM_5DS_V23
    /* A request may arrive during allocation or insertion. A skipped
     * first paint makes dispatch_one retire the node quietly. */
    if (!m->paints && power_pending()) return;
#endif
    /* Every row was validated before registration and is mapped read-only. */
    const struct image *im = m->image;
    for (u32 row = y; row < y + h; row++) {
        u32 *dst = m->pixels + (Y + row) * STRIDE + X;
        u32 left = 0;
        for (u32 j = im->offsets[row]; j < im->offsets[row + 1] && left < x + w; j++) {
            u32 run = im->runs[j], right = left + (run >> 4);
            for (u32 i = left > x ? left : x; i < right && i < x + w; i++)
                dst[i] = im->palette[run & 15];
            left = right;
        }
    }
    /* Publish complete CPU stores before the stock dirty transition. Canon's
     * normal 0x13 sender cleans the data cache before notifying the peer. */
    __asm__ volatile ("dsb sy" ::: "memory");
#ifndef PRISM_5DS_PASSIVE
    m->screen[6] = 1;
#endif
    m->paints++;
}

/* GUI_INIT is the saved event type after the stock handler returns.
 * The native window manager owns clipping, paint dispatch and publication.
 */
u32 static_menu(struct menu *m, u32 event)
{
    if (event == CANCEL && m->phase == WAITING)
        m->phase = FINISHED;
#ifdef PRISM_5DS_PASSIVE
    /* All dismissals must pass through the quiet retire path. */
    if (event != GUI_INIT) return m->phase;
#endif
    if (!((m->phase == WAITING && event == GUI_INIT) ||
          (m->phase == OPEN && event == DISMISS)))
        return m->phase;

    volatile u32 *g = m->manager;
    const u32 *r = m->root;
    if (*m->ready != 1 || g[7] != 1 || g[6] != 7 ||
        g[8] || g[9] || g[11] || !r || g[4] != (u32)r ||
        g[3] != (u32)(event == GUI_INIT ? r : m->window) ||
        r[0] != g[5] || !r[1] || r[3] || r[4] || r[5] ||
        r[6] != STRIDE || r[7] != ROWS || !surface(m) || m->screen[6])
        return m->phase;

    m->phase = BUSY;
    if (event == DISMISS) {
        m->destroy(m->window);
        m->window = 0;
        return m->phase = FINISHED;
    }
    if (!valid_image(m->image, m->size))
        return m->phase = FAILED;
    m->window = m->create(X, Y, WIDTH, HEIGHT, paint, m);
    if (!m->window || ((u32)m->window & 3))
        return m->phase = FAILED;
    m->phase = OPEN;
    m->show(m->window);
    return m->phase;
}
