# V62 display observations

The ordered test builds the drive registration packet during startup, reaches the V33 **Shoot Preferences** menu and follows the power request through the serial transmit gates before capturing the frame. The test supplies the changed property values and repeats the registration. Each image is a 960 × 540 simulator screenshot with ARM entry, bit `0x10` first and notice kind 14.

| Controller input | Replies delivered | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Ready on the first poll | 21 | [Shoot](v62-nested-ready.png) | [Shoot](v62-fallback-ready.png) |
| Ready on the fifth poll | 25 | [Shoot](v62-nested-fifth.png) | [Shoot](v62-fallback-fifth.png) |
| All five polls miss | 25 | [Shoot](v62-nested-exhausted.png) | [Shoot](v62-fallback-exhausted.png) |
| Last queued transaction times out | 20 | [Shoot](v62-nested-timeout.png) | [Shoot](v62-fallback-timeout.png) |

![Shoot Preferences after the ordered fifth-poll replay](v62-nested-fifth.png)

Each of the eight files matched across both passes and has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The controller inputs differ, and the display inputs are the same. The images cover the ordered menu replay. The queue, controller and resume tests record task and event state separately. No camera or storage device was involved.
