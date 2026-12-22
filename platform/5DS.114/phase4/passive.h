/* SPDX-License-Identifier: GPL-2.0-or-later
 * V11 only. Borrow the GUI's CPU surface. Never ask the display processor
 * to present it. The next independent Canon refresh owns cache maintenance.
 */
enum { MAX_RUNS = 3072 };
static struct {
    uint16_t row[HEIGHT];
    uint16_t end[MAX_RUNS];
    u32 color[MAX_RUNS];
} underlay;
_Static_assert(sizeof(underlay) == 19392, "bounded underlay");

/* Save only the pixels we will cover. Coalesce repeated rows and runs.
 * If the stock image is too complex, leave it completely untouched. */
static int save_underlay(const struct menu *m)
{
    u32 n = 0;
    for (u32 y = 0; y < HEIGHT; y++) {
        const u32 *src = m->pixels + (Y + y) * STRIDE + X;
        if (y) {
            const u32 *prev = src - STRIDE;
            u32 x = 0;
            while (x < WIDTH && src[x] == prev[x]) x++;
            if (x == WIDTH) {
                underlay.row[y] = underlay.row[y-1];
                continue;
            }
        }
        underlay.row[y] = n;
        for (u32 x = 0; x < WIDTH; n++) {
            if (n == MAX_RUNS) return 0;
            u32 c = src[x++];
            while (x < WIDTH && src[x] == c) x++;
            underlay.color[n] = c;
            underlay.end[n] = x;
        }
    }
    return 1;
}

/* Restore a clean, still topmost surface on an ordinary dismissal only.
 * Preserve any pixel that Canon has already replaced. Never do this work
 * during shutdown or when a display command is outstanding. */
static void restore_underlay(const struct menu *m)
{
    const struct image *im = m->image;
    for (u32 y = 0; y < HEIGHT; y++) {
        u32 *dst = m->pixels + (Y + y) * STRIDE + X;
        u32 n = underlay.row[y], x = 0;
        for (u32 j = im->offsets[y]; j < im->offsets[y+1]; j++) {
            u32 run = im->runs[j], right = x + (run >> 4);
            u32 color = im->palette[run & 15];
            while (x < right) {
                if (n >= MAX_RUNS || underlay.end[n] <= x) return;
                u32 end = underlay.end[n];
                do {
                    if (dst[x] == color) dst[x] = underlay.color[n];
                    x++;
                } while (x < right && x < end);
                if (x == end) n++;
            }
        }
    }
    __asm__ volatile ("dsb sy" ::: "memory");
}

/* Same visible bit as FE488F64. FE488876 selects the owner, sets the
 * clip, invokes the draw callback and restores both. Unlike FE488F48 it
 * does not enter the recursive repaint and synchronous sender. */
static void stage_window(u32 *node)
{
    typedef void (*draw_rect)(u32 *, u32, u32, u32, u32);
    /* FE488AB4 skips splitting root redraws around this node when +8
     * is set. FE488A48 still composites it after the stock background.
     * An opaque node would turn one root request into four sends. */
    node[2] = 1;
    node[1] = 1;
    FN(draw_rect, 0xfe488876)(node, X, Y, WIDTH, HEIGHT);
}
