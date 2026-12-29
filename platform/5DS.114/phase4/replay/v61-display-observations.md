# V61 display observations

The ordered test builds the drive registration packet during startup, reaches the V33 **Shoot Preferences** menu and checks the property callbacks before saving the frame. The second registration is a controlled call with the first call’s arguments. Each image is a 960 × 540 simulator screenshot with ARM entry, bit `0x10` first and notice kind 14.

| Controller input | Replies delivered | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Ready on the first poll | 21 | [Shoot](v61-nested-ready.png) | [Shoot](v61-fallback-ready.png) |
| Ready on the fifth poll | 25 | [Shoot](v61-nested-fifth.png) | [Shoot](v61-fallback-fifth.png) |
| All five polls miss | 25 | [Shoot](v61-nested-exhausted.png) | [Shoot](v61-fallback-exhausted.png) |
| Last queued transaction times out | 20 | [Shoot](v61-nested-timeout.png) | [Shoot](v61-fallback-timeout.png) |

![Shoot Preferences after the ordered fifth-poll replay](v61-nested-fifth.png)

Each of the eight files matched across both passes and has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The controller inputs differ, and the display inputs are the same. The images cover the ordered menu replay. The concurrent tests record task and event state separately. No camera or storage device was involved.
