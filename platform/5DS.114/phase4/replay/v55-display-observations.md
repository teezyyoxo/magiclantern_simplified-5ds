# V55 display observations

These eight 960 × 540 simulator captures show **Shoot Preferences** after two sample sweeps. Each pair uses ARM entry, bit `0x10` first and startup notice kind 14. Heap selection is the only difference within a pair. The trace records the second return value and marker independently of the image.

| First sweep → second sweep | Second return | Marker before → after second sweep | Diagnostic calls | Nested heap | Default heap |
| --- | --- | --- | ---: | --- | --- |
| No interval → matched | `0` | 0 → 1 | 0 | [Shoot](v55-nested-acquire.png) | [Shoot](v55-fallback-acquire.png) |
| Matched → matched | `0` | 1 → 1 | 509 | [Shoot](v55-nested-repeat.png) | [Shoot](v55-fallback-repeat.png) |
| Matched → three unsuccessful checks | `0xFFFFFFFF` | 1 → 1 | 509 | [Shoot](v55-nested-failed.png) | [Shoot](v55-fallback-failed.png) |
| No interval → three unsuccessful checks | `0xFFFFFFFF` | 0 → 0 | 0 | [Shoot](v55-nested-unset.png) | [Shoot](v55-fallback-unset.png) |

![Simulated menu after failure with an earlier successful alignment](v55-nested-failed.png)

The menu looks identical after both return values, including when the marker retains an earlier success. The test supplied the second event, buffer data, waits, queue services and diagnostic output services. The separate error and scheduling tests stopped before rendering.

Both capture runs matched SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1` for every PNG. No camera or card was involved.
