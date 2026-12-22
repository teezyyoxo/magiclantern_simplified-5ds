#ifndef __BOOT_HACK_H_
#define __BOOT_HACK_H_

int magic_is_off();
void _disable_ml_startup();
#ifdef CONFIG_5DS_114
/* The first button event may arrive long after the GUI starts. */
extern volatile int ml_gui_running;
void ml_startup_failed(void);
int eos5ds_startup_admitted(unsigned needed);
int ml_tasks_running(void);
#endif

/* Blocks execution until config is read */
void hold_your_horses();

#endif // __BOOT_HACK_H
