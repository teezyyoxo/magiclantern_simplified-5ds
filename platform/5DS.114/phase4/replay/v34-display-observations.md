# V34 display observations

All ten 960 × 540 images show the retained Shoot surface. Each has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. This agrees with the existing Shoot reference. No unexpected blank or partial frame appeared. The registration logs establish ownership independently of the image.

Representative runs use ARM entry, bit `0x10` first and a group-2 kind-14 notification after the kind-13 control. “Before” and “after” refer to registration relative to the GUI. The interrupted case registered before the notifier resumed. The default-only runs deliberately omit nested-pool creation.

| Notification order | Nested pool | Default-only control |
| --- | --- | --- |
| Bit 8 first, before | [Shoot](v34-nested-first-before.png) | [Shoot](v34-fallback-first-before.png) |
| Bit 8 first, after | [Shoot](v34-nested-first-after.png) | [Shoot](v34-fallback-first-after.png) |
| Bit 8 last, before | [Shoot](v34-nested-last-before.png) | [Shoot](v34-fallback-last-before.png) |
| Bit 8 last, after | [Shoot](v34-nested-last-after.png) | [Shoot](v34-fallback-last-after.png) |
| Notifier interrupted, before | [Shoot](v34-nested-preempt-before.png) | [Shoot](v34-fallback-preempt-before.png) |

No screenshot is available for the 16 rejected posts or 20 nested assertions. Those tests stopped before camera GUI startup. No display output was observed on physical hardware.
