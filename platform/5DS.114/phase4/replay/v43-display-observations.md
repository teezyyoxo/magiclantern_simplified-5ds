# V43 display observations

The simulator captured the 960 × 540 Shoot menu with **Shoot Preferences** selected after resource completion. Each row covers the same inputs on two heaps. The nested runs use the secondary pool. The default runs omit it. These captures use ARM entry, stage-zero bit `0x10` first, serial kind 14 then kind 0 and serial completion before resource completion.

| Calculation | Final burst | Available shots | Nested pool | Default only |
| --- | ---: | ---: | --- | --- |
| Zero burst limit | 1 | 18 | [Shoot](v43-nested-baseline.png) | [Shoot](v43-fallback-baseline.png) |
| Limit of 20 | 8 | 18 | [Shoot](v43-nested-normal.png) | [Shoot](v43-fallback-normal.png) |
| Limit of four | 4 | 18 | [Shoot](v43-nested-ceiling.png) | [Shoot](v43-fallback-ceiling.png) |
| Three file numbers left | 3 | 3 | [Shoot](v43-nested-numbers.png) | [Shoot](v43-fallback-numbers.png) |
| Zero storage units | 0 | 0 | [Shoot](v43-nested-empty.png) | [Shoot](v43-fallback-empty.png) |
| 120,000 storage units | 8 | 29,998 | [Shoot](v43-nested-large.png) | [Shoot](v43-fallback-large.png) |
| All three slots disabled | 8 | Unknown | [Shoot](v43-nested-absent.png) | [Shoot](v43-fallback-absent.png) |
| Storage ready on the next delivery | 8 | 18 | [Shoot](v43-nested-waiting.png) | [Shoot](v43-fallback-waiting.png) |
| Same input after completion | 8 | 18 | [Shoot](v43-nested-repeat.png) | [Shoot](v43-fallback-repeat.png) |
| Changed input after completion | 4 | 10 | [Shoot](v43-nested-changed.png) | [Shoot](v43-fallback-changed.png) |

![Shoot menu after storage became ready on a later notification](v43-nested-waiting.png)

The values in the table come from the replay checks. The menu does not show these counters. All 20 final screens are identical and match the expected surface. Each PNG has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.

The separate repeated-stage test stops at the sequencer. It does not reach the menu. These screenshots document only the calculation runs and give no evidence of recovery or physical LCD behavior.
