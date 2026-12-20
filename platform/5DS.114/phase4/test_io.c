/* SPDX-License-Identifier: GPL-2.0-or-later
 * Isolated ARM fixture. Use the real ML suite logic and FIO_ReadFile
 * with synchronous test callbacks and a synthetic DMA buffer. */
#include "exmem.c"
#include "fio-ml.h"

#define CHECK(cond) do { if (!(cond)) return __LINE__; } while (0)
static int errors, frees, releases, waits, status, no_heap, no_suite, no_chunk;
static int defer_callback;
static alloc_msg_t message;
static struct memSuite suite;
static struct memChunk chunk;
static unsigned int block[16];
static unsigned char transfer[4] = {1, 2, 3, 4};

void ml_assert_handler(char *msg, char *file, int line, const char *func) { errors++; }
const char *get_current_task_name(void) { return "run_test"; }
int streq(const char *a, const char *b) { return 1; }
int printf(const char *fmt, ...) { errors++; return 0; }

void *memcpy(void *dst, const void *src, size_t n)
{
    for (size_t i = 0; i < n; ++i)
        ((unsigned char *)dst)[i] = ((const unsigned char *)src)[i];
    return dst;
}

void *__mem_malloc(size_t n, unsigned int flags, const char *file, unsigned int line)
{
    if (n != sizeof(transfer) || !(flags & MEM_DMA)) errors++;
    return transfer;
}
void __mem_free(void *p) { if (p != transfer) errors++; frees++; }
int _FIO_ReadFile(FILE *fd, void *buf, size_t n)
{
    if (buf != transfer || n != sizeof(transfer)) errors++;
    return status;
}

void *_malloc(size_t n)
{
    if (n != sizeof(message)) errors++;
    return no_heap ? NULL : &message;
}
void _free(void *p) { if (p != &message) errors++; frees++; }
int take_semaphore(struct semaphore *sem, int timeout)
{
    waits++;
    return defer_callback && sem == alloc_sem;
}
int give_semaphore(struct semaphore *sem) { return 0; }

int AllocateMemoryResource(int n, void (*cb)(unsigned, struct memSuite *), unsigned ctx, int type)
{
    if (!defer_callback) cb(ctx, no_suite ? NULL : &suite);
    return 0;
}
int AllocateContinuousMemoryResource(int n, void (*cb)(unsigned, struct memSuite *), unsigned ctx, int type)
{
    return AllocateMemoryResource(n, cb, ctx, type);
}
int FreeMemoryResource(struct memSuite *s, void (*cb)(unsigned), unsigned ctx)
{
    if (s != &suite) errors++;
    releases++;
    cb(ctx);
    return 0;
}
struct memChunk *GetFirstChunkFromSuite(struct memSuite *s) { return no_chunk ? NULL : &chunk; }
struct memChunk *GetNextMemoryChunk(struct memSuite *s, struct memChunk *c) { return NULL; }
void *GetMemoryAddressOfMemoryChunk(struct memChunk *c)
{
    if (c != &chunk) errors++;
    return c->memory_address;
}

int test_io(void)
{
    unsigned char dst[4] = {9, 9, 9, 9};
    FILE *fd = (FILE *)7;
    status = -1;
    CHECK(FIO_ReadFile(fd, dst, 4) == -1);
    status = 0;
    CHECK(FIO_ReadFile(fd, dst, 4) == 0);
    status = 5;
    CHECK(FIO_ReadFile(fd, dst, 4) == -1);
    CHECK(dst[0] == 9 && dst[1] == 9 && dst[2] == 9 && dst[3] == 9);
    status = 2;
    CHECK(FIO_ReadFile(fd, dst, 4) == 2);
    CHECK(dst[0] == 1 && dst[1] == 2 && dst[2] == 9 && dst[3] == 9);
    status = 4;
    CHECK(FIO_ReadFile(fd, dst, 4) == 4 && dst[2] == 3 && dst[3] == 4 && frees == 5);

    _shoot_free_suite(NULL);
    CHECK(!shoot_malloc_suite_int(32) && !waits);
    alloc_sem = (struct semaphore *)2;
    free_sem = (struct semaphore *)4;
    no_heap = 1;
    CHECK(!shoot_malloc_suite_int(32) && !_shoot_malloc(32) && !waits);
    no_heap = 0;
    no_suite = 1;
    CHECK(!shoot_malloc_suite_int(32) && !_shoot_malloc(32) && frees == 7);
    no_suite = 0;
    CHECK(!_shoot_malloc((size_t)-1) && !_shoot_malloc_suite_contig((size_t)-1) && !releases);
    suite.size = 16;
    CHECK(!_shoot_malloc(32) && releases == 1);
    suite.size = 64;
    no_chunk = 1;
    CHECK(!_shoot_malloc(32) && releases == 2);
    no_chunk = 0;
    chunk.size = 64;
    CHECK(!_shoot_malloc(32) && releases == 3);
    chunk.memory_address = block;
    chunk.size = 32;
    CHECK(!_shoot_malloc(32) && releases == 4 && block[0] == 0);
    chunk.size = 64;
    void *p = _shoot_malloc(32);
    CHECK(p == &block[1] && block[0] == (unsigned)&suite);
    _shoot_free(p);
    CHECK(releases == 5 && !errors);
    int before = frees;
    defer_callback = 1;
    CHECK(!shoot_malloc_suite_int(32) && message.timed_out && frees == before);
    allocCBR((unsigned)&message, &suite);
    CHECK(frees == before + 1 && releases == 6 && !errors);
    return 0;
}
