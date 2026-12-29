# V57 display observations

Each image shows **Shoot Preferences** in the 960 × 540 simulator. Each case starts with three failed rows. The harness checks the recovery steps and result, restores the isolated device state and resumes startup. The outcome in the table describes the first read. The ready case also runs a second read to check the new mode.

| Supplied response | Helper return | Caller outcome | Nested heap | Default heap |
| --- | ---: | --- | --- | --- |
| Drive ready and identification succeeds | 0 | Fourth row succeeds in mode 4 | [Shoot](v57-nested-ready.png) | [Shoot](v57-fallback-ready.png) |
| Initial presence check fails | 1 | Drive stays enabled and fourth row succeeds | [Shoot](v57-nested-absent.png) | [Shoot](v57-fallback-absent.png) |
| No readiness indication in 1,500 polls | 1 | Three more polls fail before transfer. Zero sectors completed | [Shoot](v57-nested-unready.png) | [Shoot](v57-fallback-unready.png) |
| Identification status reports an error | 1 | Drive stays enabled and fourth row succeeds | [Shoot](v57-nested-status.png) | [Shoot](v57-fallback-status.png) |

![Shoot Preferences in the simulator after a failed identification status](v57-nested-status.png)

All eight use ARM entry, bit `0x10` first and startup notice kind 14. The same menu is expected across outcomes. Only the test assertions distinguish them. The separate reset interruption, count, FileMgr and activity cases have no screenshots in this gallery.

Both capture runs matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` for every PNG. No camera, card or media backend was involved.
