# V53 display observations

All eight simulator captures show **Shoot Preferences** in the Shoot menu at 960 × 540. Each row follows the drive events listed below, with both simulated drives present. The tests verified the FileMgr queue, calls requesting property updates, completion bits and rendered pixels separately.

| Prepare requests | Supplied event 15 replies | Nested heap | Default heap |
| --- | --- | --- | --- |
| Drive 1 after its status cleared the skip flag | Drive 1 succeeded | [Shoot](v53-nested-first.png) | [Shoot](v53-fallback-first.png) |
| Drive 2 only | Drive 2 succeeded | [Shoot](v53-nested-split.png) | [Shoot](v53-fallback-split.png) |
| Both drives, mode 0 | Drive 2 then drive 1 succeeded | [Shoot](v53-nested-reverse.png) | [Shoot](v53-fallback-reverse.png) |
| Both drives, mode 2 | Drive 1 succeeded and drive 2 reported an error | [Shoot](v53-nested-error.png) | [Shoot](v53-fallback-error.png) |

![Simulated menu after the second drive reported an error](v53-nested-error.png)

The capture runs used ARM entry, bit `0x10` first and notice kind 14. Each completed after the requested replies, including the error case. An identical menu cannot establish media health. The missing second reply stopped at `0x2000` and produced no screenshot. The timing and follow-up tests stopped before rendering.

Each run used a fresh output directory. Both runs matched the pinned screenshot SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. No camera, storage device or peer supplied these observations.
