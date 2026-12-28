# V48 display observations

The eight 960 × 540 simulator captures show the V33 Shoot menu with **Shoot Preferences** selected. Each row uses the same early registration schedule and synthetic serial notice format. The columns exercise the nested heap and the default heap alone.

| Supplied presence and drive replies | What the event trace established | Nested heap | Default heap |
| --- | --- | --- | --- |
| Second drive only | Slot one was absent. Slot two completed with status 1. | [Shoot](v48-nested-second.png) | [Shoot](v48-fallback-second.png) |
| Both drives ready | The first reply left the drive wait pending. The second cleared it. | [Shoot](v48-nested-both.png) | [Shoot](v48-fallback-both.png) |
| Second drive failed | The second reply cleared the wait with status 2. | [Shoot](v48-nested-error.png) | [Shoot](v48-fallback-error.png) |
| Three presence flags set | Only the first two slots were enabled. Both completed. | [Shoot](v48-nested-third.png) | [Shoot](v48-fallback-third.png) |

![Shoot menu after the second drive returned an error](v48-nested-error.png)

**The pixels are identical in all four scenarios.** The display confirms the menu reached in the replay. Drive health and timing require separate evidence. Withholding the second reply left `0x2000` pending, so that case has no capture.

The capture settings were ARM entry, stage-zero bit `0x10` first and startup notice kind 14 following the kind-13 presence frame. The replay compares raw display pixels before saving. All eight PNGs have SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.
