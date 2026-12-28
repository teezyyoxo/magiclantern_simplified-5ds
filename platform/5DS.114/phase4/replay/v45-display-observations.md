# V45 display observations

These 12 simulator captures show the 960 × 540 Shoot menu with **Shoot Preferences** selected. Each row shows one successful FileMgr schedule on two heaps. Nested includes the secondary pool. Default omits it.

| Scenario | Nested pool | Default only |
| --- | --- | --- |
| Defaults before initialization | [Shoot](v45-nested-normal.png) | [Shoot](v45-fallback-normal.png) |
| Defaults between initialization and preparation | [Shoot](v45-nested-middle.png) | [Shoot](v45-fallback-middle.png) |
| Count of 9,999 | [Shoot](v45-nested-limit.png) | [Shoot](v45-fallback-limit.png) |
| Second zero before preparation | [Shoot](v45-nested-repeat.png) | [Shoot](v45-fallback-repeat.png) |
| Count of 10,000 followed by a supplied zero before preparation | [Shoot](v45-nested-corrected.png) | [Shoot](v45-fallback-corrected.png) |
| First drive present, event 15 after preparation | [Shoot](v45-nested-released.png) | [Shoot](v45-fallback-released.png) |

![Shoot after event 15 and FileMgr kind 6](v45-nested-released.png)

The capture settings were ARM entry, stage-zero bit `0x10` first and serial kind 14 before kind 0. All 12 PNGs have SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The replay also checks the raw display against the expected menu.

The final menu is identical in all six scenarios. The tests check queue order and completion bits independently. Cases that stopped with `0x80`, `0x2000` or `0x2080` pending have no final menu screenshot. No physical camera was used.
