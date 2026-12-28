# V37 display observations

All ten simulator captures show the 960 × 540 Shoot surface with **Shoot Preferences** selected. Each schedule has two captures. The nested column uses the secondary pool. The default column omits its creation.

Each run starts in ARM mode with bit `0x10` first. The peer sends kind 14 then kind 0 and raises a request while the last word of the first message is busy. Both log records go to the active simulated ring. The first serial notification clears bit `0x8`. The other client clears `0x200`.

| When the serial completion runs | Stage-one poster | Nested pool | Default only |
| --- | --- | --- | --- |
| After the other client returns | Serial IRQ | [Shoot](v37-nested-before.png) | [Shoot](v37-fallback-before.png) |
| Before the client reads the pending mask | Client | [Shoot](v37-nested-read.png) | [Shoot](v37-fallback-read.png) |
| After the client matches its bit, before it masks interrupts | Client | [Shoot](v37-nested-match.png) | [Shoot](v37-fallback-match.png) |
| After the client restores interrupts | Serial IRQ | [Shoot](v37-nested-release.png) | [Shoot](v37-fallback-release.png) |
| Both messages arrive before the other client starts | Client | [Shoot](v37-nested-after.png) | [Shoot](v37-fallback-after.png) |

![Shoot after the serial interrupt arrived between the client's match and mask update](v37-nested-match.png)

The test compares the raw pixels with the packaged menu. Each PNG matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` on repeat. The traces establish who posted the stage. The captures verify the final simulated display. The 68 error and registration controls stopped before the GUI. There is no physical LCD or recovery image.
