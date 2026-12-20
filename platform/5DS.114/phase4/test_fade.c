/* SPDX-License-Identifier: GPL-2.0-or-later
 * Exercise the application startup fade with synchronous timer overruns.
 * No real timer, lamp, startup task or Canon service runs here. */
#include "init.c"

#define CHECK(cond) do { if (!(cond)) return __LINE__; } while (0)
static int lamp, error, result, expiry, ticks;
static timerCbr_t pending;
static void *context;

void _card_led_on(void) { lamp = 1; }
void _card_led_off(void) { lamp = 0; }

static int schedule(int at, timerCbr_t fire, timerCbr_t late, void *arg)
{
    if (pending || fire == late || !fire || !late)
    {
        error = 1;
        return 5;
    }
    expiry = at & 0xfffff;
    if (result == 0x15)
        late(expiry, arg);
    else if (!(result & 1))
    {
        pending = fire;
        context = arg;
    }
    return result;
}

int SetHPTimerAfterNow(int delay, timerCbr_t fire, timerCbr_t late, void *arg)
{
    if (delay != 1000)
        error = 1;
    return schedule(0xffc00 + delay, fire, late, arg);
}

int SetHPTimerNextTick(int last, int delay, timerCbr_t fire, timerCbr_t late, void *arg)
{
    if (last != expiry || delay <= 0 || delay > 16000)
        error = 1;
    ticks++;
    return schedule(last + delay, fire, late, arg);
}

static void advance(void)
{
    timerCbr_t fire = pending;
    pending = NULL;
    fire(expiry, context);
}

int test_fade(void)
{
    lamp = 1;
    result = 0x17;
    start_led_fade();
    CHECK(!lamp && !pending && !error);
    lamp = 1;
    result = 0x15;
    start_led_fade();
    CHECK(!lamp && !pending && !error && !ticks);

    result = 2;
    start_led_fade();
    CHECK(pending && context);
    result = 0x15;
    advance();
    CHECK(!lamp && !pending && !error && ticks == 1);
    result = 2;
    start_led_fade();
    CHECK(pending);
    result = 5;
    advance();
    CHECK(!lamp && !pending && !error && ticks == 2);

    result = 2;
    start_led_fade();
    CHECK(pending);
    advance();
    CHECK(lamp && pending && expiry < 16000);
    while (pending && ticks < 160)
        advance();
    CHECK(!error && !lamp && !pending && ticks > 100);
    return 0;
}
