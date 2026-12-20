/* Registration boundaries as in src/magiclantern.lds.S. */
SECTIONS
{
    .task_overrides : ALIGN(4)
    {
        _task_overrides_start = .;
        KEEP(*(.task_overrides))
        _task_overrides_end = .;
    }
}
INSERT AFTER .data;
