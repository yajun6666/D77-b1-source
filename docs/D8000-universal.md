# D8000-b1 universal Android build

Experimental arm64 PanVK on mali_kbase. The opt-in `d8000-universal` build adds two patches after the existing CSF and JM stack. Legacy build profiles keep their own selection. The JM v7 patches 002–005 have refreshed line numbers only. The historical RC5 WIP series and the archived MT6899 R3 patch set are outside this build.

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

The default lock digest uses the default g615-v11-csf profile. The universal profile digest is `sha256:d51478911278d7b3cb72f896c8f78e200629a53256d467483ac534cf822c29cf`. Both include the same pinned Mesa commit `5a07217f034b3e50d8c7c7794f97a2df1742613b`. The validation build used that commit's archive (tree `59c973a3c38cfd41db3f068862465b4422f9ebea`) with MESA_GIT_SHA1_OVERRIDE set to the pin. All 242 patches applied without offsets or fuzz. The stripped test library SHA-256 was `2a78bec244da1fcbc49f92152ba3ed8d4eb5fa5ce33a41391aa01e3c6d2d039e`.

## Device selection

- MT6899 uses the physical seven-core mask for the 112-byte CSF group request and resolves the AHB payload once per property query. This requires the board, GPU ID, variant 4, core mask, CSF firmware and uAPI in the tested configuration. Set PANVK_MT6899_DISABLE=1 to use the previous behavior.
- MT6878 uses the shared CSF path. Its GPU ID also occurs on MT6897. The two-core configuration does not select an MT6897-specific workaround.
- MT6893 adds one readback usage to the existing RGBA8 mapper fallback. Platform, size, CPU plane and pitch checks remain required. G77 MSRTSS policy is unchanged.

## Device checks on 2026-12-15

The same binary was checked by hash on all three devices. All passed AHB properties and GPU clear/readback at 64×64, 257×129 and 1280×720. MT6893 previously failed readback with VK_ERROR_INVALID_EXTERNAL_HANDLE. Six G77 720p modes passed, including finite HDR with PANVK_G77_FINITE_HDR=1. Both CSF devices passed two-layer rendering at n=8 and n=80. Disabling the MT6899 path was also checked on the candidate build.

| Device | BC2/3/7 strict tests | Neon Abyss with system driver | Neon Abyss with universal driver |
| --- | --- | --- | --- |
| 7400 MT6878 | 4/12 | Main menu | Main menu |
| 8050 MT6893 | 12/12 | Loading 0% | Loading 0%, gray logo |
| 8400 MT6899 | 4/12 | Main menu | Main menu |

The BC2 and BC3 errors on both CSF devices match the pre-port baseline. Exact mode with AFRC off reduced the errors on the candidate without eliminating them. Default compression settings remain unchanged. Across all tests 38 of 54 commands passed, including all 18 non-BC checks.

GameHub launched the local game via ADB with DXVK 1.10.3-async selected. Wine mappings confirmed the universal library. The menu background looked brighter on the universal driver. Menu screenshots are insufficient to establish color accuracy or sustained performance. On MT6893 Brotato via Zink remained at the Blobfish splash with both the universal and previous G77 b10 builds. These two MT6893 game checks remain open. No gameplay or Vulkan conformance claim. MT6897 (8300) and 8200 still need device testing.

