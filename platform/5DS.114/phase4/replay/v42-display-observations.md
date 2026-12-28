# V42 display observations

The simulator captured the 960 × 540 Shoot menu with **Shoot Preferences** selected after each successful control. The runs use ARM entry, stage-zero bit `0x10` first, serial kind 14 then kind 0 and serial completion before resource completion. The nested runs include the secondary memory pool. The default runs omit it.

The two transfer orders compare the final acknowledgement with the second DMA interrupt. The declined runs sent no ring descriptor. Each early case needed a second supplied message. The quiet interval spans 110 ticks across two halves. During the slot cycle the first half has zero free slots and the second has six.

| Ring transfer | Free slots | Notification input | Nested pool | Default only |
| --- | --- | --- | --- | --- |
| Allocation declined | Held at six free | After quiet interval | [Shoot](v42-nested-declined-idle-late.png) | [Shoot](v42-fallback-declined-idle-late.png) |
| Allocation declined | Held at six free | Early, repeated after quiet interval | [Shoot](v42-nested-declined-idle-early.png) | [Shoot](v42-fallback-declined-idle-early.png) |
| Allocation declined | Six to zero to six | After quiet interval | [Shoot](v42-nested-declined-cycle-late.png) | [Shoot](v42-fallback-declined-cycle-late.png) |
| Allocation declined | Six to zero to six | Early, repeated after quiet interval | [Shoot](v42-nested-declined-cycle-early.png) | [Shoot](v42-fallback-declined-cycle-early.png) |
| Acknowledgement first | Held at six free | After quiet interval | [Shoot](v42-nested-ack-first-idle-late.png) | [Shoot](v42-fallback-ack-first-idle-late.png) |
| Acknowledgement first | Held at six free | Early, repeated after quiet interval | [Shoot](v42-nested-ack-first-idle-early.png) | [Shoot](v42-fallback-ack-first-idle-early.png) |
| Acknowledgement first | Six to zero to six | After quiet interval | [Shoot](v42-nested-ack-first-cycle-late.png) | [Shoot](v42-fallback-ack-first-cycle-late.png) |
| Acknowledgement first | Six to zero to six | Early, repeated after quiet interval | [Shoot](v42-nested-ack-first-cycle-early.png) | [Shoot](v42-fallback-ack-first-cycle-early.png) |
| Second DMA interrupt first | Held at six free | After quiet interval | [Shoot](v42-nested-dma-first-idle-late.png) | [Shoot](v42-fallback-dma-first-idle-late.png) |
| Second DMA interrupt first | Held at six free | Early, repeated after quiet interval | [Shoot](v42-nested-dma-first-idle-early.png) | [Shoot](v42-fallback-dma-first-idle-early.png) |
| Second DMA interrupt first | Six to zero to six | After quiet interval | [Shoot](v42-nested-dma-first-cycle-late.png) | [Shoot](v42-fallback-dma-first-cycle-late.png) |
| Second DMA interrupt first | Six to zero to six | Early, repeated after quiet interval | [Shoot](v42-nested-dma-first-cycle-early.png) | [Shoot](v42-fallback-dma-first-cycle-early.png) |

![Shoot after both DMA interrupts and a later supplied notification](v42-nested-dma-first-cycle-late.png)

The 24 final screens are intentionally identical. Each PNG has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The replay compares the raw display with the packaged menu. Timing, worker state and message order come from the execution checks. The images cannot establish a peer retry or physical LCD behavior.
