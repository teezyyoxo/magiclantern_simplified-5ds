/* SPDX-License-Identifier: GPL-2.0-or-later
 * Emulator fixture. Include the real static property handler in this test
 * translation unit. No property manager or camera memory is needed. */
#include "propvalues.c"
#include "fps.h"

#define CHECK(cond) do { if (!(cond)) return __LINE__; } while(0)
int test_video(void)
{
    uint32_t mode[] = {1, 2, 2997};
    shooting_mode = SHOOTMODE_MOVIE;
    lv = 1;
    CHECK(!fps_get_current_x1000());
    _prop_handler_PROP_VIDEO_MODE(0, 0, mode, sizeof(mode));
    CHECK(fps_get_current_x1000() == 29970 && video_mode_fps == 30);
    CHECK(video_mode_crop == 1 && video_mode_resolution == 2);
    lv = 0;
    CHECK(!fps_get_current_x1000());
    lv = 1;
    shooting_mode = SHOOTMODE_M;
    CHECK(!fps_get_current_x1000());
    shooting_mode = SHOOTMODE_MOVIE;
    _prop_handler_PROP_VIDEO_MODE(0, 0, (uint32_t *)((char *)mode + 1), sizeof(mode));
    CHECK(!fps_get_current_x1000());
    _prop_handler_PROP_VIDEO_MODE(0, 0, mode, sizeof(mode));
    CHECK(fps_get_current_x1000() == 29970);
    _prop_handler_PROP_VIDEO_MODE(0, 0, NULL, sizeof(mode));
    CHECK(!fps_get_current_x1000());
    mode[0] = mode[1] = 0;
    _prop_handler_PROP_VIDEO_MODE(0, 0, mode, sizeof(mode) - 1);
    CHECK(!fps_get_current_x1000());
    mode[2] = 0;
    _prop_handler_PROP_VIDEO_MODE(0, 0, mode, sizeof(mode));
    CHECK(!fps_get_current_x1000());
    mode[2] = 49;
    _prop_handler_PROP_VIDEO_MODE(0, 0, mode, sizeof(mode));
    CHECK(!fps_get_current_x1000());
    mode[2] = 6001;
    _prop_handler_PROP_VIDEO_MODE(0, 0, mode, sizeof(mode));
    CHECK(!fps_get_current_x1000());
    CHECK(video_mode_crop == 1 && video_mode_resolution == 2 && video_mode_fps == 30);
    mode[2] = 5994;
    _prop_handler_PROP_VIDEO_MODE(0, 0, mode, sizeof(mode));
    CHECK(fps_get_current_x1000() == 59940 && video_mode_fps == 60);
    CHECK(!is_mvr_buffer_almost_full());
    __recording = 1;
    CHECK(is_mvr_buffer_almost_full());
    __recording = 0;
    __recording_custom = 1;
    CHECK(is_mvr_buffer_almost_full());
    return 0;
}
