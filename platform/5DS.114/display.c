/* SPDX-License-Identifier: GPL-2.0-or-later */
/* EOS 5DS 1.1.4. Only redraw_task owns the private RGBA frame.
 * The stock compositor retains Canon's source and rotates its own outputs.
 * No proven handoff exists for an extra layer on this port. */
#include "dryos.h"
#include "bmp.h"
#include "boot-hack.h"
#include "tasks.h"

#define FRAME_BYTES (BMP_VRAM_SIZE * sizeof(uint32_t))

/* FE45B3F8 sets DB58 last. FE45B4BA clears it but leaves DB5C
 * populated. FE2BF93C places MARV immediately after the pixel block.
 * Read only metadata. Neither the descriptor nor its pixels belong to ML. */
struct MARV *eos5ds_screen(void)
{
    const volatile uint32_t *ready = (const volatile uint32_t *)0xdb58;
    struct MARV * const volatile *slot = &_rgb_vram_info;
    if (*ready != 1) return NULL;
    struct MARV *p = *slot;
    uintptr_t addr = (uintptr_t)p;
    uintptr_t physical = addr & ~0x40000000u;
    if ((addr & 0x80000003u) || physical < 0x00400000u + FRAME_BYTES ||
        physical > 0x40000000u - 44) return NULL;

    const volatile struct MARV *m = p;
    if (m->signature != 0x5652414d || (uintptr_t)m->bitmap_data != addr - FRAME_BYTES ||
        m->opacity_data || m->flags != 0x05000004 || m->width != 960 || m->height != 540 ||
        (uintptr_t)m->pmem != addr + 28 || *slot != p || *ready != 1) return NULL;
    return p;
}

/* Completion is for offline inspection only. A frame is valid only between
 * successful conversion and the next write or retirement by this task. */
uint32_t *eos5ds_frame;
uint32_t eos5ds_frame_valid;

/* Property delivery may preempt conversion while bmp_lock is held.
 * It never takes that lock, dereferences frame storage or posts GUI events. */
void eos5ds_display_changed(void)
{
    if (ml_tasks_running()) bmp_request_refresh();
    __atomic_store_n(&eos5ds_frame_valid, 0, __ATOMIC_RELEASE);
}

void refresh_yuv_from_rgb(void)
{
    /* Synchronous callers must not race the registered renderer. */
    if (ml_tasks_running()) bmp_request_refresh();
}

void rgba_buffer_clear(void)
{
    if (!bmp_vram() || !bmp_lock || IS_ERROR(bmp_lock) || ml_shutdown_requested ||
        AcquireRecursiveLock(bmp_lock, 20)) return;
    if (!ml_shutdown_requested)
    {
        memset(BMP_VRAM_START(bmp_vram()), COLOR_TRANSPARENT_BLACK, BMP_VRAM_SIZE);
        bmp_request_refresh();
    }
    ReleaseRecursiveLock(bmp_lock);
}

static void retire_frame(void)
{
    __atomic_store_n(&eos5ds_frame_valid, 0, __ATOMIC_RELEASE);
    uint32_t *old = eos5ds_frame;
    eos5ds_frame = NULL;
    if (old) free(old);
}

static int current(struct MARV *screen)
{
    return ml_tasks_running() && !eos5ds_menu_pending() &&
           DISPLAY_IS_ON && eos5ds_screen() == screen;
}

static int convert_frame(struct MARV *screen)
{
    const uint8_t *src = BMP_VRAM_START(bmp_vram());
    if (!src || !current(screen)) return 0;
    /* Claim this request before writing. A new request during the conversion
     * survives for the next pass. Discard partial frames on cancellation. */
    __atomic_exchange_n(&ml_refresh_display_needed, 0, __ATOMIC_ACQ_REL);
    __atomic_store_n(&eos5ds_frame_valid, 0, __ATOMIC_RELEASE);
    for (unsigned i = 0; i < BMP_VRAM_SIZE; i += BMPPITCH)
    {
        if (!current(screen) || __atomic_load_n(&ml_refresh_display_needed, __ATOMIC_ACQUIRE))
            return 0;
        for (unsigned x = i; x < i + BMPPITCH; x++)
            eos5ds_frame[x] = indexed2rgb(src[x]);
    }
    if (!current(screen) || __atomic_load_n(&ml_refresh_display_needed, __ATOMIC_ACQUIRE))
        return 0;
    __atomic_store_n(&eos5ds_frame_valid, 1, __ATOMIC_RELEASE);
    /* A property callback between the last check and publication could
     * have invalidated the previous frame. Preserve its retry request. */
    if (!current(screen) || __atomic_load_n(&ml_refresh_display_needed, __ATOMIC_ACQUIRE))
    {
        __atomic_store_n(&eos5ds_frame_valid, 0, __ATOMIC_RELEASE);
        return 0;
    }
    return 1;
}

void refresh_yuv_from_rgb_task(void *unused)
{
    TASK_LOOP
    {
        struct MARV *screen = DISPLAY_IS_ON ? eos5ds_screen() : NULL;
        if (!screen || screen != rgb_vram_info)
        {
            if (eos5ds_frame) bmp_request_refresh();
            retire_frame();
            rgb_vram_info = screen;
        }
        if (screen && ml_tasks_running() && !eos5ds_menu_pending() &&
            bmp_vram() && bmp_lock && !IS_ERROR(bmp_lock) &&
            __atomic_load_n(&ml_refresh_display_needed, __ATOMIC_ACQUIRE))
        {
            /* No extra allocation during initialization or idle waits. */
            if (!eos5ds_frame)
                eos5ds_frame = __mem_malloc(FRAME_BYTES, MEM_KEEP_RESERVE, __FILE__, __LINE__);
            if (!eos5ds_frame)
            {
                msleep(500);
                continue;
            }
            if (!AcquireRecursiveLock(bmp_lock, 20))
            {
                int done = convert_frame(screen);
                if (ReleaseRecursiveLock(bmp_lock)) break;
                if (!done) bmp_request_refresh();
            }
        }
        if (!ml_shutdown_requested) msleep(50);
    }
    retire_frame();
    rgb_vram_info = NULL;
}
