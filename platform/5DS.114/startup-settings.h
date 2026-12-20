/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once

/* Discovery is informational only. A failed stat can mean missing or unreadable. */
enum settings_status { SETTINGS_ABSENT, SETTINGS_OK, SETTINGS_INVALID, SETTINGS_IO_ERROR };
struct startup_inventory {
    unsigned settings, examined, candidates, limit_reached;
};

extern struct startup_inventory startup_inventory;
void load_startup_settings(void);
