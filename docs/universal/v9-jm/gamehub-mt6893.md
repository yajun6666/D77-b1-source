# 天玑 8050 开源 Vulkan 驱动实机登记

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
ANDROID_NDK_ROOT=/root/android-ndk-r26d ADB=adb.exe tests/g77/run.sh "$SERIAL" dist/b5/libvulkan_panfrost.so
(cd dist/b5 && sha256sum -c SHA256SUMS.txt)
```

本地 `dist/b5/` 下有 `patches.log`、`static.txt`、`offscreen.log`、`SHA256SUMS.txt` 和以下制品。手机端 ZIP 校验一致。

| 制品 | SHA-256 |
|---|---|
| `rutabaga-G77-b5.zip` | `6f5f4b49a3c3b62d1619db6681a1ccb26fd7449c94f5d065a8ce25814bb8e814` |
| `libvulkan_panfrost.so` | `e5cf02abde0fa31d58dc976a30513f969c567427175e5312ca303bf07ec5f10b` |

截图与过滤日志只存本地 `dist/library/`，按表中前缀查找。重点文件为 `neon-b5-verify720.jpg`、`neon-b5-bar-hud.png`、`neon-b5-move.jpg`、`neon2-b5-phase3.jpg`、`brotato-b5-solo.log` 及 `brotato-b5-solo.extra.txt`。四款新增 b4 首测日志为 `absolum.log`、`cult.log`、`neon.log`、`brotato.log`，其余三款 b4 记录见 `dist/b4/gamehub.log`。
