# V47 display observations

The eight simulator captures show the 960 × 540 Shoot menu with **Shoot Preferences** selected. Each row uses the same V33 application and the early property schedule. The two columns exercise the nested heap and the default heap alone.

| Supplied drive condition | Observed result in replay | Nested heap | Default heap |
| --- | --- | --- | --- |
| Both enabled slots absent | No request 8. Both status requests were 0. | [Shoot](v47-nested-absent.png) | [Shoot](v47-fallback-absent.png) |
| First slot ready on the first poll | Events 15 and 8. Status 1. | [Shoot](v47-nested-mounted.png) | [Shoot](v47-fallback-mounted.png) |
| First slot ready on attempt three | 1,000 delay calls, then events 15 and 8. Status 1. | [Shoot](v47-nested-retry.png) | [Shoot](v47-fallback-retry.png) |
| First slot never ready | 1,500 delay calls, then event 15 with result 1. Status 2. | [Shoot](v47-nested-error.png) | [Shoot](v47-fallback-error.png) |

![Shoot menu after readiness on the third attempt](v47-nested-retry.png)

**All four outcomes reached identical pixels.** The event and status checks distinguish them. The simulations supply notification data, polling results and media services. Delay calls return immediately. No physical camera time or drive health can be inferred. The held and late schedules stop at pending bits and have no menu capture.

The capture settings were ARM entry, stage-zero bit `0x10` first and serial kind 14 before kind 0. The replay compares raw display pixels before saving. All eight PNGs have SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.
