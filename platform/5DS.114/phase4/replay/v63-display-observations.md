# V63 display observations

Each run reaches the V33 **Shoot Preferences** menu. The listener test then delivers six supplied reports through the property manager and FileMgr, checks the transmit slots and captures the screen. Each image is a 960 × 540 simulator screenshot with ARM entry, bit `0x10` first and notice kind 14.

| Controller input | Replies delivered | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Ready on the first poll | 21 | [Shoot](v63-nested-ready.png) | [Shoot](v63-fallback-ready.png) |
| Ready on the fifth poll | 25 | [Shoot](v63-nested-fifth.png) | [Shoot](v63-fallback-fifth.png) |
| All five polls miss | 25 | [Shoot](v63-nested-exhausted.png) | [Shoot](v63-fallback-exhausted.png) |
| Last queued transaction times out | 20 | [Shoot](v63-nested-timeout.png) | [Shoot](v63-fallback-timeout.png) |

![Shoot Preferences after the ordered fifth-poll replay](v63-nested-fifth.png)

Each of the eight files matched across both passes and has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The controller inputs differ, and the display inputs are the same. The images cover the listener replay. Serial interrupts, explicit resumption and the paired operations have separate state checks. No camera or storage device was involved.
