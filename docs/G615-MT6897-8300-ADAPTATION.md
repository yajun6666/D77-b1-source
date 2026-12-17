# 天玑 8300（MT6897）PanVK 实测登记

2026-12-16 至 17 日，Redmi K70E（duchamp），Android 16，Mali-G615 MC6，GPU ID `0xb8a31030`，CSF，mali_kbase 1.20。盖世游戏 7.0.0 本地导入，主要对照设置为 1280×720、DXVK 1.10.3-async。具体游戏可能通过 Zink 等其他路径渲染。

**实验版。** 仅通过 `g615-mt6897-8300-csf` 选择，[通用版](D8000-universal.md) 不加载此系列。此前《古墓丽影》和《极品飞车 18》测试期间出现过整机重启。暂停复跑这两个故障场景，保留系统驱动。CPU 等待可能降低吞吐量，也无法保证阻止 GPU 故障或内核崩溃。其他游戏出现异常时，可退出游戏，在该游戏的图形设置中切回系统驱动并完全重启游戏。

## 本轮修复与实测

- **《土豆兄弟》的低内存退出**。旧版使用 Zink，多次被 Android 以 `LOW_MEMORY` 终止。切到 GLES2 仍失败，曾采到 Wine 进程 RSS 8,403,852 KiB。诊断包的一次采样中 Vulkan 设备内存约 2,952 MiB，驱动私有内存约 2.8 MiB。诊断用分配上限未纳入修复。
- **ZinkFix 实测**。恢复游戏默认渲染参数后，日志确认使用 GLES 3.0 → Zink → PanVK，首帧 7.391 秒，启动验证在 178.674 秒通过。启动至第 186 秒共 108 个采样点，Wine 进程 RSS 最高采样值 2,638,288 KiB，菜单约 2,163,400 KiB。两次进入危险 0 第 1 波，正常战败结算，可重新开局。旧版 GLES2 与新版 GLES3 的采样条件不同，不能据此算出精确降幅。
- **同步对象回归**。Linux 主机测试从已应用补丁的 Mesa 源码提取实际等待实现，用管道模拟可轮询的描述符。修复前 9 项失败、描述符净增 135，修复后 0 项失败、净增 0。覆盖重复导入、等待超时后重试、重置、移动、替换、信号、并发等待及无效描述符。该测试不覆盖设备内核。
- **显示回归**。曾黑屏的《哈迪斯》在仅包含同步修复的中间包及 ZinkFix 上均到达主菜单。后者首帧 22.606 秒，启动验证 32.651 秒通过。

- **12 月 17 日后续实测**。最终 ZinkFix 在《空洞骑士：丝之歌》中首帧 19.228 秒，稳定显示语言选择页，约 38–42 FPS，已切换到简体中文。《咩咩启示录》首帧 35.139 秒，标题约 44–49 FPS，启动验证通过。《暗黑地牢 2》首帧 28.383 秒，启动验证通过，90 秒时已进入序章说明页。三款均确认使用最终包和 DXVK 1.10.3-async，完整教程、马车和战斗仍未宣称通过。

## 20 款游戏

12 月 16 日的对照包含 20 款系统启动记录和 18 款 CPU 等待实验包启动记录，含失败。下表 PanVK 一栏默认指该轮 CPU 等待包，另标版本的条目除外。12 月 17 日的 ZinkFix 仅复测了标明该版本的游戏。帧率为画面采样，只有明确标注的内置基准为整段均值。菜单、开场、协议页均不能证明关卡可玩。不同画面或时间点的帧率不可直接比较。

| 游戏 | 状态 | 系统驱动 | PanVK | 结论与待验项 |
| --- | --- | --- | --- | --- |
| 古墓丽影 | 重启风险 | 内置基准均值 53.5 FPS | 实验包曾进入 3D，复测卡住 | ReleaseFence 版出现 GPU 故障后内核崩溃。已切回系统驱动，暂停复跑。 |
| 极品飞车 18 | 重启风险 | VK_ERROR_DEVICE_LOST | 测试时整机重启，包身份未确认 | Mali 队列内存不足，随后围栏超时。暂停复跑。 |
| 土豆兄弟 | 实景通过 | 危险 0 第 1 波，GLES2 复测到菜单 | ZinkFix 到第 1 波，战斗单帧 60 FPS | 旧包低内存退出。新包 GLES3 进入战斗、结算并重新开局，启动仍需约 3 分钟。长局待测。 |
| 泰拉瑞亚 | 运行环境 | Wine Mono 断言 | 实验包同样报错 | Wine Mono 10.4.1 在 gpath.c:115 断言失败，130 秒无首帧。保留原容器，待隔离验证运行库。 |
| 哈迪斯 2 | 安装来源 | 启动器乱码弹窗 | 暂停执行 | 电脑安全软件拦截启动文件，等待可信安装包。 |
| 小小梦魇 增强版 | 兼容设置 | DX11 到达许可协议页 | DX11 到达许可协议页 | 保留 -dx11。未代为同意条款，DX12 路径仍失败。 |
| 暗黑地牢 2 | 实景通过 | 开场文字 51 FPS | ZinkFix 开场文字后进入序章说明页，首帧 28.383 秒，约 52 FPS | 最终包通过启动验证，90 秒截图仍在序章说明页，马车和战斗待测。 |
| 逸剑风云决 | 待实景 | 主菜单 17 FPS | 主菜单 10 FPS | 两次采样时间不同。待验证地图和战斗。 |
| 只狼 | 待实景 | 标题约 13–15 FPS | 标题 13 FPS | 黑屏改善。标题帧率偏低，待验证关卡。 |
| 空洞骑士：丝之歌 | 兼容改善 | 语言选择 | ZinkFix 首帧 19.228 秒，语言页约 38–42 FPS | 越过旧版黑屏并稳定显示语言选择。已切到简体中文，完整流程待测。 |
| 哈迪斯 | 待实景 | 菜单 59 FPS | ZinkFix 菜单 45 FPS | 旧版黑屏，CPU 等待包菜单 48 FPS。新包到 78 秒仍显示菜单，待验证战斗。 |
| 咩咩启示录 | 实景通过 | 标题 59 FPS | ZinkFix 首帧 35.139 秒，标题约 44–49 FPS | 最终包通过启动验证并显示标题，教程和营地仍待测。 |
| 潜水员戴夫 | 待实景 | 加载动画 | 标题与 DLC 提示 | 观察阶段不同，待验证水下场景。 |
| 歧路旅人 0 | 待实景 | 初始设置 59 FPS | 初始设置 46 FPS | 叠加层不同，待测城镇与战斗。 |
| 极品飞车 17 | 待实景 | 标题 60 FPS | 标题后出现 EA 提示 | 未登录账号，待验证驾驶。 |
| 霓虹深渊 | 待实景 | 菜单 60 FPS | 菜单 59–60 FPS | 两边均在酒吧入口，房间与战斗待测。 |
| 杀戮尖塔 2 | 待实景 | 抢先体验提示 59 FPS | 抢先体验提示 60 FPS | HUD 标明 MEGADOT。待测卡牌对战。 |
| 霓虹深渊 2 | 待实景 | 条款提示 57 FPS | 条款提示 57 FPS | 同一提示页，未选择同意。 |
| 刺客信条：叛变 | 待实景 | 开场约 44 FPS | 实验包到主菜单约 34 FPS | 早期修复版开场约 27 FPS。新包菜单与系统开场不能直接比较。 |
| 看门狗 | 待实景 | 标题 59 FPS | 手柄进入主菜单 50 FPS | 两次采样阶段不同。未启动新游戏，城市实景待测。 |

## 补丁范围与验证

1. 在独立 CSF 配置中复用 `jm-v9/040` 的 Android release submit 修复。补丁 000 补齐实例数并按独立 CSF 配置的五个命令池调整回收逻辑。共享 CSF、JM 和通用补丁文件不变。
2. 补丁 001 在 Android MT6897 Kbase 上同步等待图像释放并跳过可选 KCPU 等待路径。补丁 002 处理该构建中 Kbase 导入的 sync_file 副本寿命，超时保留有效负载，中断后按剩余时间继续等待。
3. 补丁 003 针对 Zink 请求单采样纹理时可能触发的多份后备分配，同时隐藏 `VK_EXT_multisampled_render_to_single_sampled` 和对应特性位。要求 Android、架构 11、Kbase、GPU ID 匹配、平台为 `mt6897` 且引擎名为 `mesa zink`。常规 MSAA 保留。共享 GPU ID 的 MT6878 只做了主机条件测试。
4. 在锁定的 Mesa 上分别重放 8300（198）、通用（244）、默认 G615（240）和 MT6893（235）补丁。通用版重放后的源码与 `83f1d30` 一致。8300 和通用版均通过 Android arm64 编译与静态验证。本轮未用其他芯片做真机回归。

### 复现

使用 Linux、NDK r26d、API 29 及仓库的主机生成工具、Android 依赖和 X11 头文件。从补丁库根目录运行，使用全新源码和构建目录。目录名会进入二进制文件中的诊断字符串，比较哈希时保留相同的相对路径。

```sh
set -eu
profile=g615-mt6897-8300-csf
pin=$(python3 -c 'import json; print(json.load(open("sources.lock"))["mesaCommit"])')
root=$(mktemp -d)
export MESA="$root/sync" BDIR="$root/build-sync" DDIR="$root/out-sync"
git clone --no-checkout https://github.com/yajun6666/mesa.git "$MESA"
git -C "$MESA" checkout --detach "$pin"
test "$(git -C "$MESA" rev-parse HEAD)" = "$pin"
export MESA_GIT_SHA1_OVERRIDE="$pin"
sh scripts/apply-patches.sh --profile "$profile" --mesa "$MESA"
python3 scripts/test-mt6897-sync.py "$MESA"
python3 scripts/test-mt6897-msrtss.py "$MESA"
sh scripts/build-android.sh --profile "$profile" --ndk "$ANDROID_NDK_ROOT"
sh scripts/validate-binary.sh --abi android "$DDIR/libvulkan_panfrost.so"
sha256sum "$DDIR/libvulkan_panfrost.so"
python3 scripts/compute-patch-series-id.py --profile "$profile"
```

| 校验对象 | SHA-256 |
| --- | --- |
| 8300 补丁系列（Git LF 文件） | `db6379661b743ceb6af694f17dfa80b6b715f6622fea15d71ac55ef28df62167` |
| 12 月 16 日 CPU 等待对照 ZIP | `eed75122f82c8e48998cb48b4944e418aa917492c4c1167cf1d8e7b1a51f9674` |
| 12 月 17 日 ZinkFix 实测 ZIP | `09992336db8781fc0b9704dffc398d2c049eccb0731fdfcdbe97c42ecaa7630f` |
| ZinkFix 包内驱动与同目录名全量重建产物 | `75b8127cc0085ccd843ea0035f9d9b3c45b56c9a14fa653f9614359a7af4ec03` |

对照时核验启动日志中的游戏程序、驱动包目录哈希和 DXVK 配置。设备日志、截图、诊断包和游戏文件均留在本地。
