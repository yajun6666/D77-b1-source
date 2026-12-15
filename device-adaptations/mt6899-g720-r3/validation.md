# Device validation record

- Hardware: 24129RT7CC, MediaTek MT6899, Mali-G720 MC7, Android API 36.
- Kernel: `mali_kbase` UAPI 1.30, CSF global interface 0x03060000.
- Tested patch base: `ae54fbe4015b3c7ff551d9b909d066e33b5c7bcc`.
- R3 Android arm64 library SHA-256: `8bb675490c20dd6c4eb21a7b98af24e1407f85dbbe9ca8f819d1e0b2f1218d0e`.
- Test package archive SHA-256: `c6362275fea08e042925c9c1f8e7e37d00be3954ef02aa08477f189b957f7c1d`.

The device build passed Vulkan device creation and the tested maintenance5/6, layered-rendering, BC2/BC3/BC7 (linear, sRGB and mutable-format) and Android Hardware Buffer readback checks. GameHub ADB testing reached a menu or game scene on all eight installed games with the final R3 configuration. This does not establish Vulkan conformance, full-game compatibility or equivalence with the separately pinned D77 Mesa base.

The source patch is excluded from the D77 universal patch series pending a rebase and repeat build/test against that source tree. The preserved game-by-game report and raw test logs belong to the separate local validation project, not this public source contribution.

