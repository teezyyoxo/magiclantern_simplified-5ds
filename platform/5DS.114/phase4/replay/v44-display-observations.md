# V44 display observations

These eight simulator captures show the 960 × 540 Shoot menu with **Shoot Preferences** selected. Each row combines the order of three FileMgr messages with the order of the two stage-two completions. The two heaps use the same V33 application. Nested includes the secondary pool. Default omits it.

| FileMgr delivery order | First completion | Second completion | Nested pool | Default only |
| --- | --- | --- | --- | --- |
| Property, initialize, prepare | ShootCapture | ShootBlack | [Shoot](v44-nested-early-before.png) | [Shoot](v44-fallback-early-before.png) |
| Property, initialize, prepare | ShootBlack | ShootCapture | [Shoot](v44-nested-early-after.png) | [Shoot](v44-fallback-early-after.png) |
| Initialize, property, prepare | ShootCapture | ShootBlack | [Shoot](v44-nested-between-before.png) | [Shoot](v44-fallback-between-before.png) |
| Initialize, property, prepare | ShootBlack | ShootCapture | [Shoot](v44-nested-between-after.png) | [Shoot](v44-fallback-between-after.png) |

![Shoot after the property arrived between the file messages and ShootCapture completed last](v44-nested-between-after.png)

The capture settings were ARM entry, stage-zero bit `0x10` first and serial kind 14 before kind 0. All eight PNGs have SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The replay also checks the raw display against the expected menu.

The final menu looks identical across these schedules. Message order, callback arguments and outstanding bits come from execution checks. The late property, repeated stage, held worker and declined allocation tests stop before the menu. No screenshot represents those waits or a physical camera.
