# V41 display observations

All 16 captures show the simulated 960 × 540 Shoot menu with **Shoot Preferences** selected. The nested runs use the secondary memory pool. The default runs omit it. The captures use ARM entry, stage-zero bit `0x10` first, serial kind 14 then kind 0, and resource completion before serial completion.

| Schedule | Input before the captured frame | Nested pool | Default only |
| --- | --- | --- | --- |
| Before registration | The first message finished before registration and produced no event. After 110 quiet ticks a changed value completed the work. | [Shoot](v41-nested-before.png) | [Shoot](v41-fallback-before.png) |
| Across registration | Three words preceded registration. The last arrived just after it, before the ring request. A later change completed the work. | [Shoot](v41-nested-crossing.png) | [Shoot](v41-fallback-crossing.png) |
| After registration | All four words arrived before the ring request. A later change completed the work. | [Shoot](v41-nested-registered.png) | [Shoot](v41-fallback-registered.png) |
| During send | The first message finished after the descriptor writes and before the sender waited. A later change completed the work. | [Shoot](v41-nested-sending.png) | [Shoot](v41-fallback-sending.png) |
| Across the local post | Only the last word followed event 28. One message sufficed. | [Shoot](v41-nested-split.png) | [Shoot](v41-fallback-split.png) |
| At send return | Two identical values arrived, one before the local post and one after. A timer visit finished the deferred work. | [Shoot](v41-nested-repeat.png) | [Shoot](v41-fallback-repeat.png) |
| Sender blocked | The first message finished before the local post while the sender waited. A later change completed the work. | [Shoot](v41-nested-waiting.png) | [Shoot](v41-fallback-waiting.png) |
| After the local post | The sender blocked, startup posted 28 and the send completed. One subsequent message sufficed. | [Shoot](v41-nested-late.png) | [Shoot](v41-fallback-late.png) |

![Shoot after one message crossed registration and a second completed the work](v41-nested-crossing.png)

The replay compares the raw frames with the packaged menu. Each PNG has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The matching frames show that the menu rendered after the listed inputs. The tests supply the arrivals. Only the execution checks distinguish the schedules. These images provide no evidence of peer retries or physical LCD output.
