# V66 display observations

Each run reaches the V33 **Shoot Preferences** menu. The test then runs 14 selector decisions with controlled property and wait results. It verifies the counter and adjacent fields before capturing the screen. Each image is a 960 × 540 simulator screenshot with ARM entry, bit `0x10` first and notice kind 14.

| Controller input | Replies delivered | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Ready on the first poll | 21 | [Shoot](v66-nested-ready.png) | [Shoot](v66-fallback-ready.png) |
| Ready on the fifth poll | 25 | [Shoot](v66-nested-fifth.png) | [Shoot](v66-fallback-fifth.png) |
| All five polls miss | 25 | [Shoot](v66-nested-exhausted.png) | [Shoot](v66-fallback-exhausted.png) |
| Last queued transaction times out | 20 | [Shoot](v66-nested-timeout.png) | [Shoot](v66-fallback-timeout.png) |

![Shoot Preferences after the ordered fifth-poll replay](v66-nested-fifth.png)

Each of the eight files matched across three passes and has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The controller inputs differ, and the display inputs are the same. The images document display stability. Separate state checks cover the property receiver, manager messages, timer callback, suspension and cleanup. No camera or storage device was involved.
