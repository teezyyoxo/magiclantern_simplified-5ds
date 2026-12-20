/* SPDX-License-Identifier: GPL-2.0-or-later
 * Compile the actual dual-slot discovery, property handlers and path selector.
 * The host supplies directory entries and sizes. No task or display runs. */
#include "fio-ml.c"

#if !defined(CONFIG_DUAL_SLOT) || defined(CONFIG_PROP_REQUEST_CHANGE)
#error Expected read-only 5DS dual-slot selection
#endif

_Static_assert(PROP_CARD_SELECT == 0x80040002, "5DS drive property");
static int warnings;

void _load_fonts(void) {}
void redraw_after(int delay) {}
int bmp_printf(uint32_t font, int x, int y, const char *fmt, ...)
{
    warnings++;
    return 0;
}

int test_card_paths(const char *path, uint32_t *selection, unsigned size, char *result)
{
    warnings = 0;
    _find_ml_card();
    _prop_handler_PROP_CARD_SELECT(PROP_CARD_SELECT, NULL, selection, size);
    result[0] = get_ml_card()->drive_letter[0];
    result[1] = get_shooting_card()->drive_letter[0];
    fixup_filename(result + 2, path, FIO_MAX_PATH_LENGTH);

    // Copy at most five bytes. Treat percent signs literally even without a NUL.
    union { uint32_t words[2]; char bytes[8]; } suffix = { .bytes = "%sABCDEF" };
    _prop_handler_PROP_DCIM_DIR_SUFFIX(PROP_DCIM_DIR_SUFFIX, NULL, suffix.words, sizeof(suffix));
    if (strncmp(get_dcim_dir_suffix(), "%sABC", 6))
        return -1;
    _prop_handler_PROP_DCIM_DIR_SUFFIX(PROP_DCIM_DIR_SUFFIX, NULL, suffix.words, 2);
    if (strncmp(get_dcim_dir_suffix(), "%s", 3))
        return -1;
    return warnings;
}
