# V52 display observations

The simulated Shoot menu shows **Shoot Preferences** in all eight 960 × 540 captures. The four rows follow the same controlled late return and diagnostic with the sender and serial clocks varied. Both heaps ran with ARM entry, bit `0x10` first, startup notice kind 14 and device readiness on sample 20,001.

| Local state after the diagnostic | Words emitted | Nested heap | Default heap |
| --- | ---: | --- | --- |
| Sender enabled, no request edge | 0 | [Shoot](v52-nested-quiet.png) | [Shoot](v52-fallback-quiet.png) |
| Transfer paused after the second output word | 2 | [Shoot](v52-nested-partial.png) | [Shoot](v52-fallback-partial.png) |
| Four clock completions, slot released | 4 | [Shoot](v52-nested-complete.png) | [Shoot](v52-fallback-complete.png) |
| Sender disabled, empty queue | 0 | [Shoot](v52-nested-disabled.png) | [Shoot](v52-fallback-disabled.png) |

![Simulated Shoot menu after the local transfer slot was released](v52-nested-complete.png)

The test verified the sender state, diagnostic code 29 and suspended worker again after rendering. The identical menus cannot distinguish those four serial states or confirm peer action. All incoming words were supplied as zero. No camera was attached to the replay.

Both runs matched the pinned pixels. The eight files share SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.
