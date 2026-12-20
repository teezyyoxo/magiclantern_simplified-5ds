/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "dryos.h"
#include "boot-hack.h"

/* Several void INIT_FUNC callbacks only store these handles. Signal
 * failure before the next callback or task can consume an invalid ID.
 * Keep the firmware ABI and the isolated fixtures unchanged. */
extern struct semaphore *__real_create_named_semaphore(const char *, int);
extern struct msg_queue *__real_msg_queue_create(char *, uint32_t);

struct semaphore *__wrap_create_named_semaphore(const char *name, int unlocked)
{
    struct semaphore *sem = __real_create_named_semaphore(name, unlocked);
    if (!sem || IS_ERROR(sem))
        ml_startup_failed();
    return sem;
}

struct msg_queue *__wrap_msg_queue_create(char *name, uint32_t count)
{
    struct msg_queue *queue = __real_msg_queue_create(name, count);
    if (!queue || IS_ERROR(queue))
        ml_startup_failed();
    return queue;
}
