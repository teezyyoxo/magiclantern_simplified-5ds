/** \file
 * Entry points into the firmware image.
 *
 * EOS 5DS 1.1.4. This list contains inherited 5DS R candidates.
 * The Phase 4 core links only the reviewed startup and task subset.
 *
 */
/*
 * Copyright (C) 2019 Magic Lantern Team
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of the GNU General Public License
 * as published by the Free Software Foundation; either version 2
 * of the License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the
 * Free Software Foundation, Inc.,
 * 51 Franklin Street, Fifth Floor,
 * Boston, MA  02110-1301, USA.
 */

#include <stub.h>


/** Startup **/
NSTUB(MAIN_FIRMWARE_ADDR, firmware_entry)
THUMB_FN(0xfe0ee2dc,  pre_cstart_func) // needed to easily patch for compacting firmware_entry and cstart regions
THUMB_FN(0xFE0EE2FC,  cstart)
ARM32_FN(0xFE3F4518,  bzero32)
ARM32_FN(0xFE3F3FC8,  create_init_task)
THUMB_FN(0xFE0EE524,  init_task)

/** Tasks **/
#ifndef PRISM_TASK_CORE
DATA_PTR(    0x44D4,  current_interrupt)
DATA_PTR(    0x44F4,  current_task)
DATA_PTR(    0x46EC,  task_dispatch_hook) // 80000848 passes reason, previous, next
THUMB_FN(0x80001722,  task_trampoline)    // 800017D0 loads the odd initial PC
#endif
ARM32_FN(0xFE3F4500,  msleep)
ARM32_FN(0xFE3F4478,  task_create)
#ifndef PRISM_TASK_CORE
THUMB_FN(0x80001358,  get_task_info_by_id)

/* 5DS.114 ARM veneers to the low-RAM Thumb system interfaces.
 * The unmodified offline task core does not import these functions. */
ARM32_FN(0xFE3F44D0, create_named_semaphore) // KerSem, 18C0
ARM32_FN(0xFE3F44E0, take_semaphore)         // EndGuiInit, FE461738
ARM32_FN(0xFE3F4480, give_semaphore)         // EndGuiInit, FE461752
ARM32_FN(0xFE3F4460, msg_queue_create)       // GuiMainQueue, FE12B2A8
ARM32_FN(0xFE3F4490, msg_queue_post)         // FE12B1BE
ARM32_FN(0xFE3F4498, msg_queue_receive)      // FE12B210
ARM32_FN(0xFE3F4318, CreateRecursiveLock)    // KerMisc 2306 -> KerRLock 324C
ARM32_FN(0xFE3F4328, AcquireRecursiveLock)   // QIF, FE45A2AC
ARM32_FN(0xFE3F4330, ReleaseRecursiveLock)   // QIF, FE45A2E6

/* GuiMainTask and EndGuiInit, verified statically. */
DATA_PTR(0x00004B80, gui_main_struct)        // queue +30, count +0C
THUMB_FN(0xFE12B1F0, gui_main_task)          // task entry supplied at FE12B2BC
THUMB_FN(0xFE461728, gui_init_end)
THUMB_FN(0xFE480074, SetGUIRequestMode)
/* FE12B396 forwards R0..R2 to the type-zero queue producer FE12B188. */
THUMB_FN(0xFE12B396, GUI_Control)

/* FE61AFA2 installs the current controller at DA6C + 8.
 * CreateDialogBox at FE48CCFA stores the callback from R2 at +64.
 * The three handlers are compared as Thumb pointers, never invoked by ML. */
DATA_PTR(0x0000DA6C, gui_task_list)
THUMB_FN(0xFE4250CE, PlayMain_handler)           // FE4263CC
THUMB_FN(0xFE307A02, PlayMovieGuideApp_handler) // FE307D08
THUMB_FN(0xFE68E57C, ShootOlcApp_handler)       // FE68EC64
DATA_PTR(0x0000FF30, LiveViewApp_dialog)        // FE395CAA, FFD4 - A4
THUMB_FN(0xFE48CEF2, dialog_redraw)             // FE307D2C and FE4DEF2E

/* Read-only property delivery. FE1120CE registers the callbacks at
 * FE112020 and FE112026. The latter tail-calls cleanup at FE11207E. */
THUMB_FN(0xFE465C12, prop_register_slave)
THUMB_FN(0xFE4661F4, _prop_cleanup)

/** Interrupts **/
DATA_PTR(   0x1A770,  isr_table_handler)
DATA_PTR(   0x1A774,  isr_table_param)
DATA_PTR(    0x44B4,  post_isr_hook)
DATA_PTR(    0x44B0,  pre_isr_hook)

/** Bitmap **/
DATA_PTR(    0xDB5C,  _rgb_vram_info)                       /* InitializeScreen, FE45B44A */
DATA_PTR(    0xDB60,  bmp_vram_info)                        /* first VRAM buffer, used right after UpdateOSDVram */
THUMB_FN(0xFE268B14,  XimrExe)                             /* RefreshVrmsSurface, FE45CF8E */

/** Debug messages **/
THUMB_FN(     0x268,  DryosDebugMsg)
// Stock console printf and flush. RAM 80007284 calls it via 80006FCC.
THUMB_FN(0xFE465788, uart_printf)

/** Dumper **/
THUMB_FN(0xFE1B1690,  dump_file)

/** Eventprocs (call by name) **/
/* FE112176 uses this variadic dispatcher for DisablePowerSave. */
THUMB_FN(0xFE4658AE,  call)

/* FE460FA0 takes one struct tm pointer. The adjacent routine at FE461008
 * also sets system time and must not be used for a calendar read. */
THUMB_FN(0xFE460FA0, LoadCalendarFromRTC)

/** GUI timers **/
/* FE5DC8A2 and FE5DC8B2 call the relative timer. Both wrappers read the
 * same 20-bit counter and dispatch to FE52B63E. */
THUMB_FN(0xFE52B702, SetHPTimerAfterNow)
THUMB_FN(0xFE52B752, SetHPTimerNextTick)
/* MenuMain schedules the date callback at FE64AA48 and keeps its
 * handle at FC64. FE6DE12E calls the no-argument cancellation wrapper. */
THUMB_FN(0xFE46D90C, SetTimerAfter)
THUMB_FN(0xFE46D97E, CancelTimer)
THUMB_FN(0xFE64AA64, CancelDateTimer)

/** MPU communication **/
THUMB_FN(0xFE54B4AA,  mpu_recv)                             // passed as last argument by InitializeIntercom and eventually stored into mpu_recv_cbr
DATA_PTR(    0xA2B8,  mpu_recv_cbr)
DATA_PTR(   0x30644,  mpu_recv_ring_buffer)                 // ring buffer used in SIO3_ISR, subroutine that processes two chars at a time
DATA_PTR(    0xA294,  mpu_recv_ring_buffer_tail)            // ring buffer index incremented in the above subroutine
THUMB_FN(0xFE323B9E,  mpu_send)                             // "dwSize < TXBD_DATA_SIZE"
DATA_PTR(   0x30784,  mpu_send_ring_buffer)                 // ring buffer used in mpu_send
DATA_PTR(    0xA29C,  mpu_send_ring_buffer_tail)            // ring buffer index incremented in mpu_send

/* 5DS.114 FileIO wrappers. FE0AEBFA..FE0AEC34 covers the complete
 * create/write/close/open/read/close/remove sequence. Use the 64-bit
 * seek at FE46DC28, not the 32-bit adapter at FE46DCA8. */
THUMB_FN(0xFE46DA6C, _FIO_OpenFile)
THUMB_FN(0xFE46DAE2, _FIO_CreateFile)
THUMB_FN(0xFE46DB4C, _FIO_RemoveFile)
THUMB_FN(0xFE46DBB8, _FIO_ReadFile)
THUMB_FN(0xFE46DC28,  FIO_SeekSkipFile)
THUMB_FN(0xFE46DCCA, _FIO_WriteFile)
THUMB_FN(0xFE46DD38,  FIO_CloseFile)
THUMB_FN(0xFE46DE24, _FIO_GetFileSize)
THUMB_FN(0xFE46E326, _FIO_CreateDirectory)
THUMB_FN(0xFE46E6EE, _FIO_FindFirstEx)
THUMB_FN(0xFE46E782,  FIO_FindNextEx)
THUMB_FN(0xFE46E804,  FIO_FindClose)

/** Memory allocation **/
/* FE32537C..FE32539E and the malloc report share the 22BDC heap.
 * DMA wrappers use the fallible 80009354 path, not the asserting
 * adapter at 80009392. FE0CB92A and FE0CB968 pair the same block. */
THUMB_FN(0xFE52BD10, _malloc)
THUMB_FN(0xFE52BD46, _free)
ARM32_FN(0xFE3F43F0, _alloc_dma_memory)
ARM32_FN(0xFE3F44C8, _free_dma_memory)
ARM32_FN(0xFE3F4510, _AllocateMemory)
ARM32_FN(0xFE3F4520, _FreeMemory)
ARM32_FN(0xFE3F41D8,  GetMemoryInformation)
ARM32_FN(0xFE3F41E0,  GetSizeOfMaxRegion)

/* Resource manager callbacks at 5440 and the 5DS PackMemory list.
 * These dispatchers assert until Canon has installed its callbacks. */
THUMB_FN(0xFE54CB76, AllocateMemoryResource)
THUMB_FN(0xFE54CBA4, AllocateContinuousMemoryResource)
THUMB_FN(0xFE54CC4A, FreeMemoryResource)
THUMB_FN(0xFE4635F0, GetFirstChunkFromSuite)
THUMB_FN(0xFE463E6C, GetNextMemoryChunk)
THUMB_FN(0xFE4633F0, GetMemoryAddressOfMemoryChunk)

/** Memory info **/
THUMB_FN(0xFE3339E8,  malloc_info)   // Malloc Information, FE333A22
THUMB_FN(0xFE19E390,  smemShowFix)
THUMB_FN(0xFE333A80,  sysmem_info)   // System Memory Information, FE333A8A

/** Misc **/
ARM32_FN(    0x1D70,  vsnprintf)
#endif
