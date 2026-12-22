/* EOS 5DS 1.1.4, offline packet fixture only. No display hooks or I/O.
 * The caller owns the complete, immutable snapshots and exclusive scratch.
 * Releasing or reusing a queued surface is outside this function's contract.
 */
#include <stdint.h>

enum {
    WIDTH = 960, HEIGHT = 540, PIXELS = WIDTH * HEIGHT,
    WORDS = 0x300 / 4, DEST = 12 / 4, L0 = 0x48 / 4,
    LAYER = 0x3c / 4, L1 = L0 + LAYER, SURFACE = 0x20 / 4,
    RGBA = 0x05000004, YUV = 0x01000102
};

struct snapshot {
    uint32_t ready, visible, valid, pending;
    uint32_t generation, expected, current;
    uint32_t rgb[7], a[7], b[7], overlay[7];
};

struct span { uint32_t base, length; };

static int same(const uint32_t *a, const uint32_t *b, unsigned count)
{
    for (unsigned i = 0; i < count; i++)
        if (a[i] != b[i]) return 0;
    return 1;
}

static int surface(const uint32_t *s, uint32_t format)
{
    const uint32_t bytes = PIXELS * (format & 15);
    return s[0] == 0x5652414d && (!!s[2] == (format == YUV)) &&
           s[3] == format && s[4] == WIDTH && s[5] == HEIGHT &&
           s[6] == s[1] + bytes + 28;
}

static int disjoint(struct span *ranges, unsigned count)
{
    for (unsigned i = 0; i < count; i++)
    {
        uint32_t addr = ranges[i].base;
        uint32_t base = addr & ~0x40000000u;
        uint32_t size = ranges[i].length;
        if ((addr & 0x80000003u) || !base || base > 0x40000000u - size) return 0;
        ranges[i].base = base;
        for (unsigned j = 0; j < i; j++)
            if (base < ranges[j].base + ranges[j].length && ranges[j].base < base + size)
                return 0;
    }
    return 1;
}

/* Accept only the normal full-screen setup produced by this ROM. The five
 * layer setters produce the same first eight words for slots zero and one.
 * Check the other slots before copying. The base layer stays intact. */
int lcd_packet(uint32_t *out, const uint32_t *stock, const struct snapshot *s)
{
    static const uint32_t header[] = {0x03c00000, 0x0100021c, 0x00010100};
    static const uint32_t layer[] = {0x03000100, 1, 0x03000000, 0xff010500,
                                     0, HEIGHT << 16, WIDTH, 0x00010000};
    if (!out || !stock || !s || (((uintptr_t)out | (uintptr_t)stock | (uintptr_t)s) & 3))
        return 0;
    if (s->ready != 1 || s->visible != 1 || s->valid != 1 || s->pending ||
        !s->generation || s->generation != s->expected ||
        !surface(s->rgb, RGBA) || !surface(s->a, YUV) || !surface(s->b, YUV) ||
        !surface(s->overlay, RGBA)) return 0;

    /* The observed address setup passes bits 29..8 to the interface.
     * Require aligned surfaces here until the low-bit handling is known. */
    if ((s->rgb[1] | s->a[1] | s->a[2] | s->b[1] | s->b[2] | s->overlay[1]) & 255)
        return 0;
    if (stock[0x44 / 4] != 0x01000000 || stock[0x274 / 4] ||
        stock[0x280 / 4] || stock[0x284 / 4]) return 0;

    struct span ranges[] = {
        {(uintptr_t)out, WORDS * 4}, {(uintptr_t)stock, WORDS * 4}, {(uintptr_t)s, sizeof *s},
        {s->rgb[1], 4 * PIXELS + 44}, {s->overlay[1], 4 * PIXELS + 44},
        {s->a[1], 2 * PIXELS + 44}, {s->a[2], PIXELS},
        {s->b[1], 2 * PIXELS + 44}, {s->b[2], PIXELS}
    };
    if (!disjoint(ranges, sizeof ranges / sizeof *ranges)) return 0;
    const uint32_t *dest = s->current == s->a[6] - 28 ? s->a : s->b;
    if (dest[6] - 28 != s->current || !same(stock, header, DEST) ||
        !same(stock + DEST, dest, 7) || !same(stock + L0, layer, SURFACE) ||
        !same(stock + L0 + SURFACE, s->rgb, 7)) return 0;
    for (unsigned i = L1; i < L0 + 8 * LAYER; i++)
        if (stock[i]) return 0;

    for (unsigned i = 0; i < WORDS; i++) out[i] = stock[i];
    for (unsigned i = 0; i < SURFACE; i++) out[L1 + i] = stock[L0 + i];
    for (unsigned i = 0; i < 7; i++) out[L1 + SURFACE + i] = s->overlay[i];
    return 1;
}
