# V64 display observations

Each run reaches the V33 **Shoot Preferences** menu. The listener test then supplies a group 2 item 13 report, verifies all 26 fields and 11 FileMgr deliveries and captures the screen. Each image is a 960 × 540 simulator screenshot with ARM entry, bit `0x10` first and notice kind 14.

| Controller input | Replies delivered | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Ready on the first poll | 21 | [Shoot](v64-nested-ready.png) | [Shoot](v64-fallback-ready.png) |
| Ready on the fifth poll | 25 | [Shoot](v64-nested-fifth.png) | [Shoot](v64-fallback-fifth.png) |
| All five polls miss | 25 | [Shoot](v64-nested-exhausted.png) | [Shoot](v64-fallback-exhausted.png) |
| Last queued transaction times out | 20 | [Shoot](v64-nested-timeout.png) | [Shoot](v64-fallback-timeout.png) |

![Shoot Preferences after the ordered fifth-poll replay](v64-nested-fifth.png)

Each of the eight files matched across three passes and has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The controller inputs differ, and the display inputs are the same. The images cover the listener replay. Serial clocks, comparison inputs, USB driver calls and timer behavior have separate state checks. No camera or storage device was involved.
