"""Reviewed 5DS.114 Thumb entry points and direct stock BL call sites."""

SERVICES = {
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
}
