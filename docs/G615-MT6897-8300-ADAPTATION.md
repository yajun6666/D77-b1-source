# 天玑 8300（MT6897）PanVK 实测登记

2026-12-16 至 17 日，Redmi K70E（duchamp），Android 16，Mali-G615 MC6，GPU ID `0xb8a31030`，CSF，mali_kbase 1.20。盖世游戏 7.0.0 本地导入，主要对照设置为 1280×720、DXVK 1.10.3-async。具体游戏可能通过 Zink 等其他路径渲染。

**实验版。** 仅通过 `g615-mt6897-8300-csf` 选择，[通用版](D8000-universal.md) 不加载此系列。此前《古墓丽影》和《极品飞车 18》测试期间出现过整机重启。暂停复跑这两个故障场景，保留系统驱动。CPU 等待可能降低吞吐量，也无法保证阻止 GPU 故障或内核崩溃。其他游戏出现异常时，可退出游戏，在该游戏的图形设置中切回系统驱动并完全重启游戏。

## 本轮修复与实测

- **《土豆兄弟》的低内存退出**。旧版使用 Zink，多次被 Android 以 `LOW_MEMORY` 终止。切到 GLES2 仍失败，曾采到 Wine 进程 RSS 8,403,852 KiB。诊断包的一次采样中 Vulkan 设备内存约 2,952 MiB，驱动私有内存约 2.8 MiB。诊断用分配上限未纳入修复。
- **ZinkFix 实测**。恢复游戏默认渲染参数后，日志确认使用 GLES 3.0 → Zink → PanVK，首帧 7.391 秒，启动验证在 178.674 秒通过。启动至第 186 秒共 108 个采样点，Wine 进程 RSS 最高采样值 2,638,288 KiB，菜单约 2,163,400 KiB。两次进入危险 0 第 1 波，正常战败结算，可重新开局。旧版 GLES2 与新版 GLES3 的采样条件不同，不能据此算出精确降幅。
- **同步对象回归**。Linux 主机测试从已应用补丁的 Mesa 源码提取实际等待实现，用管道模拟可轮询的描述符。修复前 9 项失败、描述符净增 135，修复后 0 项失败、净增 0。覆盖重复导入、等待超时后重试、重置、移动、替换、信号、并发等待及无效描述符。该测试不覆盖设备内核。
- **显示回归**。曾黑屏的《哈迪斯》在仅包含同步修复的中间包及 ZinkFix 上均到达主菜单。后者首帧 22.606 秒，启动验证 32.651 秒通过。

- **12 月 17 日后续实测**。最终 ZinkFix 在《空洞骑士：丝之歌》中首帧 19.228 秒，稳定显示语言选择页，约 38–42 FPS，已切换到简体中文。《咩咩启示录》首帧 35.139 秒，标题约 44–49 FPS，启动验证通过。《暗黑地牢 2》首帧 28.383 秒，启动验证通过，90 秒时已进入序章说明页。三款均确认使用最终包和 DXVK 1.10.3-async，这轮仅作启动验证；后续短场景结果见下节。

## 20 款游戏

### 720p 实景验收（12 月 17 日）

- **严格口径：**同一次运行核对 1280×720 和游戏内低画质，进入可操作场景，记录输入响应、贴图表现和实景帧率。菜单、语言页、协议页、开场说明和内置基准都不计入。现有证据严格验收 **3/20**（限定短场景；无总预设、但所有独立画质项均有低档且实测设为低，可按最低画质验收并注明）；确无低画质选项时单列，不冒充开启了低画质。
- **《哈迪斯》实景已测，未计入严格通过。** Redmi K70E，ZinkFix（ZIP SHA-256 与 GameHub 加载目录一致），DXVK 1.10.3-async；运行日志和游戏内显示菜单均为 1280×720。显示及设置页无低画质档。用第 4 个空存档位进入开场关卡，虚拟摇杆可移动、X 可挥剑。约 31 秒内 5 次截图中，GameHub HUD 为 39–42 FPS，DXVK HUD 为 38.9–45.2 FPS，均为离散读数而非全程平均；角色、地砖、雕像和光效未见明显缺失。敌群战斗和长时间稳定性未验收。运行日志、输入序列、画质页和截图保存在本机 `8300-device-evidence`，文件前缀为 `hades-720p-20261217-114330`。

- **《咩咩启示录》通过序章短场景验收。** ZinkFix、DXVK 1.10.3-async、D3D11；盖世日志和游戏内画质页均核对 1280×720，画质预设为低。用空存档位进入序章入口，摇杆前后左右可移动；约 53 秒内 6 个离散 GameHub HUD 读数为 31/29/25/25/26/28 FPS（25–31 FPS，不是连续平均）。角色、石路、植被和火焰未见明显缺失。未覆盖战斗、营地、第二次独立启动或系统驱动同场景。证据前缀 `cult-720p-20261217-124953`。
- **《空洞骑士：丝之歌》通过开场洞窟短场景验收。** ZinkFix、DXVK 1.10.3-async（D3D11）。盖世与游戏视频页均为 1280×720，无总画质预设，粒子特效、柔化程度均设“低”。越过语言确认、标题和开场后从新存档进入洞窟；左右移动、跳跃有画面证据。约 40 秒内 6 个 GameHub HUD 离散读数为 37/38/36/38/35/39 FPS，角色、笼子、植被和地面未见明显缺失；不代表战斗、后续地图或长时稳定。证据前缀 `silksong-720p-20261217-followup`。
- **《暗黑地牢 2》通过序章首战和森林马车短场景验收。** Redmi K70E，沿用最终 ZinkFix、DXVK 1.10.3-async（D3D11）。盖世启动日志和同次运行的游戏画面设置均为 1280×720；进场前把游戏内画质从高调为低（`15-720p-low`）。完整打完首战，确认选目标、施放技能、伤害与胜利结算，领取掉落后返回马车。短路段确认前进和左偏，驶过路障并完成「绝境流民」遭遇；补测右转前已进入下一场战斗，右转响应未证。抽样中人物、敌人、道路、场景物件和技能特效未见明显缺失。GameHub HUD 离散读数：首战 14–19 FPS，已确认行驶的马车样本 6–7 FPS（`62`、`72`–`74`）；不是连续平均，不含菜单和转场。这是短场景兼容性通过，马车帧率低，不代表流畅可玩；未覆盖后续地图和长时稳定性。证据目录 `8300-device-evidence`，前缀 `darkest-720p-20261217-154702-resume`；启动日志 `darkest-720p-20261217-followup-launch.txt`。
- **《土豆兄弟》第 3 波已有实景证据，未计入严格通过。** ZinkFix、GLES3 → Zink → PanVK；启动日志为 1280×720。第 3 波 2 张战斗帧 GameHub HUD 为 63/65 FPS，输入后角色位置发生变化，敌人、地面及弹道有显示。其余同组商店截图不计入。未取得同轮游戏内低画质证据；仅为短时观察。证据前缀 `brotato-720p-20261217-121646`。

12 月 16 日的对照包含 20 款系统启动记录和 18 款 CPU 等待实验包启动记录，含失败。下表 PanVK 一栏默认指该轮 CPU 等待包，另标版本的条目除外。12 月 17 日的 ZinkFix 仅复测了标明该版本的游戏。帧率为画面采样，只有明确标注的内置基准为整段均值。菜单、开场、协议页均不能证明关卡可玩。不同画面或时间点的帧率不可直接比较。

| 游戏 | 状态 | 系统驱动 | PanVK | 结论与待验项 |
| --- | --- | --- | --- | --- |
| 古墓丽影 | 重启风险 | 内置基准均值 53.5 FPS | 实验包曾进入 3D，复测卡住 | ReleaseFence 版出现 GPU 故障后内核崩溃。已切回系统驱动，暂停复跑。 |
| 极品飞车 18 | 重启风险 | VK_ERROR_DEVICE_LOST | 测试时整机重启，包身份未确认 | Mali 队列内存不足，随后围栏超时。暂停复跑。 |
| 土豆兄弟 | 720p 实景，低画质待证 | 危险 0 第 1 波，GLES2 复测到菜单 | ZinkFix 第 3 波，GameHub 63/65 FPS（2 个点） | 旧包低内存退出；新包 GLES3 已进入战斗并确认操控，启动验证仍近 3 分钟。低画质档位、长局待验。 |
| 泰拉瑞亚 | 无首帧根因已定位，本机未复测 | Wine Mono 断言 | 实验包同样报错 | Wine Mono 10.4.1 在 gpath.c:115 的断言只是伴随告警，不是阻塞点。无首帧是因为盖世游戏注入 `SteamGameId=-1`，游戏自带的 Steam 模拟器据此报出错误的 AppId，游戏在成就模块里死等回调。在该游戏的环境变量中加 `SteamOverlayGameId=105600`；2026-12-28 在 MT6878 未安装 .NET/XNA 即进入语言选择页，见[通用版](D8000-universal.md)。MT6897 本机尚未复测。 |
| 哈迪斯 2 | 安装来源 | 启动器乱码弹窗 | 暂停执行 | 电脑安全软件拦截启动文件，等待可信安装包。 |
| 小小梦魇 增强版 | DX12 无首帧 | DX11 到达许可协议页；DX12 在扩展检查退出 | DX11 到达许可协议页；199 无插桩包 DX12 本体卡在 DXGI 交换链 | 独立探针用 app-local DXGI 越过交换链错误，但未正常退出；本体不套用该组合。保留 `-dx11`，未代为同意条款，不计实景。 |
| 暗黑地牢 2 | 720p 低画质短场景通过 | 开场文字 51 FPS，不作实景对照 | ZinkFix 首战 GameHub 14–19 FPS；马车行驶样本 6–7 FPS | 同轮核对游戏内 1280×720／低，首战打完并领取掉落；马车前进和左偏已证，右转待证。仅短场景兼容性通过，不代表流畅。 |
| 逸剑风云决 | 系统驱动规避；ZinkFix 标题黑白块未修；MT6878 启动黑屏已由通用版补丁 009 修复 | 同一开场存档 DXVK HUD 18.0–18.9 FPS（6 个点），角色可控，未见明显缺图 | ZinkFix 同档 GameHub HUD 11–12 FPS（不同轮短测）；标题仍会花屏 | 实际交换链 1280×720；此前游戏视频页仍显示 1920×1080、未找到低预设。帧率来自不同 HUD，不算精确性能对照，本款不计入严格通过。2026-12-28：MT6878 上同为 `0x41` 的启动黑屏由内核日志定位到 kbase 拒绝 tiler heap 分块后无人处理，换用通用版补丁 009 后 11 次启动未再出现，读档后的自由行走场景 DXVK HUD 约 20–21 FPS（离散读数，非验收），见[通用版](D8000-universal.md)。本机 12 月 21 日的黑屏特征相同，尚未在本机用 009 复测；标题黑白块是另一问题。 |
| 只狼 | 已见关卡画面，仍未严格验收 | 历史标题约 13–15 FPS，无同关卡对照 | ReleaseCPUWait-EXP：关卡 GameHub HUD 7/6 FPS（2 个点） | 本轮黑屏后推进至关卡；仅核对 720p 直出，未核对游戏内分辨率、低预设及受控输入。 |
| 空洞骑士：丝之歌 | 720p 低画质首洞窟通过 | 历史语言选择，无同场景数据 | ZinkFix 首洞窟 GameHub 35–39 FPS（6 个点） | 游戏内两项画质均设低；左右移动、跳跃可用，抽样未见明显缺图，战斗及长时待测。 |
| 哈迪斯 | 720p 实景已测 | 菜单 59 FPS | ZinkFix 开场关卡 GameHub 39–42 FPS（5 个点） | 首个可操作关卡确认移动、挥剑和画面，无低画质档；未把菜单与关卡 FPS 直接对比。 |
| 咩咩启示录 | 720p 低画质序章通过 | 标题 59 FPS，不作实景对照 | ZinkFix 序章入口 GameHub 25–31 FPS（6 个点） | 核对游戏内低预设和分辨率，确认摇杆移动；抽样未见明显缺图。战斗及营地待测。 |
| 潜水员戴夫 | 水下序章已测（无低画质档） | 仅有历史加载动画 | ReleaseCPUWait-EXP：水下 30–32 FPS（GameHub HUD） | 已验证摇杆移动和下潜，抽样无明显贴图缺失。同场景无系统驱动对照，不计入严格通过。 |
| 歧路旅人 0 | 开场掉设备，已停测 | 历史初始设置 59 FPS，无同场景对照 | ReleaseCPUWait-EXP：书本旁白期间 CSF fatal、随后掉设备 | 未到城镇或战斗，未测低画质；不复跑故障组合。 |
| 极品飞车 17 | 待实景 | 标题 60 FPS | 标题后出现 EA 提示 | 未登录账号，待验证驾驶。 |
| 霓虹深渊 | 720p 序章首房间，PanVK 样本缺图待排查 | 系统：107–122 FPS（3 点） | ZinkFix：69–72 FPS（4 点） | 两轮黑区相似，PanVK 样本额外缺玩家和中央平台。种子与 D3D11 特性级别未对齐，读数不构成性能对照；未测战斗、无低画质档。 |
| 杀戮尖塔 2 | 720p 首战完成，洗牌画面待排查 | 历史抢先体验提示 59 FPS，无同场景对照 | ReleaseCPUWait-EXP：原生 Vulkan，首战 GameHub HUD 53–58 FPS（8 个点） | MSAA 关闭，出牌及结算有效；洗牌时手牌左缘短暂出现碎线，不计严格通过。 |
| 霓虹深渊 2 | 待实景 | 条款提示 57 FPS | 条款提示 57 FPS | 同一提示页，未选择同意。 |
| 刺客信条：叛变 | 雪地序章掉设备，未验收 | 开场约 44 FPS | 198 ZinkFix 进雪地后掉设备；199 无插桩对照只到片头 | 对照未进入同一可操作存档，不能判定故障是否仍在。 |
| 看门狗 | 待实景 | 标题 59 FPS | 手柄进入主菜单 50 FPS | 两次采样阶段不同。未启动新游戏，城市实景待测。 |

## 《逸剑风云决》黑白块与实景复测（12 月 17 日）

- 固定 Redmi K70E、ZinkFix ZIP、Proton11.0-arm64x、FEX `Fex_20260913`、DXVK `1.10.3-async`。试验启动参数 `-ResX=1280 -ResY=720 -windowed` 已在前两轮的实际 `JH-Win64-Shipping.exe` 进程命令行核对。PanVK 默认轮和 `store` 轮 DXVK 均报实际交换链 `1280x720`。该证据只说明交换链尺寸，不等同游戏内部渲染分辨率或保存设置。
- **结果顺序：** 默认 PanVK 白底黑块 → 仅加 `PANVK_BC_RAW=store`，主菜单恢复 → 显式 `lazy`，进设置再回菜单无异常 → 移除 BC 变量，菜单仍正常 → 单独设 `DXVK_STATE_CACHE=0`，日志不再报读取状态缓存，菜单仍正常。盖世 `environmentKeys` 记录注入键，Android shell 无法直接读取该游戏进程的环境值。各轮不是独立同冷态，后两次正常的缓存启用轮同报 144 个有效状态缓存条目；不认定该开关、DXVK 状态缓存或 BC 已是根因，也不把 `store` 设为默认。
- `store` 轮从新游戏推进到开场马车旁，确认方向输入改变角色位置；约 48 秒内 GameHub HUD 六点为 11/11/11/11/12/11 FPS。人物、马车、地面未见此前的大面积黑白块；不是连续平均，不代表战斗或全部贴图正确。画质页无低预设，未计入严格通过。证据前缀：`wandering-sword-720p-20261217-131315`、`131615`、`132855`、`133500`、`133803`（前缀开头同为 `wandering-sword-720p-20261217-`）。
- 后续用独立缓存路径分别标记 Mesa 磁盘缓存与 DXVK 状态缓存（不删除共享缓存）。先让黑白块重复出现，再跑默认 → `store` → 默认，完整退出重启并固定场景、采样时刻与可比的缓存状态；只有可逆对照才支持专用开关。若场景依旧接近 11 FPS，帧率作为另一个问题做同场景对照。

## 天玑 9000 历史对照的使用边界

- 《逸剑风云决》没有历史专属补丁。先对齐游戏实际交换链 1280×720，固定驱动和 Wine/FEX 后只改变 DXVK 版本，做同场景对照；只有证据指向 BC 纹理更新时，才用准确解码路径和原生复制/读回探针分流。历史 9000 运行的是原画质，不是低预设验收。
- 《古墓丽影》和《极品飞车 18》不以历史画质配置或帧数作为恢复跑测的依据。8300 首发错误分别涉及 GPU 访问故障与队列 OOM，随后才出现相同的围栏超时/内核崩溃。先对照旧故障日志，分开验证提交/释放和资源生命周期，不能把另一设备的修复等同于本机结案。
- 历史《小小梦魇》的 compute 工作组合并属于开灯场景性能修复，不是增强版 D3D12 启动修复；《杀戮尖塔 2》的 Mobile/.NET 调整和解除限帧属于运行时配置，不是 Mesa 提交。

### 《逸剑风云决》：验证 9000 的 DXVK 覆盖配置

对应 9000 工作簿 `适配修复登记!D7:J7`、`测量明细!I40:L40`。原记录是 DXVK 2.3.1-async、1280×720 原画质、卧龙谷短测；没有游戏专属 Mesa 补丁。8300 的盖世本机选择器未找到可选的 2.3.1-async，所以本轮固定 DXVK 1.10.3-async 和 ZinkFix，测试其中可迁移的配置。两次实景均读入本机同一个开场自动存档，不把历史卧龙谷数据当成本机性能基线。

| 同一 8300 开场存档 | DXVK 实际交换链 | GameHub HUD（6 个点） | 观察 |
| --- | --- | --- | --- |
| 无 DXVK 覆盖，盖世帧数限制关闭、AI 插帧关闭 | 1280×720，FIFO | 11/11/11/11/11/11 FPS | 角色可控，抽样未见明显缺图。 |
| `DXVK_CONFIG_FILE` 显式加载 `dxgi.syncInterval = 0` / `dxgi.maxFrameRate = 0`，盖世同设置 | 1280×720，FIFO | 11/11/11/11/12/11 FPS | 同一开场可控，未见此前大面积实景缺图；标题和读档菜单背景曾出现白底黑块。 |

DXVK 日志确认读到两个键，但呈现模式仍为 FIFO，因此不宣称成功解除呈现同步。约 37 秒的两组 HUD 离散样本没有显示明确帧率收益；有覆盖时仍复现黑白块，本方案不作为修复保留。样本并非等温或连续帧时间测量。游戏内低预设仍未获得，本款不计入严格验收。原始日志、输入序列及截图前缀为 `wandering-sword-9000-transfer-`。

### 《逸剑风云决》：同一次运行反复出现的渲染异常

保持 ZinkFix、DXVK 1.10.3-async、Wine/FEX 和实际 1280×720 交换链，分别独立启动。默认轮 6 张标题帧出现 1 张白底黑块，同一次启动里前后帧正常；关闭异步编译后同样复现（日志不再出现 async compiler threads，DXVK 仍报告 144 个状态缓存条目）。单独指定 `PANVK_DEBUG=no_crc`、`PANVK_BC_MODE=exact`（绕过 BC lowmem，不保证逐位精确）及 `PANVK_DEBUG=wsi_no_afbc` 也都拍到了同一类白底黑块；三轮盖世日志证明对应环境键被传入，未用可写入进程环境的诊断层核查 ICD 内部实际选择的 modifier/路径。每个变量均单独使用。截图采样不是连续帧，也不比较异常频率。证据前缀 `wandering-sword-async-`（A1、B-title、C-no-crc、D-bc-exact、E-wsi-no-afbc）。

没有证据将异常归因于 BC 格式、CRC 或输出交换链本身，也没有足够证据保留游戏特判。正常与异常帧交替发生，说明仅凭菜单首帧或一次冷启动不足以判定修复；下一步对比同轮好/坏帧的离屏目标及其最终合成，或测试跨帧渲染目标同步。仍不计入严格通过。

### 《逸剑风云决》：跨帧缓存试验与系统驱动规避

- 固定已上机的 ZinkFix ZIP、DXVK 1.10.3-async、FIFO、1280×720 交换链及 144 个有效 DXVK 状态缓存条目。A 用 `PANVK_DEBUG=startup`，标题样本 02/04/08/10/17 出现黑白块；B 改 `startup,implicit_others_inv`，ICD 日志确认为 `startup|implicit_others_inv`，03 仍出现同类花屏。本轮的 fragment 前 OTHERS invalidate 没有消除故障；B 有盖世侧栏遮挡，不比较异常频率。
- 系统 Mali 44.1.0 对照使用同一 DXVK、FIFO 和 1280×720 交换链。启动约 54–139 秒的 18 张采样先黑场、后出现健康提示及标题；标题可见的采样未见同类黑白块。读同一个开场自动档（恶龙谷、马车旁），恢复虚拟按键后，左右和上下方向均有角色位移。约 46 秒内六个 DXVK HUD 读数为 18.9/18.7/18.5/18.7/18.0/18.7 FPS；人物、马车、地面未见明显缺图。没有测战斗、长时稳定性或实际游戏内低画质；不同轮次的 GameHub HUD 与 DXVK HUD 不作精确帧率对比。
- 系统驱动仅作为当前规避，不代表修好 PanVK。设备已退出到游戏详情并确认恢复系统驱动、DXVK 1.10.3-async；自定义环境变量仅保留 `WINEDLLOVERRIDES=xinput1_3=b`，启动参数未动。运行参数和抽样原图留本地，前缀 `wandering-sword-fix-inv-`、`wandering-sword-fix-system-scene-`；关键裁剪 `wandering-sword-fix-title-ab-key-crop.jpg`（B 与系统驱动）。

### 与天玑 7400（MT6878）的共享边界

- 可以共享 v11 CSF 上与平台无关、已用回归测试证明的问题修复和探针，如描述符、着色器、BC 读回，以及同 API 下的单游戏验证方法。`002-sync-file-lifetime` 是适合单独评审的通用候选；先在各自补丁栈重放，核对导入/等待/超时/FD 生命周期，然后各自实机回归。它目前仅随 8300 独立 profile 进入该构建。
- 不能依据共同 GPU ID 放宽 SoC 条件或互刷包。8300 `001` 的 release CPU wait、`003` 的 Zink MSRTSS 限制都是本机路径；7400 `PANVK_MT6878_WINE_WSI` 是 Android Kbase + 指定 board + DXVK 2.7.1 的呈现兼容路径，不是《逸剑风云决》在 8300 / DXVK 1.10.3-async 的修复。先保持独立 opt-in，需要时用同 API、同 DXVK 做双设备复现后再泛化。
- [通用分支记录](D8000-universal.md)显示，MT6878 上《逸剑风云决》首轮菜单背景也曾显示不完整，第二轮正常。现象与 MT6897 一样需要独立冷/热缓存复现；两边 API 栈版本和具体场景不同，暂未建立共同根因，也没有 MT6878 实景验收数据可互认。2026-12-28：MT6878 的启动黑屏已有内核日志证据，并由通用版补丁 009 修复，读档后的自由行走场景约 20 FPS（离散读数，不作验收口径）；标题黑白块是另一问题，未因此结案。

## 12 月 21 日补测：可操作场景

### 《潜水员戴夫》水下序章

- Redmi K70E（`duchamp/mt6897`）上的 `DaveTheDiver.exe`。运行日志核对 ReleaseCPUWait-EXP（加载目录哈希 `eed75122f82c8e48998cb48b4944e418aa917492c4c1167cf1d8e7b1a51f9674`）、DXVK `1.10.3-async`、VKD3D `3.0.1`，画面 HUD 核对 D3D11 `FL11_1`、Mesa `26.2.99`。首帧 16.770 秒，启动验证 27.798 秒通过。GameHub 直出与游戏设置均为 1280×720；游戏图形页只有分辨率和显示模式，未提供低画质档。
- 确认可见读取槽为空后开启序章，未覆盖原有存档。在船上移动并按 X 入水，进入可控制的潜水教程。`30`–`34` 约 24 秒内，剔除两张剧情对话帧，三张操作画面的 GameHub HUD 读数依次为 30/32/31 FPS，DXVK HUD 为 28.4/31.4/31.2 FPS，均为离散读数而非平均。摇杆输入后横向位置和深度变化（8.3 → 10.1 → 9.8 米），珊瑚、鱼群、潜水员、岩壁与光照抽样未见明显缺失。
- 未验收捕获、后续地图或长时稳定性。未切系统驱动，本轮没有同场景对照，不能与历史加载动画比较性能。通过 GameHub 退出确认返回详情，核对游戏进程退出、boot ID 不变；未改驱动选择、未删除游戏或存档。证据留在本机 `dave-the-diver-scene-20261221`。未定位到需修改驱动的故障，不计入严格通过（3/20）。

### 《杀戮尖塔 2》首战与洗牌画面

- `SlayTheSpire2.exe --rendering-driver vulkan`（游戏 `v0.114.0`），GameHub 1280×720 直出，ReleaseCPUWait-EXP（ZIP 与加载目录哈希均匹配下表）。日志确认 MegaDot/Godot 原生 Vulkan `1.4.363`、Forward+；DXVK `1.10.3-async` 与 VKD3D `2.12` 是容器配置，不是此场景的渲染路径。首帧 14.400 秒，65.180 秒通过启动验证；收尾重启仅检查设置，首帧 13.673 秒，64.773 秒通过启动验证。使用 Profile 2，把视频页唯一独立画质项 MSAA 关闭。GameHub 虚拟 Y 键挡住教学箭头，临时关闭虚拟按键后可翻页，不作为驱动故障。
- 第 2 回合 `Defend` 后能量 `3/3 → 2/3`、获得 5 格挡；`Strike` 后能量 `2/3 → 1/3`、敌方 HP `26/43 → 17/43`。结束回合后能量回到 `3/3`，第 4 回合胜利并进入 `Loot!`（玩家 HP `74/80`）。8 张战斗画面的 GameHub HUD 读数为 53/54/55/58/55/55/53/54 FPS，非平均值，不含奖励或教学画面。
- 洗牌时 `37-turn3.jpg` 的手牌左缘出现短暂横向碎线，手牌就位后 `38-turn3-hand-settled.jpg` 未再见该现象。缺系统驱动同场景对照和长时采样，不能判定是游戏动画还是渲染异常，不计入严格通过。下一步用隔离档对照同一洗牌事件，保持游戏版本、原生 Vulkan、720p 和 MSAA 设置一致。
- Profile 2 后续战斗保存退出，切回原中文存档 1，恢复 MSAA `2x` 和虚拟按键开启，未删除存档；VSync 自适应及 60 FPS 上限未改。最终返回游戏详情，两个游戏 PID 均已退出、boot ID 未变。应用日志记录两次 `normalExit=true`；观测窗口的归档筛检未列出掉设备、GPU fatal、reset、tiler OOM 或 subqueue timeout 命中。证据目录 `slay-the-spire-2-scene-20261221`，运行身份以 `05-log_pcengine_2026_12_21_1.txt` 为准，输入见 `29-combat-input.txt` 和截图，清场及故障检查见 `67-final-exit`、`68-runtime-and-fault-check.txt`。
- **系统 ICD 对照未开始。** 复查该游戏的 GameHub GPU 驱动选择器：在线页只显示 `rutabaga-26.12.12-mali-gen1`；从本地页列表顶部滚到底，所见均为已导入的 PanVK 包，没有可选的「系统驱动」。关闭选择器后回读原 `ReleaseCPUWait-EXP`、DXVK `1.10.3-async`、VKD3D `2.12`，返回详情，boot ID 未变。没有启动游戏、切换存档、删除驱动包或应用推荐方案；这次不算系统 ICD 实测。证据目录 `slay-the-spire-2-system-20261221`，`03–06` 为列表，`07–08` 为回读和关页。

### 《只狼》首次补录关卡画面

- Redmi K70E（`duchamp/mt6897`），`sekiro.exe`。GameHub 日志为 1280×720 直出、ReleaseCPUWait-EXP（加载目录哈希 `eed75122f82c8e48998cb48b4944e418aa917492c4c1167cf1d8e7b1a51f9674`）、DXVK `1.10.3-async`、VKD3D `3.0.1`、Proton `proton11.0-arm64x-7-12.16.1` 和 FEX `20260913`；画面 HUD 为 D3D11 `FL11_0`、Mesa `26.2.99`。首帧 12.045 秒，启动验证 22.067 秒通过，但均早于关卡。
- 单次启动中，白帧和低帧率黑画面后出现厂标、标题确认存档、加载提示，随后渲染出可见关卡。`13`、`14` 两张实景中，角色、石壁、地面和植被均有显示，未见大面积缺图；GameHub HUD 分别为 7、6 FPS，非平均值。标题、加载帧及历史系统驱动标题数据不能与这两张关卡帧作性能对照。
- `13`、`14` 采样期间未发输入，但观察到摇杆偏移和角色位置变化，输入来源不明。同一进程（Wine PID `3846`）后续回读游戏内为全屏、1280×720、低预设、自动绘图调整开启，详细图形选项为低或关闭，未改变设置。原地右转及回转时，建筑相对角色的位移确认镜头响应；角色、建筑、石壁、地面和植被未见大面积缺图。`29`–`31` 的 GameHub HUD 为 8/6/7 FPS、DXVK HUD 为 9/7/7 FPS，均为离散读数；未测试可控移动和战斗。
- 设备本地时间 17:36:28–17:41 及 17:47:45–17:51:33 的可见应用与系统日志中，未筛到 GPU/CSF fatal、GPU reset、tiler OOM、掉设备或 subqueue timeout。中段 `main` 缓冲存在覆盖缺口，空的 kernel 缓冲也不是内核全量证明，不能据此宣称整轮稳定。
- 17:55:32 回读 boot ID 未变。游戏明确提示返回标题会保存游戏进度，选「否」后截图确认回到暂停菜单；没有走保存退出路径，没有强杀，也没有切换驱动。未验证正常退出或自动保存行为。
- 本机证据目录 `sekiro-scene-20261221`：`05` 加载身份、`09`–`14` 标题至关卡、`16`–`19` 与 `28` 故障筛检和进程回读、`25`–`27` 原始画质、`29`–`31` 镜头、`34` 与 `36`–`37` 退出提示和取消回读。下一步需隔离档、固定场景和机位、画质、FL11_0 及翻译层，只换 ICD 并回读实际加载身份，再对照帧时间并验证移动和战斗。本轮不计入严格通过（仍为 **3/20**），也不足以把低帧率归因到驱动。

## 12 月 21 日复测：仍未解决的故障

本轮没有新增驱动补丁，也未新增严格实景通过项（仍为 **3/20**）。198 补丁 ZinkFix 的复现结果不外推到 199 补丁构建。

| 游戏 | MT6897 复测结果 | 结论与下一步 |
| --- | --- | --- |
| 小小梦魇 增强版 | 1280×720 直出，临时清除 `-dx11`，DXVK `1.10.3-async`、VKD3D-Proton `3.0.1`。系统 ICD 在检查 `VK_EXT_vertex_attribute_divisor` 时失败；199 无插桩 PanVK 越过该门槛，但出现 `CreateSwapChainForHwnd: Unsupported device type`，约 88.1 秒 `RuntimeFailed`，0 首帧。 | VKD3D 日志记录 D3D12 队列拒绝旧私有接口 IID，但没有栈把该失败与交换链错误相连，见下节实际加载路径；DLL 版本仍未核实。待取得 Atlas 同轮实际加载路径、模块哈希和该进程的 Vulkan surface／交换链结果后再定位；当前前缀清单不能替代本体取证，现无依据改 PanVK。临时 199 对照驱动和对应手机 ZIP 已在对照结束后清理；回读确认原 CPUWait、DXVK、VKD3D、`-dx11` 和环境项保留。 |
| 暗黑地牢 2 | 同一「罪状」战斗存档，同为 720p 直出，未施放技能。198 ZinkFix 默认 FL11_1 为 19–21 FPS（6 点），强制并由 HUD 确认 FL11_0 后为 19–20 FPS（7 点）；系统 FL11_0 为 32 FPS（1 点）。以上为同类 GameHub HUD 离散读数，不是均值。 | 拉齐 D3D11 特性级别没有消除采样差距，不能据此确定 PanVK 根因或外推至马车、长时或 199。连续系统 / 199 对照见下节；仍需以同特性级别区分帧率差，再分离主机等待和 GPU 工作。已退出，删除临时 `DXVK_CONFIG_FILE` 和配置文件，核对原设置。 |
| 刺客信条：叛变 | 198 ZinkFix，720p 直出，8.744 秒首帧、18.786 秒通过启动验证。雪地序章一次摇杆输入后先报 `CSF group 0 tiler heap OOM notification`，随后 fence 返回 `VK_ERROR_DEVICE_LOST`，最后由 Mesa 用户态报告子队列超时。 | 未验证游戏内低画质，未通过实景；未知堆占用和分配失败原因，不盲调容量。已恢复原 CPUWait 驱动。199 的片头对照未达到触发场景，结果见下文；004 不是此 GPU tiler heap OOM 的修复。2026-12-28：通用版新增补丁 009，针对 kbase 拒绝 tiler heap 分块后无人处理的路径（仅 `d8000-universal`，v11 默认开启）；本机该场景未用它复测。 |
| 逸剑风云决 | 同配置无插桩对照与 V2 探针均复现标题黑白块。V3 对照匹配了直出游戏进程导入的 AHB 与可见 `GameScope direct` 层缓冲；关闭直出后可见层改为 `SurfaceView(BLAST)`，其缓冲 ID 不在该进程探针记录中。V3 两组均未复现黑白块。 | 只证实可见路径变化，未建立与花屏的因果关系，不能把关闭直出当作修复，也不能排除离屏布局或同步。已恢复系统驱动、原直出状态和环境变量，清理临时驱动及其下载 ZIP。 |

《泰拉瑞亚》不再按 Wine Mono 待验项处理，改为在本机按[通用版](D8000-universal.md)的 `SteamOverlayGameId` 方案复测。保留《古墓丽影》《极品飞车 18》的整机重启风险暂停项，不用现行包复跑重启场景。《土豆兄弟》保留第 3 波操控证据，不把视觉选项当作低画质预设。原始证据分别留在本机 `little-nightmares-ee-dx12-20261221`、`darkest-system-panvk-ab-20261221`、`rogue-zinkfix-20261221`、`wandering-sword-wsi-ab-20261221` 和 `wsi-path-probe-v3-20261221`。

**标题坏帧取证边界：** V2 的坏图 `23` 和外观正常的图 `24` 是离散截图；12 条 720p、LINEAR、单 plane 的 AHB 布局事件未关联坏帧的提交或缓冲。V3 直出时，SurfaceFlinger 的 `GameScope direct` 可见缓冲 `87638807674892`（帧 `496`）与游戏进程的 AHB 导入记录吻合；非直出的可见缓冲 `48219597844555` 未命中采集到的游戏进程导入记录。V3 没捕获同类坏帧，且 SurfaceFlinger 状态与截图不是原子采样。下一次需在同一坏帧记录合成实际读取的离屏写入代次、对应合成提交和输出、SurfaceFlinger 层及帧号，并同时取得合成输入与输出的像素证据。仅匹配缓冲 ID 不能判定坏像素起于离屏渲染、最终合成还是呈现交接，不据此加游戏特判。

### 《逸剑风云决》199 补丁对照：到达标题前掉设备（12 月 21 日）

- 计划按 PanVK（A1）→ 系统驱动（B）→ 同一 PanVK（A2）顺序对照，只跑了 A1。Redmi K70E（`duchamp/mt6897`）用表中 199 补丁无插桩包，启动配置和本体进程映射均核对到该 ZIP 的安装路径；同时核对该路径下 `.so` 的哈希。本体加载 `d3d11.dll` 和 `dxgi.dll`。启动记录为 1280×720、`mode=Direct`、`directPresentation=true`，Proton `11.0-arm64x-7-12.16.1`、FEX `20260913`、DXVK `1.10.3-async`、VKD3D-Proton `3.0.1`；进程中的 `WINEDLLOVERRIDES` 为 `xinput1_3=b`。
- GameScope 报转换 `44 -> 37 (1280x720)`，GameHub 在启动后 23.593 秒记录 `first_present`，但这不能证明本体交换链已经显示游戏画面。共采 15 帧：前 8 帧为启动画面，29.078–49.062 秒的后 7 帧只见黑底、HUD 和触控层；均未到达可识别的标题菜单。**本次启动黑屏和历史标题黑白块分开登记。**
- 同一游戏 PID 内，14:58:56.320 和 .380 分别记录 draw arena 64 MiB 和 tessellation arena 96 MiB committed；14:58:56.390 另一线程记录 `CSF group 0 CSI 0 fatal error: status 0x00000041 (exception 0x41)`、`sideband 0`。随后 DXVK 在 14:58:57.305（围栏同步）和 .317（命令提交）报 `VK_ERROR_DEVICE_LOST`，新写入的本体 D3D11 日志也有掉设备证据。按保护规则停止，未跑 B、A2；内核日志无读取权限，没有故障指令位置或与之对应的提交序号、子队列映射。
- `csf-v11/205` 的 `committed` 日志来自 CPU 侧 arena 分配和初始化，不证明相应 draw 已提交或执行。`096` 和 `120` 的历史故障虽有同类异常码，但本次未定位到其触发路径。现有证据不足以归因给 tessellation、tiler heap OOM 或 WSI；不改共享源码、默认特性或堆容量。下节的四控制点离屏基线已通过，并未复现故障。要定位本体故障，仍缺故障提交序号与 group/CSI 的映射，以及能独立验证的最小着色器与提交序列。全量 `PANVK_DEBUG=trace` 会同步化提交，不能把开 trace 后不复现当作反证。标题坏帧仍需单独对齐同一坏帧的生产者与实际可见 AHB。2026-12-28 补充：MT6878 上同款游戏出现同样的 `Group 0 CSG 0 CSI: 0`／`0x41`，这次读到内核日志，确认是 kbase 拒绝 tiler heap 分块后无人处理（[通用版](D8000-universal.md)补丁 009）；该结论来自 MT6878，本机这条记录未复测。
- 通过 GameHub 正常退出并确认本体 PID 清空，回读系统驱动、原 DXVK/VKD3D 和 `WINEDLLOVERRIDES=xinput1_3=b`。本轮未切换直出；清场后未从 UI 回读该开关。只删除本轮的 `PanVK-8300-WSI-control-161dcf7` 导入项及哈希匹配的下载 ZIP，回查导入目录和 ZIP 均不存在、boot ID 未变。原始日志和截图保留在本机 `wandering-sword-199-mali-aba-20261221/a1`，不入库。没有新增严格实景通过项。

### 《逸剑风云决》199 补丁对照：四控制点离屏基线（12 月 21 日）

- 同一台 `duchamp/mt6897`、同一 boot，用与 A1 哈希一致的 199 无插桩 `.so`，在 `adb shell` 独立临时目录直接加载 ICD。探针只跑仓库 `tests/dxvk/vulkan/tessellation` 的 `quad_equal_l4`：64×64 离屏、单个四控制点 patch，与参考三角形绘制逐像素比对。原始 harness、用例和 SPIR-V 头文件均按 `7fff532` 的 Git blob 核对；以 Android NDK r26d 编译为 AArch64 PIE，推送后二次核对可执行文件及 ICD 的 SHA-256。
- 15:07:16.872～15:07:17.053 单次运行：`Mali-G615 MC6`、`ref_px=1536 px=1536 mismatch=0 PASS`、`TESSELLATION_SMOKE_FAILS=0`，进程退出码 0，该窗口筛选的 logcat 无掉设备。探针直接走裸 Vulkan，不用 GameHub、Wine、DXVK、交换链或游戏的着色器与提交序列；shell 无法读取若干 `vendor.mesa.panvk.kbase.*` 可选属性，shader cache 因不可写而禁用，不能视为 A1 的同运行环境。结果只说明该四控制点基线工作，不能排除游戏特有的 tessellation、渲染同步或 WSI 问题，不恢复 A/B/A，不计实景通过。
- 未启动本体或导入驱动。只删除本次暂存的程序和 ICD，回查临时目录不存在、boot ID 未变。构建校验、原始输出和清场记录留在本机 `wandering-sword-199-mali-aba-20261221/offscreen-probe`，不入库。

### 《小小梦魇：增强版》DXGI 模块复核（12 月 21 日）

- 仍用 199 补丁无插桩 PanVK、720p 直出和同一 DXVK/VKD3D 配置，临时移除 `-dx11` 并只添加 DLL/进程日志。本体 `Atlas-Win64-Shipping.exe`（Wine PID `00f8`）实际从 `C:\windows\system32` 加载 native `dxgi.dll`、`d3d12.dll`、`d3d12core.dll`；不是外层启动器的模块。该次新写入的 `Atlas-Win64-Shipping_dxgi.log` 复现 `CreateSwapChainForHwnd: Unsupported device type`，但没有实现版本头。约 87.6 秒后 GameHub 记录 `RuntimeFailed`，没有首帧和帧采样。
- `native` 只表示 Wine 模块类型，不能确认实际二进制的厂商、版本或与 VKD3D 的接口兼容性。该报错也不能单独识别版本。`dxvk-async-1.10.3.tzst` 的 SHA-256 是组件归档哈希，不能替代前缀中 DLL 的文件哈希。旧 IID `53cb4ff0-…` 与 DXVK 1.10.3 的 `IWineDXGISwapChainFactory` 对应；[VKD3D-Proton 3.0.1 文档](https://github.com/HansKristian-Work/vkd3d-proton/blob/v3.0.1/README.md#L139-L143) 说明共享 DXGI 依赖 DXVK 2.1 或以上。已找到可校核的本地 x64 3.2.1-async 对照件，但仅有 Windows x64 / D3D11 的测试记录，无本容器的 D3D12 交换链证据。缺少 Atlas 同轮实际加载路径与对应模块哈希的关联，以及可归属给该进程的 Vulkan surface／交换链调用和返回值。在找到可回滚的同轮采集方式前保留该项阻塞，不替换本体 DLL。
- 复核区分 10:04 首轮与 13:03 模块补抓轮：首轮原始 logcat 中的 `1280×720` 五图像交换链属于 YServer，不是 Atlas；补抓轮才有本体 DLL 的 Wine 加载路径与基址。两轮都没有留存与当次 Atlas 进程绑定的三 DLL SHA-256，也没有可归属给 Atlas 的 Vulkan surface／交换链调用与返回值。不能用组件归档哈希或下节独立探针的默认 DXGI 哈希补齐；也不能因没有记录就判定 Atlas 未调用 Vulkan WSI。现阶段保留 DXGI／VKD3D 接口兼容性为优先排查项，不将本体故障归因给 MT6897 或共享 WSI。此复核未重启游戏或更改运行配置。

- **15:29 当前前缀清单（不是 Atlas 加载清单）。** 从该游戏的「容器 → 运行程序」启动只读 x64 清单工具，GameHub 日志确认与 13:03 本体同为容器 `10561`，本轮启动的是探针，不是游戏。工具读取 `C:\windows\system32` 下三份文件后正常退出：`dxgi.dll`（`70da39962f98e686d8caaeee3b160a32d51d0efc7b2ad21ac2ad195a3462f189`）、`d3d12.dll`（`aed51497c0efa76c9ffc30386ff0957197824cd4734ce64b4e962d3551fba43c`）、`d3d12core.dll`（`68b8bc7b32f9b1b1b0526e9e2e769731dd8da9af0f2b40f76012385b9d5721df`）。三份 SHA-256 均与下节 A 组独立交换链探针的已加载模块一致。这验证了当前前缀与 A 组的文件内容一致，但不能追补 13:03 Atlas 的模块哈希，也没有采集 Atlas 的 Vulkan 调用。未替换 DLL、未启动本体；手机专用目录中的 EXE 和报告均校验哈希后清理，原 `-dx11`、CPUWait、DXVK `1.10.3-async`、VKD3D `3.0.1` 已回读，boot ID 未变。报告和当次日志留本机 `little-nightmares-ee-dx12-20261221/prefix-dll-inventory`。

### 《小小梦魇：增强版》DX12 独立交换链探针对照（12 月 21 日）

在同一独立 GameHub 测试条目运行 x64 D3D12 探针，不是本体 `Atlas-Win64-Shipping.exe`。三轮均 1280×720 直出、199 补丁无插桩 PanVK（下表 ZIP SHA-256）、Proton `proton11.0-arm64x-7-12.16.1`、FEX `20260913`、DXVK 组件 `1.10.3-async` 和 VKD3D-Proton `3.0.1`。三轮实际加载的 `d3d12.dll` 哈希一致；B、C 未到报告 `d3d12core.dll` 哈希的阶段，未核同该文件。D3D12 FL11_0 设备和 DIRECT 队列均创建成功；旧私有 IID 三轮均 `0x80004002`，新 `IDXGIVkSwapChainFactory` 均返回 `0`。

| 对照 | 实际加载及运行结果 |
| --- | --- |
| A：默认 DXGI | `C:\windows\system32\dxgi.dll`（SHA-256 `70da39962f98e686d8caaeee3b160a32d51d0efc7b2ad21ac2ad195a3462f189`）。`CreateSwapChainForHwnd` 返回 `0x887a0004` / `Unsupported device type`，无首帧，探针 `result=7`。 |
| B：仅加入 app-local DXGI | 确认探针加载 EXE 同目录的 x64 DXVK `3.2.1-async` 的 `dxgi.dll`（SHA-256 `6a4651569fb37310da581eb4bd75343043aee20c3a48818ba5847d7660b836a3`）。交换链、`Present`、`Signal`、`SetEventOnCompletion` 返回 `0`，GameHub 捕获一个可见样本；随后 Wine 的 `vkWaitForPresentKHR` thunk 断言，`RuntimeFailed`，未获得 fence 等待结果。 |
| C：B + `VKD3D_DISABLE_EXTENSIONS=VK_KHR_present_wait` | 同一探针及 app-local DXGI，设置回读确认值，启动记录含变量名。本轮有首帧，fence 等待和 `GetDeviceRemovedReason` 返回 `0`，采样中未见 B 的断言；但约 27 秒人工退出前，探针仍未打印 `result=0`，没有正常收尾证据。 |

A/B 说明更换 DXGI 就能让独立探针越过第一处失败，与 [VKD3D-Proton 3.0.1 的共享 DXGI 要求](https://github.com/HansKristian-Work/vkd3d-proton/blob/v3.0.1/README.md#L139-L143) 相符；未证明本体加载的 DXGI 与 A 同哈希。C 只说明运行推进到 fence 成功，未记录扩展实际启用列表、阻塞线程或 Vulkan 调用返回值，不能认定 Wine 或 PanVK 根因，也不是可发布的本体修复。手机测试条目与已校验归属的 EXE、DLL、报告已移除，游戏库 `21 → 20`，原条目保留，boot ID 未变。本体保持 `-dx11`；无驱动源码改动，不增加实景通过数。原始记录留本机 `little-nightmares-ee-dx12-20261221/swapchain-probe`。

#### 收尾探针 v2：B1 → C → B2

在独立条目 `M97Tear3c9206` 再做一次可逆对照，不启动游戏本体。固定 720p 直出、同一 199 补丁无插桩包（ZIP SHA-256 `33013e6ebeef8694bd1b0232bd92e890edd13d0113b89674a4fe5902b1b7451b`）、Proton/FEX 及 DXVK/VKD3D 组件。三轮核对相同 EXE、同路径且同 SHA-256 的 app-local x64 DXVK `3.2.1-async` `dxgi.dll`，以及前缀 `system32` 中的 `d3d12.dll` 和 `d3d12core.dll`。C 设置值和 B2 撤销均经重新打开设置回读，启动记录分别有、无该环境变量。

| 轮次 | 首帧 | 采样结果 |
| --- | ---: | --- |
| B1：无该变量 | 7.325 s | 交换链、`Present`、队列 signal、fence 等待和 `GetDeviceRemovedReason` 均成功；报告停在 `close fence event begin`。Wine 在 `loader_thunks.c:7297` 断言 `!status && "vkWaitForPresentKHR"`，GameHub 记录 `RuntimeFailed`。 |
| C：仅加 `VKD3D_DISABLE_EXTENSIONS=VK_KHR_present_wait` | 4.034 s | 本轮采样未见同一断言。`CloseHandle` 成功，其后数个资源释放成功，`swap3` 释放返回剩余引用 1；报告最后为 `release swap begin`，45 秒采样仍无该调用返回或 `result=0`，随后人工退出。 |
| B2：撤掉该变量 | 4.119 s | 与 B1 相同的成功调用、末条探针日志、Wine 断言和 `RuntimeFailed`。 |

同一 v2 探针源码在 Windows WARP 上返回 `result=0`、进程退出码 0，但 WARP 不是同 Vulkan 后端的对照。B1/C/B2 证明该配置变化在本次独立探针中可逆地改变了表现，不能排除异步线程报错、不能从报告末行判定 `CloseHandle` 或交换链销毁根因，也未得到 C 正常收尾。`wineserver` 仍在及 WineActivity 前台均不能证明探针 EXE 仍存活。

该构建同时启用 Android 和 X11 WSI；首帧并不能识别实际交换链后端，Wine thunk 的 `status` 也不是 ICD 的 `VkResult`。下一步须在同进程、线程与调用序号下记录实际后端、启用的扩展/特性、交换链及 present ID、超时参数、PE→Unix→ICD 的返回值和停滞线程，优先用同后端裸 Vulkan 探针交叉核对。在此之前不屏蔽整个 profile 的扩展，不改共享 WSI 或芯片判断。该对照不算游戏实景，也不是增强版本体修复。原始记录在 `little-nightmares-ee-dx12-20261221/swapchain-probe/teardown-v2`。

清场：仅移除 `M97Tear3c9206`，游戏库 `21 → 20`，本体条目保留且回读为 `-dx11`、`ReleaseCPUWait-EXP`、DXVK `1.10.3-async`、VKD3D `3.0.1`。通过同名确认框移除临时 `PanVK-8300-WSI-control-161dcf7`，保留其他驱动；仅清理哈希匹配的测试 EXE、DXGI、B2 报告和下载 ZIP，B2 原始报告已归档，boot ID 未变。未改驱动源码，不新增严格实景通过项（仍为 3/20）。

### 《暗黑地牢 2》同场景连续呈现基线（12 月 21 日）

- Redmi K70E、199 补丁无插桩 PanVK（下表 SHA-256）、1280×720 直出、DXVK `1.10.3-async`、FL11_1。同一「罪状」战斗，Dismas 待命；未施放技能，未修改存档或画质。
- 连续读取 `GameScope direct#5609` 的 SurfaceFlinger 帧环，26 次快照之间记录可重叠且持续推进。去重后记录到 497 个新增呈现时间戳，覆盖 25.095 秒，约 **19.77 次呈现/秒**；呈现间隔中位数 49.80 ms、P95 66.63 ms、最大 107.96 ms。随后在同一存档、同为 720p 直出的 Mali 44.1.0 系统 ICD（FL11_0）复测。`GameScope direct#6118` 的 26 次快照无断档：800 个新增时间戳，覆盖 24.979 秒，约 **31.99 次呈现/秒**；中位数 33.18 ms、P95 41.53 ms、最大 58.15 ms。采样前后有限 logcat 尾段未匹配严重故障，不代表完整运行日志。
- 这两组是图层呈现节奏，不是 GPU 时间；特性级别和热状态未严格对齐，不是驱动单变量实验，也未覆盖马车。同特性级别复测见下节。系统对照退出后恢复原 ZinkFix、DXVK 和 VKD3D，离开设置后重开回读确认；boot ID 未变化。
- 后续在本地驱动列表核对到两个同名的 DD2 队列计时探针条目，ZIP 的 `meta.json` 与 SO 相同，手机 Download 未发现对应两个精确文件名。探针仅量测主机发布、观察和等待，不是 GPU 计时，也不覆盖共享 X11 WSI 工作线程的 fence 等待；不能凭缺少探针日志排除该路径。原始帧环、启动配置和截图留在本机 `dd2-queue-timing-20261221`。

### 《暗黑地牢 2》同特性级别呈现对照（12 月 21 日）

固定同一「继续罪状」战斗存档，Dismas 待命、敌方一大两小；不施放技能，不更改画质。两轮均为 1280×720 直出、Proton `proton11.0-arm64x-7-12.16.1`、FEX `20260913`、DXVK `1.10.3-async`、VKD3D `3.0.1`；同一个临时 `DXVK_CONFIG_FILE` 设 `d3d11.maxFeatureLevel = 11_0`，HUD 分别核对为 `D3D11 FL11_0`。199 为下表所列无插桩诊断对照 ZIP。

| ICD（按运行顺序） | 新增呈现时间戳 / 覆盖秒数 | 次呈现/秒 | 中位 / P95 / 最大间隔 | 电池温度 |
| --- | --- | --- | --- | --- |
| 系统 Mali 44.1.0 | 811 / 24.9622 | 32.449 | 33.173 / 41.522 / 58.130 ms | 30.1 → 30.4 °C |
| PanVK 26.2.99（199） | 495 / 24.9125 | 19.829 | 49.800 / 74.617 / 99.569 ms | 30.4 → 30.8 °C |

SurfaceFlinger `GameScope direct` 每轮各取 26 次帧环快照，记录持续推进、相邻快照重叠。采样前后有限 logcat 尾段未匹配设备丢失、tiler heap OOM 或 GPU reset；两轮正常退出，boot ID 未变。拉齐特性级别后差距仍在：此场景不能用 FL11_1 对 FL11_0 解释，但图层呈现不是 GPU 工作时间，顺序、缓存、热状态也未完全控制；尚不能定位同步或渲染源码根因。不更改驱动同步语义，不新增严格验收通过。退出后移除仅本次添加的环境键和对应校验通过的配置文件，重开设置确认原 ZinkFix、DXVK、VKD3D 和原环境项均保留。原始数据留在 `dd2-queue-timing-20261221/fl11-{system,panvk}-*`。

### 《暗黑地牢 2》队列计时探针复测（12 月 21 日）

- 同一「继续罪状」待命战斗，采样前后均为 Dismas 待操作，没有施放技能，720p 直出，DXVK `1.10.3-async`，HUD 为 FL11_1。核对探针包目录 SHA-256 `6831dbfdc10fc2abbd4db5bc7a935324ec08364fe76639089c4c3503d2b17a7c`、SO SHA-256 `cbe44531f2284c35fe7e3cedb2efb2f8e79541791f6ee3b3c70f1dc5fb53bf13`。通过 `/proc/<pid>/cmdline` 确认是 `Darkest Dungeon II.exe` 实际输出探针，而非启动器或其他进程。
- `GameScope direct#6249` 的 26 次帧环快照连续推进、无断档。499 个新增呈现时间戳覆盖 25.020 秒，约 **19.90 次呈现/秒**（中位数 49.81 ms、P95 66.54 ms、最大 107.86 ms），与无插桩单轮 19.77 次/秒接近，但不能据此量化插桩开销。采样前后有限 logcat 尾段未匹配严重故障，不代表完整日志。
- 游戏主进程早期有 `csf_publish_return` 和 `csf_cpu_observe`；按同一设备 wall-clock 取战斗采样边界（`13:36:56.307`～`13:37:24.401`），窗口内只留下 9 条 `queue_idle`（36.87～50.82 ms，中位 41.39 ms）和 9 条 `android_release_total`（33.60～61.93 ms，中位 39.76 ms），所有采样返回成功。按同 PID、队列及调用区间匹配，未得到任何唯一嵌套配对；两组时长不能加总，也不能推断每帧都在等或判断是否为同一次调用。窗口内无 CSF 发布/观察样本。复核 `probe-timing-session.txt`，按 PID、TID、队列和 `mono_ns - submit_ns` 去重，384 条发布记录对应 128 次提交（每次三个子队列），已达到该探针每进程的提交采样上限；最后一条在 `13:34:12.957`，比战斗窗口开始早 163.350 秒。不能用战斗窗口的空样本排除 CSF 等待，也未覆盖共享 X11 WSI 线程等待。后续应将有界提交采样窗口对齐到战斗阶段，并为 release 与其实际内层等待赋同一调用 ID，而不是用两组独立抽样推断因果。该探针不是 GPU 时间，不据此更改 QueueWaitIdle 或释放 fence 语义，不计修复。

- 清场：退出游戏，仅删除本游戏的 `PANVK_MT6897_QUEUE_TIMING`，保留 `PULSE_LATENCY_MSEC=45`；恢复 `PanVK-8300-ZinkFix`、DXVK `1.10.3-async`、VKD3D `3.0.1`，重开设置回读图形和环境变量后返回详情页，boot ID 未变。两个同名探针驱动的元数据与 SO 一致，未能区分记录和关联，故未盲删。

### 《暗黑地牢 2》战斗计时窗口 V2：已在选择器收录，未验证加载（12 月 21 日）

- 基于 199 补丁无插桩对照制作本地诊断构建。仅在显式编译启用、MT6897 平台与有效窗口参数同时满足时记录，窗口为 120 秒；未改动等待、围栏或共享 WSI 路径。Android AArch64/API 29 kbase 构建和静态 ICD 校验通过，窗口分析器 13 项合成测试通过。它仅用于量测主机侧发布、观察及等待，不是 GPU 计时。
- 手机端 ZIP 解包校验通过。15:17:32 和 15:21:36 的 GameHub 选择器日志均含 `adrenotools-0a6ce36eafdc0f56792b8290496906dd69c34c9aaa33293ea99f5c7e116cdb68`，与诊断 ZIP 的 SHA-256 一致。早先从 ZinkFix 往列表底部查找时漏过了上方条目；从 ZinkFix 往列表顶部回查，截图与 UI 树均确认唯一显示名 `PanVK-8300-DD2-WindowV2-65bded86` 可见。**未选用 V2、未启动游戏、未验证实际加载。**
- 复测仍需不接触用户存档的隔离战斗场景。取得场景后，以设备 uptime 秒数设置 `PANVK_MT6897_QUEUE_TIMING_AT`，使 120 秒窗口与战斗采样对齐，并用游戏主进程的加载信息核对 ICD；已收录不能替代这两项。没有 V2 战斗数据，不据此更改同步逻辑。
- 仅清理本次上传且哈希匹配的 ZIP 和 UI 临时文件，未重导或删除现存驱动。先前已回读原环境（含 `PULSE_LATENCY_MSEC=45`）；关闭选择器后确认仍为 ZinkFix、DXVK `1.10.3-async`、VKD3D `3.0.1`，随后返回详情，boot ID 未变。探针及 `verify-08-V2-visible` 截图、UI 树留在本机 `dd2-queue-timing-window-20261221`。本次不合入源码或诊断产物，严格实景仍为 **3/20**。

### 《暗黑地牢 2》V4 序章计时对照（12 月 21 日）

- 用 GameHub 已安装原游戏，在 FL11_1 序章以同一 V4 插桩 ICD 做计时关／开／关对照。图层呈现分别为 30.667、30.818、31.118 次/秒；间隔中位数约 33 ms、P95 约 50 ms。计时打开时，20 个命令提交及 20 个 wait-only 提交均成功。原始数据与清场回读见 `dd2-queue-timing-phases-20261221`；V4 是临时诊断构建，已清场，不纳入发布补丁。
- 主机侧中位数/P95：命令后端 CPU 0.084/0.256 ms；60 对 CSF 发布返回到 CPU 观察 5.495/15.401 ms；20 次 Android release 内的 `QueueWaitIdle` 23.415/42.814 ms、外层 24.060/42.860 ms。后两组是嵌套计时，不可相加。CSF 时间不是 GPU 执行时间；序章数据也不能外推到待命战斗或证明战斗走同一呈现路径。

### 《暗黑地牢 2》202 补丁无插桩战斗复测（12 月 21 日）

直接使用已安装原游戏，继续同一「罪状」待命战斗，仅观察 Dismas 和同一组敌人，未开新档、复制游戏或存档、施放技能或调整画质。对照均为 1280×720 直出、DXVK `1.10.3-async`、FL11_0。SurfaceFlinger `GameScope direct` 的连续呈现如下：

| ICD（按运行顺序） | 次呈现/秒 | 间隔中位 / P95 |
| --- | --- | --- |
| 系统 Mali A | 32.580 | 33.160 / 41.552 ms |
| PanVK 199 B | 20.017 | 49.782 / 66.520 ms |
| 系统 Mali A2 | 32.704 | 33.145 / 41.530 ms |
| PanVK 202（含 007） | 20.291 | 49.757 / 66.536 ms |

- 202 实际加载路径和 HUD 已核对（游戏 PID `5490`）；截图确认同一待命场景，着色器编译提示已消失。26 个帧环快照去重得 507 个新增时间戳，覆盖 24.937 秒。结果是图层呈现节奏，不是游戏 FPS 或 GPU 耗时；缓存和热状态未完全控制，199→202 也不是 007 单变量对照。性能差距复现，根因仍未定位，007 不修复掉帧。
- GameHub 报 `normalExit=true`，Wine 进程已退出，boot ID 未变。`22:07:09.006–22:13:02.189` 的应用和系统日志筛查未见严重 GPU/CSF 故障；无 `dmesg` 权限。只证明该正常路径未见回归，未证明命中 007 回调，未刻意触发 device loss。已恢复并回读 ZinkFix、DXVK `1.10.3-async`、VKD3D `3.0.1`，保留 `PULSE_LATENCY_MSEC=45`；仅移除临时 `DXVK_CONFIG_FILE`、两个本轮临时驱动条目及相应哈希匹配的下载文件。证据留本机 `dd2-installed-recheck-20261221`。严格实景仍为 **3/20**。
- 下一步先区分 Android release、Mesa Android swapchain 和 X11 present worker，不凭「直出」推定。分别观测应用 present、实际 post/enqueue、图层呈现；无法关联同一帧时不作逐帧归因，不混算设备的单调时钟、启动时钟及墙钟，也不通过绕过等待来做实验。

### 《霓虹深渊》序章首房间对照（12 月 21 日）

- 本体 `NeonAbyss.exe` v1.5.3.1，两轮均为 Redmi K70E（MT6897）、1280×720 直出、DXVK `1.10.3-async`，容器 VKD3D `3.0.1` 不参与本场景的 D3D11 渲染。同一 PanVK 运行内查看视频菜单：只有分辨率、全屏、垂直同步，没有低画质档，与先前 ReleaseFenceFix1 复核一致。先前证据在 `neon-abyss-followup-20261221`。
- **ZinkFix（PID `23257`）**：运行目录匹配下表 ZinkFix SHA-256，Mesa `26.2.99`、Vulkan `1.4.363`、D3D11 FL11_1；首帧 9.559 秒，20.580 秒通过启动验证。隔离档案 2，新游戏种子 `39677BR2`。序章首房间可移动镜头并拾取幸运金币，但中央大片黑区内玩家和中央平台未见显示，HUD、交互提示与房间周边仍可见。GameHub HUD 四个离散读数约 69–72 FPS。
- **系统驱动（PID `26983`）**：Mali `44.1.0`、Vulkan `1.3.247`、D3D11 FL11_0；首帧 10.945 秒，21.957 秒通过启动验证。档案 2 重新开局，种子 `DV8DFFM8`，不是相同存档。首房间同样有随镜头移动的大片黑区，但玩家、中央平台及倒影仍可见，右移和拾取生效。GameHub HUD 三个离散读数为 116/107/122 FPS（首点有着色器编译提示）；两轮读数都不是连续均值，不作严格性能比较。
- **结论**：共有黑区本身不能判为 PanVK 故障；PanVK 样本额外缺图，但两轮种子和特性级别不同，不足以归因到驱动。下一步用隔离档固定可复现场景，HUD 核对两轮均为 FL11_0，再在同机位和输入下只换 ICD。未验证弹道、战斗和长时稳定，严格验收仍为 **3/20**，未改驱动代码。
- **清场**：应用日志记载两轮 `normalExit=true`，两个 PID 均已退出，boot ID 未变。设备 `main/system/crash` 日志 `17:00:00.008–17:21:59.994`（本地时间，排除 adbd 命令回显）按关键字检查未见 CSF/GPU fatal 或 reset、掉设备、tiler OOM 或 subqueue timeout；不代表内核日志完整。已恢复原 ReleaseFenceFix1，退回详情后重进设置核对原 DXVK/VKD3D。测试前曾进入档案 1 酒吧，未主动覆盖或删除，不能排除游戏自动保存；收尾未切回档案 1，未确认新难度或删除档案 2。
- 本机证据目录 `neon-abyss-scene-20261221`：`42` 视频设置、`51–54` PanVK 房间、`79–82` 系统房间、`92–93` 恢复回读、`94–95` 运行、退出和日志筛检。

### 《霓虹深渊》《只狼》已安装本体复核（12 月 21 日）

- 《霓虹深渊》本轮只到标题，未取得可与历史首房间对齐的场景。历史对照的种子和 D3D 特性级别不同；共有黑区不能归因给 PanVK，PanVK 额外缺失玩家和中央平台仍待同场景复现。证据 `neon-abyss-installed-bar-20261221`。
- 《只狼》原本体卡在 `FDP_System_Message(401400)`，未进入关卡，对弹窗或关卡渲染暂不作驱动归因。证据 `sekiro-installed-look-20261221`。
- 后续仅在现有原游戏能进入可比场景时做单变量对照，不复制游戏或存档。两项均不新增严格通过；不针对未定位的症状修改共享驱动路径。

### 《刺客信条：叛变》199 补丁无插桩对照（12 月 21 日）

- 保持 `ACC.exe`、720p 直出、`proton11.0-arm64x-7-12.16.1`、DXVK `1.10.3-async` 和 VKD3D `3.0.1`。启动日志匹配下表 199 无插桩 ZIP 的加载目录，8.893 秒首帧、19.947 秒通过启动验证。
- 按键后进入片头（包括雪原海岸过场），最终回到 `Press any key`。未到达历史雪地树林 `kill the Assassin`（约 77 m）的可操作场景，没有执行此前触发故障的 2200 ms 摇杆动作。片头至退出的观测日志未见 tiler heap OOM、队列超时、GPU reset 或 `VK_ERROR_DEVICE_LOST`，但这不是同场景复现，也不计实景通过。
- 198 雪地日志的顺序是 `10:25:06.064` tiler heap OOM 通知、`10:25:06.934` fence 同步掉设备、`10:25:15.914` Mesa 用户态报告 `timeout on subqueue 0`。驱动读取队列组错误通知时锁存 `csf_error`，队列状态检查可据此报告掉设备，无需等到子队列 watchdog 超时；现有日志不能判定首次掉设备走的具体返回分支。
- Kbase 的 CSF OOM 通知没有当时的堆用量或内核分配失败分支；日志中的 4 个初始、最多 400 个 1024 KiB chunk 是配置，不是故障现场用量。下一步先确认能访问原存档并复现，才能决定是否需采集内核堆分配证据。本轮未改驱动堆容量、回收或同步逻辑。试验后已恢复该游戏的 CPUWait、DXVK、VKD3D，删除经同名弹窗确认的临时 199 对照驱动和与原包哈希一致的手机 ZIP；本地列表复查保留 ZinkFix、MemProbe、SyncFix 和 CPUWait。证据留本机 `rogue-199-control-20261221`。

**历史存档定位补查（只读）：**通过盖世容器的文件管理界面查看 `C:\users\steamuser\Documents\Assassin's Creed Rogue`，可见 `AssassinRogue.ini`（423 B），未找到可确认属于该雪地场景的存档。`AppData` 和 `Program Files` 只查看顶层，不能据此断言容器中没有存档。未运行序章、未创建或覆盖存档，已返回本体详情；原场景的隔离副本及同场景对照仍缺失。现场 `CSF group 0` 也不是 Vulkan `subqueue 0` 的证据，补丁 004 的主机分配失败清理不适用于这项 tiler heap OOM。待取得可安全复用的同场景存档后再对照，证据目录 `rogue-old-save-20261221`。

### 《歧路旅人 0》开场 CSF fatal 与掉设备

- `Octopath_Traveler0.exe -dx11`，GameHub 1280×720 直出，ReleaseCPUWait-EXP、DXVK `1.10.3-async`、D3D11 `FL11_1`、Mesa `26.2.99`，VKD3D 配置为 `3.0.1`。首帧 17.716 秒，32.743 秒通过启动验证，均不代表实景验收。设备 ICD SHA-256 `7d6ecedaf96bb363ada8c8c5ffaea6404119f25ace08df186999185058bba3d3` 与本机历史重建一致，但不能唯一绑定 Git 提交或证明执行了 CPU 长等待路径。
- 同一次开场书本旁白中，PID `10038` 的故障时序为 `16:27:46.583` CSF group 0 fatal `0x72`（sideband `0x0`）→ `16:27:46.859` DXVK fence 等待返回 `VK_ERROR_DEVICE_LOST` → `16:27:50.808` Mesa 报告 subqueue 0 超时（seqno `103782`、target `103788`）→ `16:27:50.816` DXVK 命令提交返回 `VK_ERROR_DEVICE_LOST`。随后自动回详情，游戏进程已不在，boot ID 未变；按故障退出登记，未取得进程退出码。CSF group 和 Mesa subqueue 的编号不能据此对应，日志也不能定位第一条失败命令或证明 TLS、tiler OOM 或 primitive restart 是根因。
- `0x00000072` 是 Kbase 队列组 fatal 通知中的 `fatal_group.status`，按 `mali_base_csf_kernel.h` 与 `kbase_kmod.c` 的解码，低 8 位是异常类型 `0x72`，高 24 位附加数据为零，独立 `sideband` 为零。它不是这次事件的原始 `CS_FATAL`／`CS_FAULT` 寄存器值；没有同次内核日志和 fatal 前的完整命令流，不从该值判断是否发生 GPU reset 或反推触发指令。
- 未进城镇或战斗，未测低画质。原中文输入法已恢复，未改原图形组合；不复跑已出现 fatal 的组合。当时未在选择器找到系统驱动，仅在受支持的 UI 可选用系统驱动时，做同一程序、`-dx11`、720p、DXVK/FL11_1 配置的开场对照。本轮不移植 `c0186c3`，也不调整队列或内存分配逻辑。证据目录 `octopath-traveler-0-scene-20261221`，见 `06-runtime.txt`、`26-runtime-exit.txt`、`27-logcat-pid10038.txt`。

## 补丁范围与验证

1. 在独立 CSF 配置中复用 `jm-v9/040` 的 Android release submit 修复。补丁 000 补齐实例数并按独立 CSF 配置的五个命令池调整回收逻辑。共享 CSF、JM 和通用补丁文件不变。
2. 补丁 001 在 Android MT6897 Kbase 上同步等待图像释放并跳过可选 KCPU 等待路径。补丁 002 处理该构建中 Kbase 导入的 sync_file 副本寿命，超时保留有效负载，中断后按剩余时间继续等待。
3. 补丁 003 针对 Zink 请求单采样纹理时可能触发的多份后备分配，同时隐藏 `VK_EXT_multisampled_render_to_single_sampled` 和对应特性位。要求 Android、架构 11、Kbase、GPU ID 匹配、平台为 `mt6897` 且引擎名为 `mesa zink`。常规 MSAA 保留。共享 GPU ID 的 MT6878 只做了主机条件测试。
4. 已上机 ZinkFix 对应的 8300 系列（198）、通用（244）、默认 G615（240）和 MT6893（235）均在锁定的 Mesa 上重放。通用版重放后的源码与 `83f1d30` 一致。该 8300 系列和通用版均通过 Android arm64 编译与静态验证。本轮未用其他芯片做真机回归。
5. 补丁 004 仅进 8300 独立 profile：`vk_common_QueueWaitIdle` 已创建临时同步对象、但分配信号提交因 `VK_ERROR_OUT_OF_HOST_MEMORY` 失败时回收该对象。已入队的延迟提交在 flush 报错后仍可能持有引用，保留原错误路径，不提前销毁。故障注入在原实现在回收断言处失败；修复后完整重放 199 个补丁，新回归、sync（0 失败，FD 净增 0）及 MSRTSS 回归均通过。Android arm64（NDK r26d）编译及 ELF、依赖、ICD 导出静态验证通过。试编使用源码归档，未显式设 `MESA_GIT_SHA1_OVERRIDE`，不把二进制哈希当标准复现的期望值。该次试编产物未上机；另一个 199 补丁无插桩对照包已在 12 月 21 日上机用于 DX12 和 WSI 诊断。真机没有注入或验证 004 的分配失败路径；004 是主机内存分配失败清理，不是 GPU 队列或 tiler heap OOM 的修复，不能视为相关游戏已修复。

6. 补丁应用规则不变；`patchSeriesId` 也只在 `g615-mt6897-8300-csf` 纳入 004。其他 profile 保留历史哈希输入（含早已计入的 MT6897 000–003）。按 Git 文件原始字节逐一对比合入前后的 8 个 profile，只有 8300 的 ID 变化。004 修改的是 8300 专用构建内的 Vulkan 运行时代码；不要跨芯片安装该构建，也不要在 profile 之间复用已打补丁的 Mesa 源码树。

7. 补丁 005 仅进 8300 独立 profile：回移 Mesa `33e6787644a05af64415690e9ed466f1aab51d5a`（MR !44971），在 `bi_ra.c` 为寄存器分配生成的 TLS spill/refill 恢复 `VA_MEMORY_ACCESS_FORCE`。不改 WSI、等待、游戏识别或设备检测；不改通用版已有的 `007-mt6899-v12-spill-refill-force.patch`。最终补丁在锁定 Mesa 上分别完整重放：8300 200 个、D8000 通用版 247 个；其他 7 个 profile 的选补丁日志和 `patchSeriesId` 逐字节不变。

8. 005 验证：本机用 Valhall v11（`0xb8030000`、variant 4）编译同一组三个探针。无 spill 时二进制完全一致；强制压力（33/33 条 spill/refill，TLS 144 B）和自然压力（41/41 条，TLS 176 B）下，逐指令比较仅 TLS 读写的访问模式位 24–25 从 NONE 变为 FORCE，其他指令和统计不变。探针未执行 GPU 指令。sync、MSRTSS、idle OOM 回归均通过；Android arm64（NDK r26d / API 29）release 试编完成，ELF、依赖与 ICD 导出静态校验通过，并核对构建输入与最终补丁重放源码一致。试编未走标准打包流程，产物未部署；没有证据表明 005 修复《歧路旅人 0》的 CSF fatal 或其他具体游戏，仍不复跑已知高风险场景，严格实景仍为 **3/20**。

### 005：本地单变量 A/B 构建（12 月 21 日）

- A199 源于 `3a99c3d` 的 199 补丁系列，B200 源于 `f952ab3` 的 200 补丁系列。构建输入逐文件与提交的 Git blob 核对；锁定 Mesa `5a07217f034b3e50d8c7c7794f97a2df1742613b`，用同一 Mesa 源码路径、构建目录及 Android arm64 / NDK r26d / API 29 配置，依次构建 A199、仅应用 005 的 B200、撤回 005 后的 A199-repeat。两个 A 的 strip 后 ICD **逐字节相同**，B 与 A 不同；B 源码与独立重放 200 个补丁的源码树一致（不比较 Git 元数据和 Python 字节码缓存）。三次均通过 Android ICD 静态校验。
- GameHub 包由仓库的 launcher 打包脚本生成，再区分名称与说明；两个包的 `driverVersion` 和其它元数据相同。复验最终 ZIP、包内 SHA-256 清单与 AArch64 ICD，结果如下。这是本地对照产物的哈希，不是跨环境复现哈希或线上发布包。

| 本地 GameHub 对照 ZIP | ZIP SHA-256 | 包内 ICD SHA-256 |
| --- | --- | --- |
| `PanVK-8300-TLS-A199-20261221-GameHub.zip` | `88860d1aa79137b844188b3dd7b59fb64687ae2c3c16ac867a0c701d1eeb33ee` | `9b215a6e14db35b662c3e7cb0304da4b0c984914746ee3f54bbaeb270ed6306f` |
| `PanVK-8300-TLS-B200-20261221-GameHub.zip` | `3055c661af6818f0294979c88c7a7992ae606ef0127d0fb4ca530e70ea7e0624` | `6d56749ab767e54f3e1b89a746b0c1b3e86e60ce4a15a1d4eeae67c985fe9f21` |

仅供 `g615-mt6897-8300-csf` 使用，文件留本机 `mt6897-tls-ab-20261221`，**未导入 GameHub、未上机、未发布**。设备有正在运行的游戏，未切换驱动。只有排除已知高风险配置或找到可安全复跑的最小场景后，才核对 A/B 各自实际加载的 ICD，并在固定设置下对照；标题截图不算实景验收。一旦出现 CSF/GPU fatal、reset、tiler heap OOM、掉设备或重启，立即停止该对照，不复跑故障配置。现不宣称 005 修复任何具体游戏，严格实景仍为 **3/20**。

### 006：Kbase 同步状态与错误传播（12 月 21 日）

- 仅用于 `g615-mt6897-8300-csf`。在 `panvk_physical_device.c` 中，`VK_SYNC_WAIT_PENDING` 仅要求 payload 已提交，因此持锁看到 `PENDING` 或 `WAITING` 都立即成功；完整等待仍等待实际完成。导出 sync-file 时若 pending 检查后重新加锁看到 `FAILED`，原样返回保存的错误，不生成假信号围栏、不写输出 fd。未改变 RESET、payload 生命周期或 Android release 的 `QueueWaitIdle` 策略。
- 主机回归在锁定 Mesa 的 200 补丁基线上稳定命中 3 个失败断言；应用 006 后为 **0 failures / fd delta +0**。用真实管道 fd、C11 线程和一次性解锁钩子固定时序；CQS 导出用替身，不把主机结果当作 GPU 上的竞态复现。MSRTSS、idle OOM 回归通过。全量重放 8300 **201** 个、通用版 **247** 个；与 `cd20805` 比较，其他七套 profile 的选补丁序列与 `patchSeriesId` 不变。
- Android arm64（NDK r26d / API 29）release 试编通过 ELF、依赖、ICD 导出及 API 级别静态校验。Redmi K70E `duchamp/mt6897` 在 GameHub 空闲详情页，以独立 `adb shell` 进程直接加载已双端核对 SHA-256 的试编 ICD，运行 `tests/sync/sync_test.c` 一次：围栏 signal/wait/reset、二值信号量链、20/20 多次提交、Queue/DeviceWaitIdle、计算回读 `0x12345678` 均成功。该窗口未见 CSF fatal、掉设备、GPU reset 或 tiler heap OOM；boot ID 不变，临时目录已回查清空。该冒烟未直接复现 006 的两条竞态，不覆盖 GameHub、WSI、Wine/DXVK 或游戏存档。
- 试编及原始证据留本机 `mt6897-sync-state-20261221`，未标准打包，未导入 GameHub。本轮未启动游戏。考虑到 199 补丁系列在《逸剑风云决》标题前的 `0x41` CSF fatal，暂不重跑同配置 A199；应先取得可安全复跑的最小故障输入或对应提交证据。006 不归因为任何具体游戏修复，严格实景仍为 **3/20**。

### 007：Android 交换链 present 等待错误传播（12 月 21 日）

- 只由 `g615-mt6897-8300-csf` 应用。`panvk_android_swapchain_queue_present()` 过去忽略 `DeviceWaitIdle` 的失败并继续 present；现原样返回错误，不访问窗口或 AHardwareBuffer、不拷贝/提交、不更新 `completed_present_id`。成功路径、等待策略、共享 WSI 016 和 Android release 均不变；不承诺错误后能直接重用或重试同一张图像。此修复针对错误路径，不是任何游戏的崩溃或性能根因结论。
- 锁定 Mesa `5a07217f034b3e50d8c7c7794f97a2df1742613b`。主机用 GCC 11.4 与 Clang 14 对真实补丁后源码注入 `VK_ERROR_DEVICE_LOST` / `VK_ERROR_OUT_OF_HOST_MEMORY`：基线两项均失败，007 后四项全过（另覆盖成功和索引越界）；sync、MSRTSS、idle OOM 两版本双编译器共 12 项通过。
- 8300 重放从 201 增为 202 个 APPLY，2 个 COPY 不变。其他七套 profile 的补丁选择顺序和 `patchSeriesId` 不变；`g52-v7-jm` 仍在既有 `jm-v7/001` 失败，未声称通过整套重放。Android arm64 / API 29 / NDK r26d 的干净无插桩构建、ELF/ICD 静态验证通过；Build ID `9836973e3954428ad4484bbc5560b05579fb37e6`。真机仅验证《暗黑地牢 2》正常路径，详见前节。补丁 LF SHA-256 为 `b0a1b3796b697b1a69455b970dba0645556139aee6e98e758339129fdd0c4263`。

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
python3 scripts/test-mt6897-idle-oom.py "$MESA"
python3 scripts/test-mt6897-android-present-idle.py "$MESA"
sh scripts/build-android.sh --profile "$profile" --ndk "$ANDROID_NDK_ROOT"
sh scripts/validate-binary.sh --abi android "$DDIR/libvulkan_panfrost.so"
sha256sum "$DDIR/libvulkan_panfrost.so"
python3 scripts/compute-patch-series-id.py --profile "$profile"
```

| 校验对象 | SHA-256 |
| --- | --- |
| 8300 已上机 ZinkFix 的 198 补丁系列（历史记录） | `db6379661b743ceb6af694f17dfa80b6b715f6622fea15d71ac55ef28df62167` |
| 8300 含 004 的 199 补丁系列（Git LF 文件；另有真机诊断包） | `2eb1e6c207b6c9f4da91dd7aacb542de7eb18f7b8469351ebc15c02103550f85` |
| 8300 含 004 的本地试编 `.so`（不作标准复现哈希） | `073905aa9d392a4008a7995a4579852f8621deb1eb88b65b5013361c034bd332` |
| 8300 含 005 的 200 补丁系列（Git LF 文件） | `47547e5bf088d7e100e3d06f50e182064e7a6554d8121c925ea25bf331bbe095` |
| 同一 200 补丁系列的本地 Android 试编 `.so`（未部署、不作标准复现哈希） | `95c969ed0bd4c47885e553d4d1dddc7b4a0eb1962615747b940138351acbc609` |
| 8300 含 006 的 201 补丁系列（Git LF 文件） | `853523387fef373e148083122fa29a88f1c409a7bdcb0054d80d10a4dc7bf539` |
| 同一 201 补丁系列的本地 Android 试编 `.so`（仅独立冒烟、不作标准复现哈希） | `aae3187f4a139570b61cc198c92030567f24d8d6584dc6d8824d28b3b1b52bdd` |
| 8300 含 007 的 202 补丁系列（Git LF 文件） | `65cb31d3366dbecbd43237b6faf601c45b19f37b8deccc154df8a1301aca44aa` |
| 同一 202 补丁系列的 Android 无插桩 `.so`（本次真机用，不作标准复现哈希） | `48b79603defc6cb39c690f4303a513fd013276e6942b8950e12eab25b48be942` |
| 12 月 21 日 199 补丁无插桩诊断对照 ZIP | `33013e6ebeef8694bd1b0232bd92e890edd13d0113b89674a4fe5902b1b7451b` |
| 同一诊断对照 ZIP 内的驱动 `.so` | `84e2eefb7b0efe3eaa669a929500a97fe09f8b1207c252eb9c0900f9ecdf54ee` |
| 12 月 16 日 CPU 等待对照 ZIP | `eed75122f82c8e48998cb48b4944e418aa917492c4c1167cf1d8e7b1a51f9674` |
| 12 月 17 日 ZinkFix 实测 ZIP | `09992336db8781fc0b9704dffc398d2c049eccb0731fdfcdbe97c42ecaa7630f` |
| ZinkFix 包内驱动与同目录名全量重建产物 | `75b8127cc0085ccd843ea0035f9d9b3c45b56c9a14fa653f9614359a7af4ec03` |

对照时核验启动日志中的游戏程序、驱动包目录哈希和 DXVK 配置。设备日志、截图、诊断包和游戏文件均留在本地。
