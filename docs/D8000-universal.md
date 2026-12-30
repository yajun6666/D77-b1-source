# D8000-b1 universal Android build

Experimental arm64 PanVK on mali_kbase. The opt-in `d8000-universal` build adds ten D8000 patches and five MT6896 patches after the existing CSF and JM stack. Legacy build profiles keep their own selection. The JM v7 patches 002–005 have refreshed line numbers only. The historical RC5 WIP series and the archived MT6899 R3 patch set are outside this build.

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

The 255-patch universal series has digest `sha256:97f6b037d702c281638f509e7b6ed121992a817680fa46f2058ade4507274380`. Strict replay on the pinned Mesa tree and an independent Android arm64 build reproduced the tested library byte for byte. Its stripped SHA-256 is `49c195cba3ef4582db7c7f61a2e01407229a162adc29adb822e7e1acb4806e65`.

The 254-patch universal series added MT6896 support. Its patch-series digest is `sha256:482a5300a2bfdc2ae32f74292541ea6920b2d9f87c3ae218cd6cf419a511f080`. The stripped Android arm64 library produced with the build configuration above has SHA-256 `cfd58955d4a1a8f6c24fd7e49aa74b17ad8dfda6868a7ce0c61de03ff7e71b32`. The five MT6896 patches are selected and hashed only for this profile.

The previous universal profile digest was `sha256:2a1bd0873eb79a7f29a98f1146150e41c10e4a6f37a7f46fbc346fcbdb8a742d` for the 249-patch series, and was `sha256:0cda7eac27854f8bc1e5adcc8e30b9ddb6b23b64e4033fccee72a25194468cce` for the 248-patch series and `sha256:3b68732e8e1ac4d877db2890f96c4668efdb31d6bf7d559ca4d8055cd1533efb` before d8000 008. The tested configuration uses the pinned Mesa commit `5a07217f034b3e50d8c7c7794f97a2df1742613b` (tree `59c973a3c38cfd41db3f068862465b4422f9ebea`). The 246-patch baseline, the 247-patch candidate and the 248-patch series all applied without offsets or fuzz and passed Android arm64 ABI checks. The 249-patch series passed the strict replay and a rebuild from the replayed tree reproduced the library byte for byte. The earlier 246-patch validation build had stripped library SHA-256 `026740b0c620e98d58b1ec8d4d07510e86f57c383f74bd17ef8f4cc03923613d`; the 248-patch library is `3de16c8834a55af0596d062252ec1d8e371f8a017689fa375d1843ae803f4808` and the 249-patch library is `665a025ff213e9b9949a1d6be166476d1c94b454e74d211103abe53e6d90f79e`. The digest is taken over file bytes, so compute it from LF content; a checkout with CRLF line endings gives a different value.

The [experimental MT6897 build and game register](G615-MT6897-8300-ADAPTATION.md) use a separate profile. Patches 007 through 010 are applied and hashed only for `d8000-universal`. The other seven profiles keep their patch selection and artifact IDs.

## Attachmentless draws on kbase v10 (patch 010)

A pass without attachments can declare more layers than its draws use. A 32768 by 32768 pass with 256 layers required 32 tiler descriptors on v10. On the tested phone, a six-vertex draw in such a pass was followed by a CSF tiler heap OOM and stalled display fences.

When a new primary context has no attachments, multiview or rendering flags, and the declared layer count exceeds one tiler descriptor, PanVK checks the rasterizing vertex shader. If the shader cannot write Layer, only layer zero can receive primitives. PanVK defers the other layers and still runs the draw. A subsequent layer writer or a request for a full context first finishes the narrow context and restores the original layer count. Generated preraster draws use the full path. Existing full contexts stay full. This leaves Vulkan limits, queue synchronization and heap settings unchanged.

Run `python3 scripts/test-d8000-attachmentless-layers.py "$MESA"` after applying the patches. The host test compiles the applied decision code with stubbed descriptor and split operations. It checks layer counts 1 through 256, eligibility, transitions, error returns and unchanged behavior on v11 and v12.

On MT6896 (Mali-G610 MC6, kbase 1.5), Need for Speed Rivals reached its title screen twice in GameHub. The first session ran for about seven minutes including police training and a short drive. Both sessions exited through GameHub. No tiler heap OOM, display fence timeout, device loss or reboot was observed on these runs. Other devices, prolonged gameplay and passes that actually write to all 256 layers remain untested on hardware.

## Device selection

- MT6899 uses the physical seven-core mask for the 112-byte CSF group request and resolves the AHB payload once per property query. This requires the board, GPU ID, variant 4, core mask, CSF firmware and uAPI in the tested configuration. Set PANVK_MT6899_DISABLE=1 to use the previous behavior.
- MT6878 uses the shared CSF path. Its GPU ID also occurs on MT6897. The two-core configuration does not select an MT6897-specific workaround.
- MT6893 adds one readback usage to the existing RGBA8 mapper fallback. Platform, size, CPU plane and pitch checks remain required. G77 MSRTSS policy is unchanged.

## MT6896 Dimensity 8200

The tested device is `pearl`, with Mali-G610 MC6 (`0xa8670000`), shader core mask `0x130013` and kbase CSF uAPI 1.5. Android reports board `mt6895` and SoC `MT6896`. The patch set makes the following changes.

- Allow the existing read-only RGBA8 AHardwareBuffer fallback for the matching Android board and SoC. Size, pitch and locked CPU plane checks still have to pass.
- Use native BC1 to BC3 on the matching GPU when the reported format bits and sampler capabilities allow it. Keep BC emulation for the remaining formats.
- Try binding the three command streams to one group on the tested uAPI when the firmware exposes enough slots. Clean up and retry with split groups on initialization failure. This path leaves incremental rendering disabled and preserves synchronization and timeouts.
- Trim unused vertex outputs and compact the varying layout for eligible linked vertex and fragment shaders. The linked shader cache includes its own ABI marker. Unsupported layouts keep their existing path.

The reconstructed source and stripped library match the on-device perf10 build. In GameHub's Tomb Raider (2013) benchmark at 1280×720 with matched in-game settings, the open-source library with DXVK 2.7.1-1-async averaged 28.7 FPS in the same-container comparison and 28.0 FPS on the subsequent run. The system driver with DXVK 1.10.3-async averaged 44.2 FPS. Both used Proton 12.29 and the device's highest performance mode. The combinations use different DXVK versions. Validation covers the built-in benchmark on this device. Other games and long sessions have yet to be tested with this patch set.

## Shared shader compiler fix (patch 007), 2026-12-21

Patch 007 backports Mesa `33e6787644a05af64415690e9ed466f1aab51d5a` to restore `VA_MEMORY_ACCESS_FORCE` for compiler-generated thread-local storage spills and refills. It does not use a game or SoC allowlist, modify null-buffer handling, or change WSI policy. In synthetic compute shader comparisons, v6/v7 machine code was unchanged. On v9/v10/v11/v12 only the TLS spill/refill memory-access field changed to `.force`; spill/refill counts, metadata, and spill-free code were unchanged. These are compiler checks, not hardware tests for those other targets.

### MT6899 USB validation

On a Dimensity 8400 (MT6899), the Android arm64 candidate reached the Black Ops III title screen and rendered the animated main menu, with the model, textures, and menu text visible. Both runs used the same GameHub setup, `dxvk-v2.7.1-1-async`, and the existing per-game `PANVK_MT6878_WINE_WSI=1` opt-in. The baseline without patch 007 also passed first-present validation and rendered the opening sequence. The test stopped the baseline before the title screen when Android `MemAvailable` fell below the 1.5 GiB test guard. This was not an observed GPU crash and does not establish whether patch 007 is needed to reach the menu.

Neither run reported `VK_ERROR_DEVICE_LOST` in the available Android logs. Kernel logs were not readable in this session. Campaign gameplay and long-run stability were not tested. The original device driver and settings were restored after the test.

## GameHub bridge present-wait abort (patch 008), 2026-12-24

Patch 008 makes the Wine presentation fallback of patches 003-005 the default whenever GameHub's GameScope bridge ICD loads the driver. GameHub marks that case with `GAMESCOPE_DRIVER_PATH` in the process environment. The bridge advertises `VK_KHR_present_wait` and `VK_EXT_swapchain_maintenance1` to the application but forwards `vkWaitForPresentKHR` with its own swapchain handle. PanVK reads its swapchain function table from that foreign object and jumps to a non-executable address, and the Wine process aborts with `Assertion failed: !status && "vkWaitForPresentKHR"` about one second after the first present. Patches 003 and 004 only covered one application name or an explicit opt-in for DXVK 2.7.1, so any other DXVK 2.7.1 title aborted without the per-game variable. The bridge failure depends on neither the application nor the engine version, so 008 checks neither the engine nor the board; the extension, its alias and both feature bits stay hidden together as before.

`PANVK_MT6878_WINE_WSI` keeps its meaning: unset selects the fallback under the bridge, `1` still selects it for DXVK 2.7.1 on the listed boards outside GameHub, and any other value restores the previous capabilities. logcat reports the chosen path as `panvk: GameHub GameScope bridge WSI fallback` or `panvk: <reason> DXVK 2.7.1 WSI fallback`.

### MT6878 validation

On an MT6878 (Mali-G615 MC2, kbase CSF 1.21) with GameHub 7.0.1 and `dxvk-v2.7.1-1-async`, the local Hollow Knight install reached its main menu at 59-61 fps and stayed there for more than ten minutes, passed first-present validation (`LaunchValidationTrace terminal result=Passed`) and wrote no assertion to its Unity log, with no per-game environment variable. With `PANVK_MT6878_WINE_WSI=0` the same binary aborted as before; with `1` it reached the menu again. The installed library is the 83f1d30 series (d8000 001-004) plus this change (`8e2c0b15e3d12428168e150a7b232d5feaa42a120e64600b1a8945d54e6af3b9`), whose base rebuilt byte for byte as `9a17e999d1dd5fb7d67c2b7cc1611887ecf76753873973ffd02c82cae44d0189`. The complete 248-patch series reached the same menu. No save was opened. Gameplay and long sessions remain unverified.

## Steam emulator app id under GameHub, 2026-12-28

Terraria 1.4.4.9 (XNA on wine-mono 10.4.1, 32-bit x86 under FEX, FNA3D rendering through SDL3 and winevulkan) stayed alive without a frame until GameHub gave up (`Failed(reason=NoFirstPresent)` after about 185 seconds), with every driver and DXVK selection tried. The cause is outside the graphics stack and needs no driver change. GameHub 7.0.1 starts the game with `SteamGameId=-1`, written after the per-game environment variables. The game ships the gbe_fork Steam emulator, which gives `SteamAppId`, `SteamGameId` and `SteamOverlayGameId` precedence over `steam_appid.txt` and accepts any value other than 0 and 1, so `-1` became app id 4294967295 and the file's 105600 was ignored. `AchievementsSocialModule.Initialize()` then polls with `Pulse()` and `Thread.Sleep(10)` until a `UserStatsReceived_t` callback carries game id 105600, which never arrives; a thread snapshot showed the main thread in that sleep and both Steam helper threads idle in `Monitor.Wait`. The `wine-mono … eglib/gpath.c:115: assertion 'filename != NULL' failed` line is printed in the working runs too and is not the blocker, which corrects the earlier reading in the [MT6897 register](G615-MT6897-8300-ADAPTATION.md).

Add `SteamOverlayGameId=<app id>` (105600 for Terraria) to the game's GameHub environment variables and keep the existing variables. `SteamGameId` or `SteamAppId` in that field does not help: the launcher overwrites the first after applying the field, and the emulator lets `SteamGameId` win over the second. Any other title that bundles the same emulator and compares the reported app id needs the same variable.

### MT6878 validation

On an MT6878 (Mali-G615 MC2, kbase CSF 1.21) with GameHub 7.0.1 and `dxvk-v2.7.1-1-async` selected, the local Terraria install reached its language selection screen at 59 fps and stayed there for more than ten minutes with the driver the game already had selected: the `rutabaga-26.12.27-mali-gen3` slot (`687c6666…`), a D8000-b1 Release build of `c3f9a8a` that was installed on the device beforehand. It is not a driver bundled with the launcher; that reading of the earlier session notes was wrong. With the universal driver slot (`8e2c0b15e3d12428168e150a7b232d5feaa42a120e64600b1a8945d54e6af3b9`, the 83f1d30 series plus patch 008) loaded through the GameHub bridge, it passed first-present validation (`LaunchValidationTrace coordinator_first_present firstPresentElapsedMs=85177`) and reached its main menu at 59 fps. logcat reported `panvk: GameHub GameScope bridge WSI fallback` in the game process. Of three launches on that slot, two reached the menu with first present at about 85 seconds; the third, a cold start, ended with `Wine exited: code=0xc0000005` before the first frame, about 70 seconds into the launch, for a reason that was not determined. Without the variable the same installation stayed alive without a frame and was reported as `Failed(reason=NoFirstPresent, durationMs=185092)`. Gameplay and long sessions remain unverified.

## kbase tiler heap OOM handling on v11 (patch 009), 2026-12-28

Wandering Sword 1.24.32 (Unreal Engine 4, D3D11 through DXVK) went black about 20 seconds after its first frames on an MT6878 phone and DXVK reported `VK_ERROR_DEVICE_LOST`. The kernel log of the r44p1 kbase shows the sequence: `Ctx <pid>_<ctx> Group 0 CSG 0 CSI: 0`, `CS_FATAL.EXCEPTION_TYPE: 0x41 (CS_UNRECOVERABLE)`, `Preparing to soft-reset GPU`, `Terminate ctx …, cs_error_worker`. Mesa logs `CSF group 0 CSI 0 fatal error: status 0x00000041 (exception 0x41)` and then a subqueue timeout. Nothing else is logged. That is what an unanswered tiler heap OOM looks like: when the firmware asks for a new heap chunk and the kernel cannot provide one, it answers with a NULL chunk and raises TILER_OOM on the CS that asked, and that exception only reaches a handler registered on a CS of the same queue group. In the public kbase source (`validate_allocation_request` in `mali_kbase_csf_tiler_heap.c`) the kernel answers -EBUSY when the render passes in flight exceed `target_in_flight` or when the heap is at `max_chunks` with fragment work pending, and -ENOMEM when the heap is at `max_chunks` with none. -EBUSY always becomes a NULL chunk without a log line. -ENOMEM is logged and terminates the group unless the group was created with `BASE_CSF_TILER_OOM_EXCEPTION_FLAG`, and a failed page allocation logs `Could not allocate chunk of size`. In every failing launch the game's heap still had its four initial chunks, while the launches that survived grew it to 23 chunks at the same point, about 17 seconds after the device was created, when the title scene starts. So the trigger here is a chunk request that kbase refuses long before `max_chunks`, not an exhausted heap. With one queue group per subqueue the vertex/tiler CS has no OOM handler and the exception is fatal. The heap counters that decide the in-flight check live in a device mapping that cannot be read from another process, so the -EBUSY branch is an inference from the source and from the absence of any log line; why that count was too high in these launches was not established.

Patch 009 ports the incremental rendering layout of jm-v7-wip 0161 and 0167 to this line. On v11 all three subqueues of a queue share one kbase queue group created with `BASE_CSF_TILER_OOM_EXCEPTION_FLAG`, and each fragment pass returns its heap chunks (FINISH_FRAGMENT without the FRAGMENT_COMPLETED and FRAGMENT_END statistics). A refused chunk request then runs the tiler OOM handler on the fragment CS of the same group instead of ending the command stream. The layout is the default on v11 only. `PANVK_KBASE_TILER_IR=0` restores one queue group per subqueue with heap renewal as the only chunk recycling, `1` forces the layout on. Other architectures keep the previous behaviour. logcat reports the accepted layout as `kbase: queue_group_create layout=112 bytes, 3 CS, csi_handlers 0x1`; the previous layout logged `layout=32 bytes` on the same kernel.

### MT6878 validation

Both drivers ran the same local install with GameHub 7.0.1, `dxvk-v2.7.1-async` and `-ResX=1280 -ResY=720 -windowed`; only the GPU driver slot differed, and the kernel log, Mesa log and the chunk counts of the game's tiler heaps were captured for each launch. With the `rutabaga-26.12.27-mali-gen3` slot (the D8000-b1 Release build of `c3f9a8a`, the driver the game already had selected) the kernel fault above came back in three of ten launches, at the first frame, 16 seconds and 21 seconds after first present; the third was a launch with heap renewal disabled (`PANVK_KBASE_HEAP_RENEW_INTERVAL=0`). Each faulted launch stopped with the heap at 4 chunks. The other launches reached the title screen with a heap peak of 23 chunks. The first reproduction, earlier that evening, had the same kernel lines. With patch 009 (library `665a025ff213e9b9949a1d6be166476d1c94b454e74d211103abe53e6d90f79e`) none of eleven launches hit a kernel fault. Eight of them stayed at the title screen with a heap peak of 15 chunks. One ran through the new-game setup page and seven minutes of the opening scene. One loaded the newest save into free-roam gameplay and kept running for 23 minutes, about 12 of them with the character walking around; the DXVK HUD read 20-21 fps and the heap stayed at 10-11 chunks. No CSF fault, GPU reset or `VK_ERROR_DEVICE_LOST` appeared in the kernel or Mesa logs of these launches, and the game's save files were unchanged afterwards. Battles, menu-heavy scenes and longer sessions were not exercised.

Hollow Knight ran once on the same slot as a regression check: first present after 51 seconds, main menu, 150 seconds without a kernel fault, tiler heap at 4 chunks. The DXVK HUD read 43-55 fps there and 35-46 fps in one run on the game's own slot (`b9dc5345…`, a build without this patch, which logged `layout=32 bytes`). These are single runs with instantaneous readings taken while screenshots were captured, not a performance comparison. The game's driver selection was restored afterwards. The same `0x41` fault that Wandering Sword showed on MT6897 on December 21 was not retested with this patch, and `PANVK_KBASE_TILER_IR=0` was not exercised on the device.

## MT6899 Wine launch fixes, 2026-12-17

Patch 005 lets MT6899 Wine containers opt in to the existing DXVK 2.7.1 WSI fallback with `PANVK_MT6878_WINE_WSI=1`. Patch 004 restricted that opt-in to MT6878, which left MT6899 on the standard presentation path that DXVK 2.7.1 could not complete on the tested GameHub container.

Patch 006 handles null uniform/storage buffer descriptors on v12. Buffer loads through a `NULL_DESCRIPTOR` used its zero base as the memory address instead of failing the bounds check, so DXVK null bindings faulted once the game moved past its first frames into compute-heavy scene loading. On v12 these bindings are now written as zero-sized Buffer descriptors, which the hardware rejects as out of bounds and returns zero for; other architectures keep `NULL_DESCRIPTOR`.

In the earlier December 17 MT6899 test (not the December 21 USB comparison), Call of Duty: Black Ops III with GameHub, Steam and DXVK 2.7.1 async passed first-present validation (`LaunchValidationTrace terminal result=Passed`), rendered visible 3D frames 30-60 seconds after first present, and ran for 246 seconds after first present without a kbase CSF fatal fault or DeviceLost, past the earlier 60-77 second fault window. The 11.5 GB device needed periodic background process cleanup during the loading run and later reaches Android low-memory limits, so this is a startup-path validation rather than a main-menu or gameplay conformance claim.

## Per-game Wine compatibility on MT6878, 2026-12-16

In the affected GameHub container, select dxvk-v2.7.1-1-async and set `PANVK_MT6878_WINE_WSI=1`. Restart the game completely. Remove the setting to restore standard presentation features. Neon Abyss retains its automatic workaround. Avoid setting this globally because it removes presentation features that other applications may use.

Patch 004 requires Android kbase, MT6878, GPU ID 0xb8a31030 and the DXVK 2.7.1 engine. The switch leaves MT6897 and the other boards unchanged. It reuses patch 003 to hide present wait and both swapchain maintenance1 aliases with their feature bits. VKD3D and native Vulkan instances with other engine identities remain unaffected.

On Mali-G615 MC2, Cult of the Lamb, Dave the Diver and Hollow Knight Silksong aborted in Wine vkWaitForPresentKHR before this change. All three reached their title screens or menus with the switch enabled. Hades, Sekiro, Assassin's Creed Rogue, Watch Dogs, Tomb Raider, Octopath Traveler II, Octopath Traveler 0 and Wandering Sword also reached titles or menus. Neon Abyss reached its menu without the switch. Some launches took more than two minutes. Wandering Sword briefly showed incomplete background graphics on first load. The second launch displayed the full scene. These are startup checks only. No gameplay or sustained performance claims are made. Other SoCs were not retested on hardware for patch 004.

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
