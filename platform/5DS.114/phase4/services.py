"""Reviewed 5DS.114 Thumb entry points and direct stock BL call sites."""

SERVICES = {
    "call": (0xfe4658ae, (0xfe112176, 0xfe0a0900, 0xfe0a5b30)),
    "uart_printf": (0xfe465788, (0xfe0a3820, 0xfe0a3744)),
    # No direct caller identified. Check the request, callback, cache and
    # diagnostic in the wrapper itself and replay both paths in test_clock.
    "LoadCalendarFromRTC": (0xfe460fa0, ()),
    "SetTimerAfter": (0xfe46d90c, (0xfe64aa1a, 0xfe64aa48, 0xfe52d3ee)),
    "CancelTimer": (0xfe46d97e, (0xfe64aa74, 0xfe107f06)),
    "CancelDateTimer": (0xfe64aa64, (0xfe6de12e,)),
    "SetHPTimerAfterNow": (0xfe52b702, (0xfe5dc8a2, 0xfe5dc8b2)),
    # The five-argument wrapper has no identified external caller. Both
    # outgoing calls are checked against those of the relative timer.
    "SetHPTimerNextTick": (0xfe52b752, ()),
    "prop_register_slave": (0xfe465c12, (0xfe0a5afc, 0xfe1120ce, 0xfe111b26)),
    "_prop_cleanup": (0xfe4661f4, (0xfe0f0660, 0xfe111afa, 0xfe1681a8)),
    "GUI_Control": (0xfe12b396, (0xfe0f1a1a, 0xfe1bab28)),
    "dialog_redraw": (0xfe48cef2, (0xfe307d2c, 0xfe426586, 0xfe4def2e, 0xfe68efca)),
    "_FIO_OpenFile": (0xfe46da6c, (0xfe0aec18, 0xfe12cf9a, 0xfe4b03ee)),
    "_FIO_CreateFile": (0xfe46dae2, (0xfe0aebfa, 0xfe4b03aa)),
    "_FIO_RemoveFile": (0xfe46db4c, (0xfe0aec34, 0xfe3cdb66)),
    "_FIO_ReadFile": (0xfe46dbb8, (0xfe0aec28, 0xfe12cfbc, 0xfe4d413a)),
    "FIO_SeekSkipFile": (0xfe46dc28, (0xfe4d4110, 0xfe46dcb4)),
    "_FIO_WriteFile": (0xfe46dcca, (0xfe0aec0a, 0xfe4b046c)),
    "FIO_CloseFile": (0xfe46dd38, (0xfe0aec10, 0xfe0aec2e, 0xfe12cfd4)),
    "_FIO_GetFileSize": (0xfe46de24, (0xfe12cf7a, 0xfe0cb924)),
    "_FIO_CreateDirectory": (0xfe46e326, (0xfe362632, 0xfe181848)),
    "_FIO_FindFirstEx": (0xfe46e6ee, (0xfe2797f4, 0xfe18185c)),
    "FIO_FindNextEx": (0xfe46e782, (0xfe2798bc, 0xfe3391b4)),
    "FIO_FindClose": (0xfe46e804, (0xfe2798c6, 0xfe3391be)),
    "_malloc": (0xfe52bd10, (0xfe32537c, 0xfe325392, 0xfe26b83a)),
    "_free": (0xfe52bd46, (0xfe32539e, 0xfe3253b4, 0xfe26bef8)),
    "AllocateMemoryResource": (0xfe54cb76, (0xfe2b22c0, 0xfe2b2328)),
    "AllocateContinuousMemoryResource": (0xfe54cba4, (0xfe2b22ba, 0xfe2b2322)),
    "FreeMemoryResource": (0xfe54cc4a, (0xfe2b21f0, 0xfe25c680)),
    "GetFirstChunkFromSuite": (0xfe4635f0, (0xfe463ec2, 0xfe115108)),
    "GetNextMemoryChunk": (0xfe463e6c, (0xfe463edc, 0xfe11513a)),
    "GetMemoryAddressOfMemoryChunk": (0xfe4633f0, (0xfe463eea, 0xfe11511e)),
}

# Stock callers enter these two ARM veneers via BLX.
DMA = {
    "_alloc_dma_memory": (0xfe3f43f0, 0x80009355, 0xfe0cb92a),
    "_free_dma_memory": (0xfe3f44c8, 0x80009381, 0xfe0cb968),
}
