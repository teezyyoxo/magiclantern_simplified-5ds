/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "dryos.h"
#include "config.h"
#include "bmp.h"
#include "module.h"
#include "startup-settings.h"

#if defined(CONFIG_MODULES) || defined(CONFIG_TCC) || defined(CONFIG_CONFIG_FILE)
#error 5DS startup supports read-only settings and module inventory only
#endif

struct startup_inventory startup_inventory;
extern struct config_var _config_vars_start[], _config_vars_end[];

static char *trim(char *s)
{
    while (*s == ' ' || *s == '\t') s++;
    char *end = s + strlen(s);
    while (end > s && (end[-1] == ' ' || end[-1] == '\t' || end[-1] == '\r'))
        *--end = 0;
    return s;
}

/* Accept only two menu preferences, ignoring all other keys. Stage the
 * values until the entire file passes. Never invoke a change callback. */
static int parse_settings(char *buf, unsigned size)
{
    int first = 0, upside_down = -1;
    for (unsigned i = 0; i < size; i++)
        if (!buf[i]) return 0;
    buf[size] = 0;
    for (char *p = buf; *p; )
    {
        char *line = p;
        while (*p && *p != '\n') p++;
        if (*p) *p++ = 0;
        line = trim(line);
        if (!*line || *line == '#') continue;
        char *eq = strchr(line, '=');
        if (!eq) return 0;
        *eq++ = 0;
        char *key = trim(line);
        char *value = trim(eq);
        if (!strcmp(key, "menu.upside.down"))
        {
            if (upside_down != -1 || (*value != '0' && *value != '1') || value[1])
                return 0;
            upside_down = *value - '0';
        }
        else if (!strcmp(key, "menu.first"))
        {
            /* Standard top-level icons Audio through Help. */
            if (first || *value != '-') return 0;
            if (!strcmp(value, "-10")) first = ICON_ML_INFO;
            else if (value[1] >= '1' && value[1] <= '9' && !value[2])
                first = -(value[1] - '0');
            else return 0;
        }
    }
    for (struct config_var *v = _config_vars_start; v < _config_vars_end; v++)
    {
        if (v->change_cbr) continue;
        if (first && !strcmp(v->name, "menu.first")) *v->value = first;
        if (upside_down != -1 && !strcmp(v->name, "menu.upside.down")) *v->value = upside_down;
    }
    return 1;
}

static unsigned read_settings(void)
{
    const char *path = "ML/SETTINGS/magic.cfg";
    uint32_t size = 0;
    if (FIO_GetFileSize(path, &size)) return SETTINGS_ABSENT;
    if (!size || size > 16384) return SETTINGS_INVALID;
    char *buf = fio_malloc(size + 1);
    if (!buf) return SETTINGS_IO_ERROR;
    FILE *file = FIO_OpenFile(path, O_RDONLY | O_SYNC);
    unsigned status = SETTINGS_IO_ERROR;
    if (file)
    {
        int bytes = FIO_ReadFile(file, buf, size);
        FIO_CloseFile(file);
        if (bytes == (int)size)
            status = parse_settings(buf, size) ? SETTINGS_OK : SETTINGS_INVALID;
    }
    fio_free(buf);
    return status;
}

static int module_candidate(const struct fio_file *f)
{
    if (f->mode & (ATTR_DIRECTORY | ATTR_VOLUME) || f->name[0] == '.' || f->name[0] == '_')
        return 0;
    unsigned n = 0;
    while (n < sizeof(f->name) && f->name[n]) n++;
    if (n < 4 || n > MODULE_NAME_LENGTH + 3) return 0;
    const char *ext = f->name + n - 3;
    return !strcmp(ext, ".mo") || !strcmp(ext, ".MO");
}

void load_startup_settings(void)
{
    struct startup_inventory result = { .settings = read_settings() };
    struct fio_file f = {0};
    struct fio_dirent *dir = FIO_FindFirstEx(MODULE_PATH, &f);
    if (dir && !IS_ERROR(dir))
    {
        do
        {
            result.candidates += module_candidate(&f);
            if (++result.examined == 128)
            {
                result.limit_reached = 1;
                break;
            }
            memset(&f, 0, sizeof(f));
        } while (!FIO_FindNextEx(dir, &f));
        FIO_FindClose(dir);
    }
    startup_inventory = result;
}
