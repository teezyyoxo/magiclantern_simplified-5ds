# V90 display observations

The eight screenshots come from fresh V33 menu starts after checking a stopped receive, with the sender timer and wake tests run separately. Each uses ARM entry, bit `0x10` first and notice kind 14. The full menu run covers both instruction modes, both heaps, both flag orders and two notice kinds.

| Controller input | Nested heap | Default heap |
| --- | --- | --- |
| Ready on first poll | [Shoot](v90-nested-ready.png) | [Shoot](v90-fallback-ready.png) |
| Ready on fifth poll | [Shoot](v90-nested-fifth.png) | [Shoot](v90-fallback-fifth.png) |
| All five polls miss | [Shoot](v90-nested-exhausted.png) | [Shoot](v90-fallback-exhausted.png) |
| Last queued transaction times out | [Shoot](v90-nested-timeout.png) | [Shoot](v90-fallback-timeout.png) |

![Simulated Shoot Preferences on the fifth poll](v90-nested-fifth.png)

The display inputs stay fixed. All eight 960 × 540 PNGs have SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` across three passes. The captures verify the menu pixels. The test report in the parent directory describes the separate state checks. No camera was involved.
