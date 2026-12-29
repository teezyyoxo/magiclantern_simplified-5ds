# V56 display observations

Each 960 × 540 image shows the simulator’s **Shoot Preferences** selection after an isolated sector caller test. All eight captures used ARM entry, bit `0x10` first and startup notice kind 14. The heap selection differs within each pair.

| Supplied row results | Observed caller decision | Sectors returned | Nested heap | Default heap |
| --- | --- | --- | --- | --- |
| 0 | Completed on the first attempt | 1 of 1 | [Shoot](v56-nested-clean.png) | [Shoot](v56-fallback-clean.png) |
| 1, 1, 0 | Retried twice at the same offset | 1 of 1 | [Shoot](v56-nested-retry.png) | [Shoot](v56-fallback-retry.png) |
| 1, 1, 1, 0 | Requested recovery after attempt 3 and retried | 1 of 1 | [Shoot](v56-nested-recover.png) | [Shoot](v56-fallback-recover.png) |
| 0, then six results of 1 | Completed one 256-sector chunk and latched failure on the last sector | 256 of 257 | [Shoot](v56-nested-partial.png) | [Shoot](v56-fallback-partial.png) |

![Simulated Shoot Preferences menu after a partial return](v56-fallback-partial.png)

The replay resumes the menu after checking the caller’s return and saved device state. The partial case also checks that a new request returns zero before taking the lock. The visible menu cannot distinguish a full return from a partial one. The separate scheduling tests stop before rendering.

Both capture runs matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` for every PNG. No camera, card or media backend was involved.
