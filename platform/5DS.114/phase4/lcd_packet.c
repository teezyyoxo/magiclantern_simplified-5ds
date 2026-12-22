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

/* Offline, single serialized owner. The caller holds the source snapshot
 * and render lock through PREPARE, and excludes replacement during PUBLISH.
 * A real device fence has no binding here. TILE_DONE is test evidence only. */
enum action { PREPARE, PUBLISH, CANCEL, TILE_DONE, REPLY_OK, REPLY_ERROR, PUBLISH_STILL, REPEAT };
enum phase { FREE, READY, SENT, RETIRING, PINNED, STILL };

struct event {
    uint32_t action, ticket, epoch, target;
    uint32_t frame, x, width;
};

struct presentation {
    uint32_t ticket, epoch, target, phase, tiles, replied, source;
    struct snapshot captured;
    uint32_t packet[WORDS];
};

/* Compose synchronously. Only the private display surface is ever queued.
 * Preserve the original word in transparent regions, including Canon alpha.
 * The reviewed V9 menu uses binary coverage. Reject unexpected alpha. */
static int compose(uint32_t *out, const uint32_t *canon, const uint32_t *menu, int compare_only)
{
    unsigned visible = 0;
    for (unsigned i = 0; i < PIXELS; i++)
    {
        uint32_t pixel = menu[i], alpha = pixel >> 24;
        if (alpha != 0 && alpha != 255) return 0;
        visible |= alpha;
        uint32_t result = alpha ? pixel : canon[i];
        if (compare_only)
        {
            if (result != out[i]) return 0;
        }
        else out[i] = result;
    }
    return visible != 0;
}

static int matches(const struct snapshot *a, const struct snapshot *b)
{
    return a->ready == b->ready && a->visible == b->visible &&
           a->valid == b->valid && a->pending == b->pending &&
           a->generation == b->generation && a->expected == b->expected &&
           same(a->rgb, b->rgb, 7) &&
           same(a->a, b->a, 7) && same(a->b, b->b, 7) &&
           same(a->overlay, b->overlay, 7);
}

int lcd_present(struct presentation *p, const struct event *e,
                const struct snapshot *s, const uint32_t *stock)
{
    if (!p || !e || !e->ticket || !e->epoch) return 0;
    if (e->action == PREPARE)
    {
        if (p->phase != FREE || e->ticket <= p->ticket || !s || !stock ||
            e->target != s->current || !e->frame) return 0;
        struct span ranges[] = {
            {(uintptr_t)p, sizeof *p}, {(uintptr_t)e, sizeof *e},
            {(uintptr_t)s, sizeof *s}, {(uintptr_t)stock, WORDS * 4},
            {e->frame, 4 * PIXELS}, {s->rgb[1], 4 * PIXELS + 44},
            {s->overlay[1], 4 * PIXELS + 44}, {s->a[1], 2 * PIXELS + 44},
            {s->a[2], PIXELS}, {s->b[1], 2 * PIXELS + 44}, {s->b[2], PIXELS}
        };
        if (!disjoint(ranges, sizeof ranges / sizeof *ranges) ||
            !lcd_packet(p->packet, stock, s)) return 0;
        p->ticket = e->ticket;
        if (!compose((uint32_t *)s->overlay[1], (const uint32_t *)s->rgb[1],
                     (const uint32_t *)e->frame, 0)) return 0;
        /* Use the original single-layer setup. Only its MARV changes. */
        for (unsigned i = 0; i < 7; i++) p->packet[L0 + SURFACE + i] = s->overlay[i];
        for (unsigned i = 0; i < LAYER; i++) p->packet[L1 + i] = 0;
        p->source = e->frame;
        p->epoch = e->epoch;
        p->target = e->target;
        p->tiles = 0;
        p->replied = 0;
        for (unsigned i = 0; i < sizeof *s; i++)
            ((unsigned char *)&p->captured)[i] = ((const unsigned char *)s)[i];
        p->phase = READY;
        return 1;
    }
    /* One immutable picture for the whole session. A reply permits a
     * fresh CPU packet, never a write to or release of the shared pixels.
     * A changed menu, exposed Canon pixel, or owner forces stock fallback.
     * No exit from STILL or PINNED can return this storage to FREE. */
    if (p->phase == STILL && e->action == REPEAT)
    {
        if (!p->replied || e->ticket <= p->ticket || p->epoch != e->epoch ||
            !stock || !s || e->target != s->current || e->frame != p->source ||
            !matches(&p->captured, s)) return 0;
        const uint32_t *dest = e->target == s->a[6] - 28 ? s->a : s->b;
        if (e->target != dest[6] - 28 || !same(stock, p->packet, DEST) ||
            !same(stock + DEST, dest, 7) ||
            !same(stock + DEST + 7, p->packet + DEST + 7, L0 + SURFACE - DEST - 7) ||
            !same(stock + L0 + SURFACE, s->rgb, 7) ||
            !same(stock + L1, p->packet + L1, WORDS - L1)) return 0;
        if (!compose((uint32_t *)s->overlay[1], (const uint32_t *)s->rgb[1],
                     (const uint32_t *)e->frame, 1)) return 0;
        for (unsigned i = 0; i < 7; i++) p->packet[DEST+i] = dest[i];
        p->ticket = e->ticket;
        p->target = e->target;
        p->replied = 0;
        return 1;
    }
    if (p->phase == FREE || p->ticket != e->ticket || p->epoch != e->epoch ||
        p->target != e->target) return 0;
    if (p->phase == READY)
    {
        if (e->action == CANCEL) { p->phase = FREE; return 1; }
        if (e->action != PUBLISH && e->action != PUBLISH_STILL) return 0;
        if (!s || !stock || p->target != s->current || !matches(&p->captured, s) ||
            !same(p->packet, stock, L0 + SURFACE) ||
            !same(s->rgb, stock + L0 + SURFACE, 7) ||
            !same(s->overlay, p->packet + L0 + SURFACE, 7) ||
            !same(p->packet + L1, stock + L1, WORDS - L1))
        {
            p->phase = FREE;
            return 0;
        }
        p->phase = e->action == PUBLISH_STILL ? STILL : SENT;
        return 1;
    }
    if (p->phase == STILL)
    {
        if (e->action == CANCEL || e->action == REPLY_ERROR) p->phase = PINNED;
        else if (e->action == REPLY_OK && !p->replied) p->replied = 1;
        else return 0;
        return 1;
    }
    if (p->phase == PINNED) return 0;
    switch (e->action)
    {
        case CANCEL:
            if (p->phase != SENT) return 0;
            p->phase = RETIRING;
            break;
        case REPLY_OK:
            if (p->replied) return 0;
            p->replied = 1;
            break;
        case REPLY_ERROR:
            p->phase = PINNED;
            break;
        case TILE_DONE:
            if (p->tiles >= 5 || e->x != 224 * p->tiles ||
                e->width != (p->tiles == 4 ? 64 : 256)) return 0;
            p->tiles++;
            break;
        default: return 0;
    }
    if (p->tiles == 5 && p->replied) p->phase = FREE;
    return 1;
}
