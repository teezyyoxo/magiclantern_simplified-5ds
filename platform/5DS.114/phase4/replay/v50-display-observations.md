# V50 display observations

These eight 960 × 540 simulator captures show the V33 Shoot menu with **Shoot Preferences** selected. The worker ran while startup waited or after its timeout and before semaphore deletion. The ready cases reached sample 20,001. The limit cases exhausted 40,000 samples with the initialization flag clear.

| Worker return | Device result | Nested heap | Default heap |
| --- | --- | --- | --- |
| During wait | Ready | [Shoot](v50-nested-wake-ready.png) | [Shoot](v50-fallback-wake-ready.png) |
| During wait | Limit | [Shoot](v50-nested-wake-limit.png) | [Shoot](v50-fallback-wake-limit.png) |
| After timeout, before deletion | Ready | [Shoot](v50-nested-before-ready.png) | [Shoot](v50-fallback-before-ready.png) |
| After timeout, before deletion | Limit | [Shoot](v50-nested-before-limit.png) | [Shoot](v50-fallback-before-limit.png) |

![Shoot menu after a timeout with the initialization flag clear](v50-nested-before-limit.png)

The images are identical. The recorded wait result and initialization flag distinguish the cases. After deletion the test stopped at a diagnostic and captured no menu. These images cannot establish hardware readiness or recovery.

Capture settings were ARM entry, initial bit `0x10` first and startup notice kind 14. The replay compares raw pixels before saving. Each PNG has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.
