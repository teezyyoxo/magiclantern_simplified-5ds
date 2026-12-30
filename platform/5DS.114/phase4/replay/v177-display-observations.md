# V177 display observations

The eight screenshots come from fresh V33 menu starts after checking manager sample provider. Each uses ARM entry, bit `0x10` first and notice kind 14. The full menu run covers both instruction modes, both heaps, both flag orders and two notice kinds.

| Controller input | Nested heap | Default heap |
| --- | --- | --- |
| Ready on first poll | [Shoot](v177-nested-ready.png) | [Shoot](v177-fallback-ready.png) |
| Ready on fifth poll | [Shoot](v177-nested-fifth.png) | [Shoot](v177-fallback-fifth.png) |
| All five polls miss | [Shoot](v177-nested-exhausted.png) | [Shoot](v177-fallback-exhausted.png) |
| Last queued transaction times out | [Shoot](v177-nested-timeout.png) | [Shoot](v177-fallback-timeout.png) |

![Simulated Shoot Preferences on the fifth poll](v177-nested-fifth.png)

The display inputs stay fixed. All eight 960 × 540 PNGs have SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` across three passes. The captures verify the menu pixels. The test report in the parent directory describes the separate state checks. No camera was involved.
