# V59 display observations

**Shoot Preferences** in the 960 × 540 simulator after the first-drive worker tests. The first prepare sets the drive's enable word to 1. The table starts there and lists the value after each later worker command. Command 10 releases the slot and command 8 prepares the drive.

| Commands after the first prepare | Enable word after each command | Final stop word | Nested heap | Default heap |
| --- | --- | ---: | --- | --- |
| Duplicate 8 | 1 | 0 | [Shoot](v59-nested-duplicate.png) | [Shoot](v59-fallback-duplicate.png) |
| 10, then successful 8 | 1 → 1 | 0 | [Shoot](v59-nested-rebind.png) | [Shoot](v59-fallback-rebind.png) |
| 10, failed identification on 8, duplicate 8 | 1 → 0 → 0 | 1 | [Shoot](v59-nested-failed.png) | [Shoot](v59-fallback-failed.png) |
| Same failure and duplicate, then 10 and successful 8 | 1 → 0 → 0 → 0 → 1 | 0 | [Shoot](v59-nested-again.png) | [Shoot](v59-fallback-again.png) |

![Simulated Shoot Preferences after a duplicate prepare left the first drive disabled](v59-nested-failed.png)

All eight use ARM entry, bit `0x10` first and notice kind 14. The replay restores the isolated register and enable word before resuming the original startup. The images verify menu stability. Drive state comes from the memory and command assertions. No screenshot represents concurrent sampling or a physical card read.

Both capture runs matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` for every PNG. No camera, card or media backend was involved.
