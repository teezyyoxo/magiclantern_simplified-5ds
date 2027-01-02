Magic Lantern
=============

[![Prism checklist totals and progress by phase](platform/5DS.114/phase4/progress.svg)](platform/5DS.114/phase4/README.md#v1300-camera-checklist)

**Project Prism · [V1300 What a late processor completion wakes after two USB replies](platform/5DS.114/phase4/README.md#v1300-what-a-late-processor-completion-wakes-after-two-usb-replies)** · [8 simulator screenshots](platform/5DS.114/phase4/replay/v1300-display-observations.md). The [Prism tracker](https://github.com/teezyyoxo/prism/blob/research/5ds-v1300/STATUS.md) counts tasks equally. Camera tests remain on hold.

This development fork hosts Project Prism's experimental Canon EOS 5DS port for **stock firmware 1.1.4**. [V7k passed at insertion](platform/5DS.114/README.md#v7k-post-init-hook) on December 19, 2026.

**Post-init milestone.** The 16 / 6 / 6 / 6 frame pattern supports entry to the diagnostic post-hook after Canon’s `init_task()` returned. The owner confirmed normal startup, shooting, Canon menu access, reviewing captured photos with the Play button, and shutdown. The [application links offline](platform/5DS.114/phase4/README.md#application-compile-and-link-status). Full ML initialization on the camera remains open.

**Earlier diagnostics.** The owner confirmed all three V6 outer-loader checkpoints on the camera, through the point immediately before the call to the inner payload. Canon booted normally after each test. V7a confirmed the inner entry marker on hardware. Canon menu access and the SD readback were verified. Video shows the V7b restart marker followed by sustained red. V7b remains on hold. The V7c BSS marker appeared twice, the menu responded and the owner reported normal shutdown. The [V7d marker](platform/5DS.114/README.md#v7d-startup-copies) appeared twice after the startup copies. Canon reached the menu and the owner confirmed normal shutdown. The [V7e marker](platform/5DS.114/README.md#v7e-branch-patching) appeared twice, followed by menu navigation and apparent normal shutdown. The [V7f cache-return marker](platform/5DS.114/README.md#v7f-cache-return) appeared at insertion and the lamp cleared. The [V7g relocated startup marker](platform/5DS.114/README.md#v7g-relocated-startup) appeared at insertion. The owner confirmed normal power-on, shutdown and successful SD readback. The [V7h task creation wrapper marker](platform/5DS.114/README.md#v7h-task-creation-wrapper) appeared at insertion. The owner confirmed power-on and shooting. The [V7i initialization task marker](platform/5DS.114/README.md#v7i-initialization-task-entry) appeared at insertion and the lamp cleared. The [V7j pre-init marker](platform/5DS.114/README.md#v7j-pre-init-hook) appeared at insertion and the lamp cleared. [Port and diagnostic build](platform/5DS.114/README.md) · [Port changelog](platform/5DS.114/CHANGELOG.md)


Magic Lantern (ML) is a software enhancement that offers increased
functionality to the excellent Canon DSLR cameras.
  
It's an open framework, licensed under GPL, for developing extensions to the
official firmware.

Magic Lantern is not a *hack*, or a modified firmware, **it is an
independent program that runs alongside Canon's own software**. 
Each time you start your camera, Magic Lantern is loaded from your memory
card. Our only modification was to enable the ability to run software
from the memory card.

ML is being developed by photo and video enthusiasts, adding
functionality such as: HDR images and video, timelapse, motion
detection, focus assist tools, manual audio controls much more.

For more details on Magic Lantern please see [http://www.magiclantern.fm/](http://www.magiclantern.fm/)

There is a sibling repo for our patched version of Qemu that adds support
for emulating camera ROMs. This allows testing without access to a physical
camera, and automating tests across a suite of cameras.  
https://github.com/reticulatedpines/qemu-eos  
https://github.com/reticulatedpines/qemu-eos/tree/qemu-eos-v4.2.1 (current ML team supported branch)
