#include <stdint.h>

#define CARD_LED (*(volatile uint32_t *)0xD20B089Cu)
#define LED_ON   0x000D0002u
#define LED_OFF  0x000C0003u

extern void msleep(int milliseconds);

volatile uint32_t prism_boot_stage;

void boot_pre_init_task(void)
{
    prism_boot_stage = 0x50524901;
#ifdef ML_DIAG_PRE_INIT
    ML_DIAG_PRE_INIT;
#endif
    CARD_LED = LED_OFF;
}

void boot_post_init_task(void)
{
    prism_boot_stage = 0x50524902;
#ifdef ML_DIAG_POST_INIT
    ML_DIAG_POST_INIT;
#endif

    for (int i = 0; i < 3; i++)
    {
        CARD_LED = LED_ON;
        msleep(250);
        CARD_LED = LED_OFF;
        msleep(250);
    }

    prism_boot_stage = 0x50524903;
}
