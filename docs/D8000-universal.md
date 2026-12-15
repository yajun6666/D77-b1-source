# D8000-b1 universal Android build

Experimental arm64 PanVK on mali_kbase. The opt-in `d8000-universal` build adds three patches after the existing CSF and JM stack. Legacy build profiles keep their own selection. The JM v7 patches 002–005 have refreshed line numbers only. The historical RC5 WIP series and the archived MT6899 R3 patch set are outside this build.

## Build

Use a fresh Mesa checkout and the repository's host code generators, Android dependencies and X11 headers. The tested build used Linux, NDK r26d, API 29 and prebuilt host tools. Run from the patch repository root with ANDROID_NDK_ROOT set.

```sh
set -eu
export MESA="$PWD/work/mesa-d8000"
export BDIR="$PWD/build/android-d8000"
pin=$(python3 -c 'import json; print(json.load(open("sources.lock"))["mesaCommit"])')
mkdir -p work
git clone --no-checkout https://github.com/yajun6666/mesa.git "$MESA"
git -C "$MESA" checkout --detach "$pin"
test "$(git -C "$MESA" rev-parse HEAD)" = "$pin"
sh scripts/apply-patches.sh --profile d8000-universal --mesa "$MESA"
sh scripts/build-android.sh --profile d8000-universal --ndk "$ANDROID_NDK_ROOT"
sh scripts/validate-binary.sh --abi android dist/android-d8000-universal/libvulkan_panfrost.so
python3 scripts/compute-patch-series-id.py --profile d8000-universal
```

The default lock digest uses the default g615-v11-csf profile. The universal profile digest is `sha256:0c636941f4b96bb5f3071e1daeb6efe32796bf8c966d84bb4517d6a23d83f590`. Both include the same pinned Mesa commit `5a07217f034b3e50d8c7c7794f97a2df1742613b`. The validation build used that commit's archive (tree `59c973a3c38cfd41db3f068862465b4422f9ebea`) with MESA_GIT_SHA1_OVERRIDE set to the pin. All 243 patches applied without offsets or fuzz. The stripped test library SHA-256 was `6d05aa876563df09f32465f1830ff66808db547683389d2c7095ce817e7828a8`.

## Device selection

- MT6899 uses the physical seven-core mask for the 112-byte CSF group request and resolves the AHB payload once per property query. This requires the board, GPU ID, variant 4, core mask, CSF firmware and uAPI in the tested configuration. Set PANVK_MT6899_DISABLE=1 to use the previous behavior.
- MT6878 uses the shared CSF path. Its GPU ID also occurs on MT6897. The two-core configuration does not select an MT6897-specific workaround.
- MT6893 adds one readback usage to the existing RGBA8 mapper fallback. Platform, size, CPU plane and pitch checks remain required. G77 MSRTSS policy is unchanged.

## Neon Abyss on DXVK 2.7.1 async, 2026-12-15

With the original build, Wine aborted in vkWaitForPresentKHR on all three phones. Disabling present wait alone left a gray frame. Patch 003 also disables the KHR and EXT swapchain maintenance1 aliases and their shared feature bit. DXVK can then use its alternative presentation path. Selection requires Android kbase, the exact NeonAbyss.exe application name, DXVK engine version 2.7.1 and one of the three verified board and GPU ID pairs. Neon Abyss 2 and other applications keep the normal capabilities.

Use the GameHub component dxvk-v2.7.1-1-async with the open driver. The system driver comparison uses 1.10.3-async. All three phones reached the main menu with the same patched ICD. Wine mappings and DLL checksums confirmed the driver and DXVK selection. MT6893 had intermittent loading stalls during testing. Two consecutive launches with the final driver in its own slot reached the menu, with Unity assembly reload alone taking about 51–52 seconds. A separate MT6899 retest switched to the Steam UI. No save was opened. Gameplay and long sessions remain unverified.

All 18 non-BC checks passed again across the three phones. The BC results below are historical. The current patch leaves texture decoding unchanged.

## Earlier device checks at 6299d0f with DXVK 1.10.3 async

The same binary was checked by hash on all three devices. All passed AHB properties and GPU clear/readback at 64×64, 257×129 and 1280×720. MT6893 previously failed readback with VK_ERROR_INVALID_EXTERNAL_HANDLE. Six G77 720p modes passed, including finite HDR with PANVK_G77_FINITE_HDR=1. Both CSF devices passed two-layer rendering at n=8 and n=80. Disabling the MT6899 path was also checked on the candidate build.

| Device | BC2/3/7 strict tests | Neon Abyss with system driver | Neon Abyss with universal driver |
| --- | --- | --- | --- |
| 7400 MT6878 | 4/12 | Main menu | Main menu |
| 8050 MT6893 | 12/12 | Loading 0% | Loading 0%, gray logo |
| 8400 MT6899 | 4/12 | Main menu | Main menu |

The BC2 and BC3 errors on both CSF devices match the pre-port baseline. Exact mode with AFRC off reduced the errors on the candidate without eliminating them. Default compression settings remain unchanged. Across all tests 38 of 54 commands passed, including all 18 non-BC checks.

GameHub launched the local game via ADB with DXVK 1.10.3-async selected. Wine mappings confirmed the universal library. In that build the menu background looked brighter on the universal driver. Menu screenshots are insufficient to establish color accuracy or sustained performance. On MT6893 Brotato via Zink remained at the Blobfish splash with both the universal and previous G77 b10 builds. Brotato remains open. See above for the later Neon Abyss results. No gameplay or Vulkan conformance claim. MT6897 (8300) and 8200 still need device testing.
