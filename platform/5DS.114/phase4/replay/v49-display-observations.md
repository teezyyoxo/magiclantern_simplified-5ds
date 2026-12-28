# V49 display observations

The eight 960 × 540 simulator captures show the unchanged V33 Shoot menu with **Shoot Preferences** selected. Each capture follows a stage-three FileMgr message 3 completion. Registration timing is relative to the initialization and prepare messages in stage one.

| Registration delivery | First drive | Nested heap | Default heap |
| --- | --- | --- | --- |
| Before initialization | Absent | [Shoot](v49-nested-early.png) | [Shoot](v49-fallback-early.png) |
| Between initialization and prepare | Absent | [Shoot](v49-nested-middle.png) | [Shoot](v49-fallback-middle.png) |
| Before initialization | Supplied reply | [Shoot](v49-nested-drive.png) | [Shoot](v49-fallback-drive.png) |
| Between initialization and prepare | Supplied reply | [Shoot](v49-nested-drive-middle.png) | [Shoot](v49-fallback-drive-middle.png) |

![Shoot menu after registration between the two sends and a simulated drive reply](v49-nested-drive-middle.png)

The callback trace distinguishes the scenarios. All eight menus have the same pixels. The two late controls remained at the earlier `0x80` wait and produced no final menu to capture. A menu alone cannot verify device readiness or peer timing.

Capture settings were ARM entry, initial bit `0x10` first and startup notice kind 14. The replay compares raw pixels before saving. Each PNG has SHA-256 `7ca4a26fcfd910bebab03e148de5c87356b38f68e97c6204a46bdf7012adf2a1`.
