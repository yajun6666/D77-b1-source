# MT6899 Mali-G720 MC7 R3 source submission

This directory preserves the exact cumulative source patch used for the 8400 R3 device build, along with its hardware profile and validation record. It is deliberately outside `patches/`, so the `D77-b1-source` automatic patch-series scripts do not apply it and other device profiles are unchanged.

## Source-base boundary

The tested patch is based on `ganyao114/mesa-mali` commit `ae54fbe4015b3c7ff551d9b909d066e33b5c7bcc`. The D77-B1 universal source tree is pinned to `yajun6666/mesa` commit `5a07217f034b3e50d8c7c7794f97a2df1742613b`, then applies its own Mesa 26.3 patch series. Those are different source states.

Accordingly, `mt6899-r3.patch` is preserved as the verified implementation record. It is **not** declared applicable to the pinned D77 tree, and it is excluded from every default build and release flow. Rebase each change onto the prepared D77 Mesa tree, resolve the Android AHB behavior, then build and retest MT6899 before registering a patch under `patches/csf-v12/`. Do not apply this file blindly.

## Tested device profile

`profile.json` records the exact MT6899/G720 MC7, CSF and KBASE identifiers observed on 24129RT7CC. No GPU-family-wide default or system Vulkan driver is changed.

## Verified build

- Android arm64 library SHA-256 `8bb675490c20dd6c4eb21a7b98af24e1407f85dbbe9ca8f819d1e0b2f1218d0e`
- Packaged R3 archive SHA-256 `c6362275fea08e042925c9c1f8e7e37d00be3954ef02aa08477f189b957f7c1d`
- Device: 24129RT7CC, MT6899, Mali-G720 MC7, Android API 36.
- Vulkan device creation, maintenance5/6, layered rendering, BC2/3/7 linear/sRGB and mutable-format tests passed on the device's R3 source build. AHB readback tests also passed.
- Eight games were exercised with GameHub ADB launches. The full dated report, benchmark artifacts, logs and per-sample validation are in the D77-b1 validation checkout.

This is a device-specific test record, not Vulkan conformance or universal release qualification. See `profile.json` for the tested kernel ABI and exact GPU identifiers.

