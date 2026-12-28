# V35 display observations

All 14 simulator screenshots show the 960 × 540 Shoot surface with **Shoot Preferences** highlighted. There are no missing, dark or partial frames. The queue test compares the raw pixels to the packaged Shoot asset and checks each saved PNG against SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. A second capture run reproduced the same set.

These samples use ARM loader entry, bit `0x10` first and a kind-14 notice after the kind-13 control. Each row compares the nested heap with a control that omits its creation. The first five rows use a buffered queue. The last two deliver stage one directly to a waiting receiver.

| Timing | Nested pool | Default only |
| --- | --- | --- |
| Bit 8 first, registration before GUI | [Shoot](v35-nested-first-before.png) | [Shoot](v35-fallback-first-before.png) |
| Bit 8 first, registration after GUI | [Shoot](v35-nested-first-after.png) | [Shoot](v35-fallback-first-after.png) |
| Bit 8 last, registration before GUI | [Shoot](v35-nested-last-before.png) | [Shoot](v35-fallback-last-before.png) |
| Bit 8 last, registration after GUI | [Shoot](v35-nested-last-after.png) | [Shoot](v35-fallback-last-after.png) |
| Registration before the notifier set its flag | [Shoot](v35-nested-preempt-before.png) | [Shoot](v35-fallback-preempt-before.png) |
| Waiting receiver, sender continued | [Shoot](v35-nested-sender-first.png) | [Shoot](v35-fallback-sender-first.png) |
| Waiting receiver, sequencer selected inside post | [Shoot](v35-nested-receiver-first.png) | [Shoot](v35-fallback-receiver-first.png) |

![Representative Shoot surface after direct delivery to the waiting sequencer](v35-nested-receiver-first.png)

The 32 pressure, 64 overlap and 20 assertion cases stopped before the GUI. Their evidence comes from queue words, task state and control flow. The matching images above cannot establish timing, callback ownership or LCD output.
