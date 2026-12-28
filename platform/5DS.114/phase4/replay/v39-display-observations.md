# V39 display observations

All 16 images show the final simulated 960 × 540 Shoot menu with **Shoot Preferences** selected. The nested runs use the secondary memory pool. The default runs omit its creation. All captures use ARM entry, stage-zero bit `0x10` first, serial kind 14 then kind 0, and resource completion before serial completion.

| Resource schedule | What happened before the captured frame | Nested pool | Default only |
| --- | --- | --- | --- |
| Buffered | Local event 28 ran before peer event 29. | [Shoot](v39-nested-buffered.png) | [Shoot](v39-fallback-buffered.png) |
| Waiting | The peer event woke a blocked receiver. | [Shoot](v39-nested-waiting.png) | [Shoot](v39-fallback-waiting.png) |
| First side queue | The type 14 request ran first. The peer event finished startup. | [Shoot](v39-nested-first.png) | [Shoot](v39-fallback-first.png) |
| Second side queue | A supplied type 9 request reached completion without a peer event 29. | [Shoot](v39-nested-second.png) | [Shoot](v39-fallback-second.png) |
| Both side queues | The first side was serviced before the second. | [Shoot](v39-nested-both.png) | [Shoot](v39-fallback-both.png) |
| Reverse arrival | The second side arrived first. The worker still polled the first side first. | [Shoot](v39-nested-reverse.png) | [Shoot](v39-fallback-reverse.png) |
| Early peer, quiet expiry | Another peer message after expiry allowed completion. | [Shoot](v39-nested-early.png) | [Shoot](v39-fallback-early.png) |
| Early peer, quick repeat | A repeat before expiry led to a timer message. | [Shoot](v39-nested-repeat.png) | [Shoot](v39-fallback-repeat.png) |

![Shoot after a repeat triggered a timer message](v39-nested-repeat.png)

The replay compares each raw frame with the packaged menu. Every PNG matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` on repeat. The images are deliberately identical. The execution checks distinguish message order and task selection.

The second-side sender was invoked directly in these controls. Its observed file-service registration comes after stage one. The screenshots do not establish a spontaneous recovery or a physical LCD result.
