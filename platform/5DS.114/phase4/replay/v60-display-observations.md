# V60 display observations

The ordered startup test executes the three interrupt installations, checks that FileMgr skips a second setup and resumes the V33 menu replay. These are 960 × 540 simulator screenshots of **Shoot Preferences**. Each row uses ARM entry, bit `0x10` first and notice kind 14.

| Controller input | Replies delivered | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Ready on the first poll | 21 | [Shoot](v60-nested-ready.png) | [Shoot](v60-fallback-ready.png) |
| Ready on the fifth poll | 25 | [Shoot](v60-nested-fifth.png) | [Shoot](v60-fallback-fifth.png) |
| All five polls miss | 25 | [Shoot](v60-nested-exhausted.png) | [Shoot](v60-fallback-exhausted.png) |
| Last queued transaction times out | 20 | [Shoot](v60-nested-timeout.png) | [Shoot](v60-fallback-timeout.png) |

![Shoot Preferences after the ordered fifth-poll replay](v60-nested-fifth.png)

All eight images matched on both passes. Every PNG has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The screens look identical because the menu receives the same display inputs. Assertions check the different controller paths. The concurrent tests end in the scheduler and do not produce these screens. No camera or card was involved.
