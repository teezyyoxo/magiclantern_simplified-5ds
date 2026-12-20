/* SPDX-License-Identifier: GPL-2.0-or-later
 * 5DS.114 has no verified sensor clock or timer bounds. Report only
 * nominal Canon movie settings. Never read or change timer registers.
 */
#include "dryos.h"
#include "property.h"
#include "lens.h"
#include "fps.h"
#include "audio.h"
#include "math.h"

#if !defined(CONFIG_FPS_FROM_VIDEO_MODE) || defined(FEATURE_FPS_OVERRIDE)
#error 5DS.114 requires read-only video mode reporting
#endif

int fps_get_current_x1000(void)
{
    extern volatile uint32_t video_mode_fps_x100;
    if (!lv || !is_movie_mode()) return 0;
    return video_mode_fps_x100 * 10;
}

int get_current_shutter_reciprocal_x1000(void)
{
    /* Same APEX convention as the fallback in src/fps-engio.c. */
    int tv = lens_info.raw_shutter;
    if (!tv || tv > FASTEST_SHUTTER_SPEED_RAW) return 0;
    return (int)roundf(1000.0f / raw2shutterf(tv));
}

/* This implementation never overrides recording or redirects audio. */
int was_sound_recording_disabled_by_fps_override(void) { return 0; }
int fps_should_record_wav(void) { return 0; }
