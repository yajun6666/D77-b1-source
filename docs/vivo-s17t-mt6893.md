# vivo S17t / MT6893 source profile

This branch adds a source profile for the wired-tested vivo S17t (V2282A), MediaTek Dimensity 8050 / MT6893, Mali-G77 MC9. The observed GPU ID is `0x90800011`, PanVK architecture v9. The device exposes the `mali_kbase` JM kernel interface with uAPI 11.31.

The profile uses the existing `jm-v9` Mesa patch family, including its G77 model row and kbase JM backend, plus `032-rutabaga-driver-identity.patch`. The driver identity patch reports `rutabaga` through Vulkan physical-device properties. It keeps Mesa's `VK_DRIVER_ID_MESA_PANVK` enum because the implementation remains PanVK.

## Build

```sh
./scripts/fetch-mesa.sh
./scripts/apply-patches.sh --profile mt6893-g77-v9-jm
./scripts/build-android.sh --profile mt6893-g77-v9-jm
```

`source.lock` pins Mesa commit `5a07217f034b3e50d8c7c7794f97a2df1742613b` in the `yajun6666/mesa` fork. The remainder of the Mesa PanVK-kbase patch stack is included in this repository. Calculate the profile-specific patch-series digest with `scripts/compute-patch-series-id.py --profile mt6893-g77-v9-jm` before recording a build.

## Validation status

The currently installed `rutabaga` GameHub package is faux123 PanVK universal v2.0.0. It reached the Neon Abyss 2 and Dave the Diver title menus on this device. Those observations validate that binary on the device, not this source branch. The source profile and driver-name patch still require an Android build, package import, and device verification.