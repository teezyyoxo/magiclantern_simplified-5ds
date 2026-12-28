# V40 display observations

All 16 captures show the simulated 960 × 540 Shoot menu with **Shoot Preferences** selected. The nested runs use the secondary memory pool. The default runs omit it. The captures use ARM entry, stage-zero bit `0x10` first, serial kind 14 then kind 0, and resource completion before serial completion.

| Schedule | Input before the captured frame | Nested pool | Default only |
| --- | --- | --- | --- |
| Inside send | The input preceded the sender wait. Another message followed expiry. | [Shoot](v40-nested-inside.png) | [Shoot](v40-fallback-inside.png) |
| At return | A repeat before expiry led to a timer visit. | [Shoot](v40-nested-returning.png) | [Shoot](v40-fallback-returning.png) |
| Sender waiting | The notification preceded the local post while the sender waited. A later input completed startup. | [Shoot](v40-nested-pending.png) | [Shoot](v40-fallback-pending.png) |
| Split message | The fourth word followed event 28. | [Shoot](v40-nested-split.png) | [Shoot](v40-fallback-split.png) |
| Delayed completion | The local post preceded the send completion interrupt. | [Shoot](v40-nested-blocked.png) | [Shoot](v40-fallback-blocked.png) |
| Busy port | The fourth readiness poll succeeded for each word. | [Shoot](v40-nested-poll.png) | [Shoot](v40-fallback-poll.png) |
| Quiet peer | A notification followed 110 quiet ticks. | [Shoot](v40-nested-quiet.png) | [Shoot](v40-fallback-quiet.png) |
| Allocation declined | An independent input followed a declined request and 110 quiet ticks. | [Shoot](v40-nested-declined.png) | [Shoot](v40-fallback-declined.png) |

![Shoot after the sender blocked and the worker later received the notification](v40-nested-pending.png)

The replay compares the raw frames with the packaged menu. All screenshots intentionally share SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The images show the final display after the stated inputs. They cannot establish peer timing, spontaneous retries, recovery or physical LCD output.
