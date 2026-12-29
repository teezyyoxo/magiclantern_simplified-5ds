# V54 display observations

Each image shows the simulated **Shoot Preferences** selection at 960 × 540. The test captured the menu after running the four sample groups at a controlled pause in startup. All eight used ARM entry, bit `0x10` first and startup notice kind 14.

| Supplied sample data | Alignment result before menu replay | Nested heap | Default heap |
| --- | --- | --- | --- |
| All 512 comparisons matched | No second transition, marker clear | [Shoot](v54-nested-uniform.png) | [Shoot](v54-fallback-uniform.png) |
| Competing mismatch intervals | Paired group 3 matched at position 24 | [Shoot](v54-nested-center.png) | [Shoot](v54-fallback-center.png) |
| Same intervals, first check shifted by one halfword | Second check matched | [Shoot](v54-nested-retry.png) | [Shoot](v54-fallback-retry.png) |
| Same shift, next two checks differed | Three checks, marker clear | [Shoot](v54-nested-failed.png) | [Shoot](v54-fallback-failed.png) |

![Simulated menu after three unsuccessful alignment checks](v54-nested-failed.png)

The screen cannot distinguish these outcomes. The test checked the sample tables, selection, return value and marker separately before continuing to the menu. Controller data, wait results and queue services were supplied. The separate scheduler tests stopped before rendering and verified actual event and queue operations in the simulator.

Both capture runs matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` for every PNG. No camera or card was involved.
