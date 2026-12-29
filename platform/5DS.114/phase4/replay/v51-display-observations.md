# V51 display observations

The eight 960 × 540 simulator captures show the V33 Shoot menu with **Shoot Preferences** selected. All eight follow the controlled return after deletion. In each case the local sequencer continued with the device worker suspended. No external processor was present.

| Sender gate | Device result | Nested heap | Default heap |
| --- | --- | --- | --- |
| Enabled, abort queued | Ready at sample 20,001 | [Shoot](v51-nested-queued-ready.png) | [Shoot](v51-fallback-queued-ready.png) |
| Enabled, abort queued | Limit of 40,000 samples | [Shoot](v51-nested-queued-limit.png) | [Shoot](v51-fallback-queued-limit.png) |
| Disabled, no enqueue | Ready at sample 20,001 | [Shoot](v51-nested-disabled-ready.png) | [Shoot](v51-fallback-disabled-ready.png) |
| Disabled, no enqueue | Limit of 40,000 samples | [Shoot](v51-nested-disabled-limit.png) | [Shoot](v51-fallback-disabled-limit.png) |

![Simulator menu while the device worker remains suspended and the abort request is queued](v51-nested-queued-limit.png)

The identical images cannot distinguish the queue, device or task states. The replay checks each state independently. The separate transfer timing tests stop before FileMgr construction and produce no final menu.

Capture settings were ARM entry, initial bit `0x10` first and startup notice kind 14. The replay compares raw pixels before saving. Each PNG has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.
