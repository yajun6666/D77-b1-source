# 天玑 8050 开源 Vulkan 驱动实机登记

## 2026-12-15 · b8 和 b10 实机回归

vivo V2282A，MT6893，Mali-G77 MC9，Android 15，kbase JM 11.31。GameHub 本机 7 款均已显示可交互的游戏场景。《土豆兄弟》保留 b10 和默认启动参数，另 6 款保留 b8。GameHub 及 Proton 11.0-arm64x-7-12.15 组件在测试期间更新过。帧率均为面板离散读数，只覆盖表中场景，未做长时稳定性测试。截图和过滤日志在本地 `dist/fix/`。

| 游戏 | 最后实测结果 | 复测范围与本地证据 |
|---|---|---|
| 潜水员戴夫 | **b8 可操作**。PID 31156，1280×720，Android direct。序幕、水面、船只、海底、角色和中文均可见。摇杆移动后深度从 8.5 米变为 7.1 米，两张图分别为 17、15 FPS。 | b6 窗口化和单线程参数仍为 0 FPS，Unity 另报域名解析失败。已清空参数，保留 b8。仅测水下教学，未测长时运行。见 `dave-b8-main.jpg`、`dave-b8-tutorial.jpg`、`dave-b8-move.jpg`、`dave-b8-brief.log`。 |
| 土豆兄弟 | **b10 进入对局**。清空参数后 PID 32306，默认 Zink GLES3。按手机日志时间，加载约 12 分钟。第一波 33 FPS、第二波 39 FPS，中文商店与升级页可见。 | 默认配置复测期间手机端有其他输入，停止注入按键后观察到对局推进，未独立验证摇杆位移。见 `bro-b10-default-load.log`、`bro-b10-default-title.jpg`、`bro-b10-default-observe4.jpg`、`bro-b10-default-observe5.jpg`、`bro-b10-default-observe7.jpg`、`bro-b10-default-observe8.jpg`。 |
| 空洞骑士：丝之歌 | **b8 可操作**。PID 10309。中文标题用键盘 Z 确认，片头黑屏时按 Z 跳过。洞窟中按住 A 绑丝回血、向左移动和镜头滚动有效，24–28 FPS。 | 片头仍有 GStreamer `gst_caps_is_fixed` 断言，因果未确认。见 `silk-b8-land.jpg`、`silk-b8-bind.jpg`、`silk-b8-walk.jpg`、`silk-b8-video.log`、`silk-b8-brief.log`。 |
| 咩咩启示录 | **b8 可操作**。PID 11853。960×540，进入开场后角色能移动，13–19 FPS。 | 启动较慢，有 GStreamer 断言，菜单曾先蓝后红，色彩准确性未确认。见 `cult-b8-world.jpg`、`cult-b8-walk.jpg`、`cult-b8-path.jpg`、`cult-b8-brief.log`。 |
| 绝对魔权 | **b8 配合 G77Console 可操作**。PID 13734、17353。两次启动成功。第二次选择加兰德拉，营地对话、移动与镜头滚动有效，8–9 FPS，明显卡顿。 | 直接运行仍在创建设备前退出。第一次测试遇到 GameHub 更新中断。见 `absolum-b8-brief.log`、`absolum-update.txt`、`absolum-retest-talk.jpg`、`absolum-retest-walk.jpg`、`absolum-retest-forward.jpg`、`absolum-retest-brief.log`。 |
| 霓虹深渊 | **b8 可操作**。PID 22036。酒吧往返移动时镜头和交互提示变化，抽样 37、36、56 FPS。 | 保留原游戏设置，未重测 b5 的 720p 配置。见 `neon-b8-bar.jpg`、`neon-b8-move.jpg`、`neon-b8-back.jpg`、`neon-b8-brief.log`。 |
| 霓虹深渊 2 | **b8 可操作**。PID 22404。普通难度，序章起身、移动、坐下对话，转入教学后通过房间并用 LT 跳跃。教学落地、移动、下一房间和跳跃分别为 48、49、43、39 FPS。 | 见 `neon2-b8-land.jpg`、`neon2-b8-door.jpg`、`neon2-b8-room.jpg`、`neon2-b8-lt.jpg`、`neon2-b8-brief.log`。 |

### 绝对魔权的启动设置

直接启动 `Absolum.exe` 在系统驱动、b4、b5、b6 和 b8 上均出现 `0x4b1b53b5`。参考 [Wine 兼容性报告](https://github.com/Broyojo/hadron/issues/184)，用独立程序调用 `CreateProcessW` 并传入 `CREATE_NEW_CONSOLE`，等待子进程并传回退出码。启动程序只运行同目录的原版文件，不传递额外启动参数。

在仓库根目录用 MinGW-w64 构建。把生成文件放在手机 `Download/Absolum/Absolum/x64.steam/`，GameHub 该游戏启动文件选 `G77Console.exe`。恢复时选回 `Absolum.exe`。已实测文件 `dist/b8/G77Console.exe` 与手机 SHA-256 一致，为 `df5288d9f0e9af21afeee47a1ce161c3f17e7701d776971799b915ff4a97c191`。重新链接的 PE 时间戳可能不同。

```sh
x86_64-w64-mingw32-gcc -Wall -Wextra -Werror -O2 -municode -mwindows -s -o G77Console.exe scripts/gamehub/G77Console.c
```

### 土豆兄弟的内存修复

- b8 默认 GLES3 两次显示启动画面后以 `0x1` 退出。系统驱动 GLES2 观察近 9 分钟仍在启动画面，手动退出。这个对照没有确认死锁。见 `bro-b8-repeat-brief.log`、`bro-system-reconnected.jpg`、`bro-system-reconnected.log`。
- b8 加 `-v --video-driver GLES2` 后仍在载入资源时退出。Android 记录 GameHub 主进程 PID 10378 因 LOW_MEMORY 被回收。此结论仅适用于该次运行。b9 诊断版记录到单次申请 1885184 KiB，Vulkan 设备堆增长至约 5 GiB，驱动私有分配的主要计数基本不变。见 `bro-v-lowmem.log`、`bro-v-load.log`、`bro-b9-mem.log`。b9 仅用于诊断。
- Mesa Zink 的 `zink_resource.c` 会给普通单采样纹理设置 MSRTSS 标志。PanVK 的 `panvk_image.c` 会把各个支持的采样数对应的附加图像计入内存需求。补丁 041 在 kbase、架构 9、GPU ID `0x90800011` 上同时关闭 `VK_EXT_multisampled_render_to_single_sampled` 及其功能位。需要该扩展的应用应保留 b8，普通 MSAA 能力仍在。
- 两次采用相同的 GLES2 详细日志参数。载入腕龙资源附近，Android 的 GL mtrack 分别为 3272328 和 318472 KiB。采样有秒级偏差，不能当作峰值。见 `bro-v-mem2.txt`、`bro-b10-mem3.txt`、`bro-b10-load.log`。b10 PID 25758 在启动画面停留约 8 分钟后进菜单，首次对局截图 41 FPS，能进入失败结算。见 `bro-b10-menu2.jpg`、`bro-b10-live2.jpg`、`bro-b10-afterwave.jpg`。
- 独立重放 234 个补丁后比对 Panfrost 源码一致。Android 静态验证与六项 720p 读回均通过，单次 921600 像素零错误。扩展及功能位在 b8 为 1、b10 为 0，颜色采样掩码同为 `0xd`。见 `dist/b8/msrtss-negative.log`、`dist/b10/patches.log`、`dist/b10/static.txt`、`dist/b10/offscreen.log`。包内 SO 及手机 ZIP 已比对。

```sh
ANDROID_NDK_ROOT=/root/android-ndk-r26d ADB=adb.exe tests/g77/run.sh "$SERIAL" dist/b10/libvulkan_panfrost.so msrtss-off
(cd dist/b10 && sha256sum -c SHA256SUMS.txt)
```

| 本地制品 | SHA-256 |
|---|---|
| `dist/b10/rutabaga-G77-b10.zip` | `72ac8a1b3ca21523c345ca951f896b74b137d698335b337ccbea5a8ee3539854` |
| `dist/b10/libvulkan_panfrost.so` | `8e5eb8c5de15246304e075fde8511effb22ab904a4f9f34a40bfdbd8c2970bc9` |

### Android 图像释放修复

- 039 在 G77 JM 等待 GPU 工作完成后，用内核 stream 和 soft fence trigger 导出已完成的同步文件。内核不支持时保留 Vulkan 已完成值 -1。此路径有 CPU 等待和额外提交开销。b6 的直接信号量、栅栏导出通过，游戏仍黑屏。
- b7 诊断包记录到《潜水员戴夫》提交绘制成功后，`vk_drm_syncobj.c:430` 多次返回 `VK_ERROR_UNKNOWN`。kbase 采用 CPU 同步对象，原设备初始化却安装了只适用于 DRM syncobj 的复制回调，导致 Android 释放图像在导出前失败。见 `dist/fix/dave-debug.log`。b7 只用于诊断。
- 040 仅在 DRM 设备初始化时设置该回调。kbase 使用 Mesa 原有 QueueSubmit2 路径等待信号量，再导出同步文件。未跳过同步。b8 从 Mesa `5a07217f034b3e50d8c7c7794f97a2df1742613b` 重放 233 个补丁，未带入 b7 追踪代码。静态校验、ZIP 解压和包内 SO 比对通过，手机 ZIP 哈希一致。
- 新增独立 release 用例。b6 同一调用返回 -13，b8 成功。六项 720p 读回各 921600 像素零错误，均完成销毁。检查两个同步文件可轮询、内核报告完成和栅栏重置。此用例覆盖 ICD 信号量释放路径，完整窗口呈现由 GameHub 实机验证。老版本五项测试用 `legacy`。日志在 `dist/b6/release-negative.log`、`dist/b8/offscreen.log`，本轮游戏证据在 `dist/fix/`。

```sh
ANDROID_NDK_ROOT=/root/android-ndk-r26d ADB=adb.exe tests/g77/run.sh "$SERIAL" dist/b8/libvulkan_panfrost.so
(cd dist/b8 && sha256sum -c SHA256SUMS.txt)
```

| 本地制品 | SHA-256 |
|---|---|
| `dist/b8/rutabaga-G77-b8.zip` | `dac5c1f490ab3df247b01358c8f0150b3691e803f5f293112b7de50f97f7624e` |
| `dist/b8/libvulkan_panfrost.so` | `85261da8b9b216b2c6e00a15685f35309449cb3f8bf8dd1f8a73ec148cf2d596` |

## b5 历史记录

2026-12-14 · vivo V2282A · MT6893 · Mali-G77 MC9 · Android 15 · kbase JM 11.31

GameHub 本机可见的 7 款游戏均有本地 EXE，均已选择 b5 试启动，6 款日志确认创建了 b5 Vulkan 设备。1 款进入可操作场景，1 款到标题页，3 款持续黑屏，2 款异常退出。未逐一核实发行平台。所有结果仅适用于本机与本次配置。

## 逐款修复与复测

| 游戏 | b4 基线 | b5 实测与结论 | 后续验证 | 本地证据前缀 |
|---|---|---|---|---|
| 霓虹深渊 | PID 27674，Wine `0x3` | PID 6397，酒吧可操作，移动和背景滚动正常 | 战斗、长时稳定性及冷启动重复性 | `neon-b5` |
| 霓虹深渊 2 | PID 20623，Wine `0x3` | PID 22679，显示标题、背景和服务条款，未同意或拒绝 | 待用户决定条款后才能验证实景 | `neon2-b5` |
| 土豆兄弟 | PID 28423，交换链创建报 `VK_ERROR_INVALID_EXTERNAL_HANDLE`，Wine `0x1` | PID 3405，1×1、1280×705 均通过校验，Godot 已识别 Zink / PanVK，黑屏后仍退出 `0x1` | 分离 Zink 呈现、进程退出与内存压力 | `brotato-b5-solo` |
| 咩咩启示录 | PID 26746，Wine `0x3` | PID 9146 和 15285，直渲开关两轮均黑屏，手动退出 | 检查 720p 转 960×540 后反复创建缓冲区与视频播放 | `cult-b5`、`cult-b5-regular` |
| 潜水员戴夫 | PID 19893，Wine `0x3` | PID 24836，720p 缓冲区校验通过，持续黑屏，手动退出 | 对照系统驱动的首帧与交换链重建 | `dave-b5` |
| 空洞骑士：丝之歌 | PID 17495，Wine `0x3` | PID 32740，720p 缓冲区校验通过，黑屏且可见指针，手动退出 | 区分 Wine 映射异常和渲染停滞 | `silk-b5` |
| 绝对魔权 | 选 b4 与系统驱动均退出 `0x4b1b53b5` | 确认设置为 b5，仍为同一退出码，未见 Vulkan 设备创建日志 | 先核对 Wine 启动、依赖和游戏运行环境 | `absolum-b5` |

已恢复逐游戏系统驱动。容器分辨率 1280×720，DXVK 1.10.3-async，Direct Rendering 开启。咩咩启示录的临时直渲开关已复原。b5 保留在 GameHub 本地驱动列表，ZIP 留在手机 Download 目录。未推送远程。

## 可操作场景与边界

霓虹深渊的视频页只见分辨率、全屏和垂直同步。原值 960×540，全屏和垂直同步开启。临时改为 1280×720 后重新打开设置确认，进酒吧采样，结束时调回 960×540。没有可选的低画质预设。约 17.8 秒内 GameHub 性能面板的 8 次读数依次为 49、52、54、53、44、46、49、51 FPS，算术平均 49.75 FPS。另一次移动后截图为 38 FPS。抽查角色、灯光、背景与文字未见明显缺图或错色。这是面板离散读数，无法推断持续帧时间、战斗帧率或长时闪烁。

- 霓虹深渊 2 的标题页帧率不纳入实景统计。此前把 b4 标为未测有误，已按 `dist/b4/gamehub.log` 更正。
- 土豆兄弟首次 b5 运行与离屏探针时间重叠，PID 29169 出现销毁后锁定互斥锁错误。单独重跑以 `0x1` 退出，未复现该错误。以单独重跑为主记录。
- 咩咩启示录出现 GStreamer 的 `gst_caps_is_fixed` 断言。直渲开启的日志截段含 11,984 条 960×540 布局校验记录。记录数不代表呈现帧数，暂无法确定黑屏原因。
- 丝之歌 b4 关闭直渲后仍失败，改用 DXVK 2.3.1 时出现 Wine `create_view` 断言。此前还观察到已销毁互斥锁报错。未将此直渲对照结果套用于戴夫。

## 驱动改动和验证

固定 Mesa `5a07217f034b3e50d8c7c7794f97a2df1742613b`，profile `mt6893-g77-v9-jm`，NDK r26d，Android arm64。b4 包含 229 个补丁，补齐 API 29 的 `AHardwareBuffer_lockPlanes` 链接 stub 后构建通过。b5 干净重放 231 个补丁，编译、静态验证、ZIP 解压检查及包内 SO 比对通过。

1. `037-mt6893-page-rounded-gamehub-ahb.patch` 保留设备、格式、用途、单平面、像素和行距校验。允许容量恰好等于有效字节数或只补齐最后一页。土豆兄弟实测有效 64 字节分配 4096 字节，有效 3609600 字节分配 3612672 字节。b5 独立复测对应行距分别为 64 和 5120 字节。提取实际编译源码的容量判断，在主机通过 13 项边界测试，含短分配、非对齐尾部、多出整页及 16 KiB 页模拟。用例保存在本地 dist/b5/size_test.c。
2. `038-g77-jm-export-completed-sync-fd.patch` 在 G77 JM 等待真实完成后导出已信号的 SYNC_FD 值 -1，并在成功等待导入同步文件后清理 waiter。同步等待可能增加延迟。未单独隔离两个补丁的游戏效果，不能将所有启动变化归因于同步导出。
3. `tests/g77/run.sh` 调用 `probe.c` 完成原生 HDR、RGBA8、同步导出、有限 HDR 和有限模式 RGBA8 五次 1280×720 读回。每次 921600 像素零错误，均完成显式资源销毁。同步测例真实提交绘制，验证二进制信号量、栅栏导出和栅栏重置。离屏结果不覆盖 GameHub 呈现。

在 WSL 仓库根目录复测，需明确指定目标设备序列号。

```sh
ANDROID_NDK_ROOT=/root/android-ndk-r26d ADB=adb.exe tests/g77/run.sh "$SERIAL" dist/b5/libvulkan_panfrost.so legacy
(cd dist/b5 && sha256sum -c SHA256SUMS.txt)
```

本地 `dist/b5/` 下有 `patches.log`、`static.txt`、`offscreen.log`、`SHA256SUMS.txt` 和以下制品。手机端 ZIP 校验一致。

| 制品 | SHA-256 |
|---|---|
| `rutabaga-G77-b5.zip` | `6f5f4b49a3c3b62d1619db6681a1ccb26fd7449c94f5d065a8ce25814bb8e814` |
| `libvulkan_panfrost.so` | `e5cf02abde0fa31d58dc976a30513f969c567427175e5312ca303bf07ec5f10b` |

截图与过滤日志只存本地 `dist/library/`，按表中前缀查找。重点文件为 `neon-b5-verify720.jpg`、`neon-b5-bar-hud.png`、`neon-b5-move.jpg`、`neon2-b5-phase3.jpg`、`brotato-b5-solo.log` 及 `brotato-b5-solo.extra.txt`。四款新增 b4 首测日志为 `absolum.log`、`cult.log`、`neon.log`、`brotato.log`，其余三款 b4 记录见 `dist/b4/gamehub.log`。
