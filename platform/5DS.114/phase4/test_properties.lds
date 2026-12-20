/* Include the same registration records as src/magiclantern.lds.S. */
SECTIONS
{
    .prop_handlers : ALIGN(8)
    {
        _prop_handlers_start = .;
        /* Test ML's dispatcher with the platform settings and test handlers.
         * The lens object supplies just the mirror release decision. */
        KEEP(*property.o(.prop_handlers))
        KEEP(*cfn.o(.prop_handlers))
        KEEP(*property-test.o(.prop_handlers))
        _prop_handlers_end = .;
    }
}
INSERT AFTER .data;
