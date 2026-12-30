# V65 display observations

Each run reaches the V33 **Shoot Preferences** menu. The test then supplies six USB input sequences, checks the returned status, busy word and polling limits, and captures the screen. Each image is a 960 × 540 simulator screenshot with ARM entry, bit `0x10` first and notice kind 14.

| Controller input | Replies delivered | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Ready on the first poll | 21 | [Shoot](v65-nested-ready.png) | [Shoot](v65-fallback-ready.png) |
| Ready on the fifth poll | 25 | [Shoot](v65-nested-fifth.png) | [Shoot](v65-fallback-fifth.png) |
| All five polls miss | 25 | [Shoot](v65-nested-exhausted.png) | [Shoot](v65-fallback-exhausted.png) |
| Last queued transaction times out | 20 | [Shoot](v65-nested-timeout.png) | [Shoot](v65-fallback-timeout.png) |

![Shoot Preferences after the ordered fifth-poll replay](v65-nested-fifth.png)

Each of the eight files matched across three passes and has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The controller inputs differ, and the display inputs are the same. The images document display stability. Separate state checks cover the USB queue, deadlines, cleanup and callback delivery. No camera or storage device was involved.
