# V38 display observations

Each 960 × 540 capture shows the simulated Shoot menu with **Shoot Preferences** selected. The worker completed before the serial notices in these runs. All ten used ARM entry, stage-zero bit `0x10` first and serial kind 14 followed by kind 0. The nested setup uses the secondary pool. The default setup omits its creation.

| Worker schedule | Timer messages | Nested pool | Default only |
| --- | ---: | --- | --- |
| One visit followed by a quiet expiry | 0 | [Shoot](v38-nested-quiet.png) | [Shoot](v38-fallback-quiet.png) |
| Two quick repeats | 1 | [Shoot](v38-nested-burst.png) | [Shoot](v38-fallback-burst.png) |
| Another message waiting at expiry | 2 | [Shoot](v38-nested-queued.png) | [Shoot](v38-fallback-queued.png) |
| Second visit after expiry | 0 | [Shoot](v38-nested-late.png) | [Shoot](v38-fallback-late.png) |
| Expiry just before the completion call | 0 | [Shoot](v38-nested-inflight.png) | [Shoot](v38-fallback-inflight.png) |

![Shoot after a queued message and two timer messages](v38-fallback-queued.png)

The replay checks the pixels against the packaged menu. Each PNG matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` on repeat. Scheduling differences are visible in the execution traces only. The 20 suspension cases stopped before the GUI. No physical LCD or reset was recorded.
