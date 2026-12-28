# V46 display observations

These six simulator captures show the 960 × 540 Shoot menu with **Shoot Preferences** selected. Each row uses the early count schedule with the V33 application on two heaps. Nested includes the secondary pool. Default omits it.

| Drive comparison | Execution check | Nested pool | Default only |
| --- | --- | --- | --- |
| Request 8, modeled service succeeds | Events 15 and 8 with result 0, followed by status 1 | [Shoot](v46-nested-mounted.png) | [Shoot](v46-fallback-mounted.png) |
| Request 8, modeled service fails | Event 15 with result 1 and status 2 | [Shoot](v46-nested-error.png) | [Shoot](v46-fallback-error.png) |
| Presence after preparation | Event 1 sets the first slot’s presence flag without another completion | [Shoot](v46-nested-presence.png) | [Shoot](v46-fallback-presence.png) |

![Shoot menu after the drive service reported an error](v46-nested-error.png)

The successful and error paths produced identical menu pixels. **A visible menu cannot establish drive health.** The execution checks record the different callback arguments and status requests. The captures omit outstanding waits and the separate caller that returns through its own event.

The capture settings were ARM entry, stage-zero bit `0x10` first and serial kind 14 before kind 0. All six PNGs have SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`. The replay also checks the raw display against the expected menu. No physical camera or storage was used.
