# V58 display observations

Each 960 × 540 simulator capture shows **Shoot Preferences** after a first-drive worker test. The initial prepare succeeds. A supplied read failure then sets the drive's failure word. The table lists subsequent commands and the final words on that same object. Command 8 prepares the drive and command 10 releases the slot.

| Later commands | Final stop word `+0x50` | Final failure word `+0x54` | Nested heap | Default heap |
| --- | ---: | ---: | --- | --- |
| Duplicate 8 | 0 | 1 | [Shoot](v58-nested-duplicate.png) | [Shoot](v58-fallback-duplicate.png) |
| 10, then 8 | 0 | 0 | [Shoot](v58-nested-rebind.png) | [Shoot](v58-fallback-rebind.png) |
| 10, failed identification on 8, duplicate 8 | 1 | 0 | [Shoot](v58-nested-failed.png) | [Shoot](v58-fallback-failed.png) |
| Same failure and duplicate, then 10 and successful 8 | 0 | 0 | [Shoot](v58-nested-again.png) | [Shoot](v58-fallback-again.png) |

![Shoot Preferences after failed identification and a duplicate command](v58-nested-failed.png)

All eight use ARM entry, bit `0x10` first and notice kind 14. The replay observes later drive replies at the bridge and resumes the original startup. These images check menu stability. Only the test assertions distinguish the drive outcomes. The other five test groups are outside this gallery.

Both capture runs matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` for every PNG. No camera, card or media backend was involved.
