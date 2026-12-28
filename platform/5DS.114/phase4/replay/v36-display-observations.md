# V36 display observations

The 12 simulator screenshots show the 960 × 540 Shoot menu with **Shoot Preferences** selected. Each comes from a separate run of the serial test. The left column uses the nested pool and the right column skips it. Both columns use ARM loader entry, startup bit `0x10` first, then bit `0x200` before the pair of group-2 messages, kind 14 followed by kind 0.

| Second request and stage-one delivery | Nested pool | Default only |
| --- | --- | --- |
| Separate request, buffered | [Shoot](v36-nested-separate-last.png) | [Shoot](v36-fallback-separate-last.png) |
| Separate request, waiting receiver | [Shoot](v36-nested-separate-waiting.png) | [Shoot](v36-fallback-separate-waiting.png) |
| Request while busy, buffered | [Shoot](v36-nested-busy-last.png) | [Shoot](v36-fallback-busy-last.png) |
| Request while busy, waiting receiver | [Shoot](v36-nested-busy-waiting.png) | [Shoot](v36-fallback-busy-waiting.png) |
| Request at the V35 overlap point, buffered | [Shoot](v36-nested-during-last.png) | [Shoot](v36-fallback-during-last.png) |
| Request at the V35 overlap point, waiting receiver | [Shoot](v36-nested-during-waiting.png) | [Shoot](v36-fallback-during-waiting.png) |

![Shoot after raising the next request inside the callback with a waiting receiver](v36-nested-during-waiting.png)

The tests check the raw pixels against the packaged Shoot surface. Each saved PNG matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` on repeat. The identical image is expected. Interrupt traces and the sequencer's received words distinguish the runs. The 20 recovery cases stopped before the GUI, so there is no recovery screenshot. None of these images records the physical LCD.
