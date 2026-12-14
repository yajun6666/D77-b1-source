# 天玑 8050 / rutabaga 实机进度

2026-12-14 · vivo V2282A · MT6893 · Mali-G77 MC9 · Android 15 / API 35

**源码已构建、打包并在 GameHub 导入。Vulkan 和离屏 720p 渲染已通过。戴夫和丝之歌均创建了 rutabaga Vulkan 设备，但在进入菜单前退出，因此实际游戏场景、帧率、贴图和画质尚未验收。**

## 设备核验

- `ro.product.model=V2282A`、`ro.board.platform=mt6893`，GPU ID `0x90800011`，识别为 Mali-G77 MC9。
- GameHub 当前可见 7 张游戏卡片，早期清单确认的 3 款目标已识别。其余卡片还未逐款确认下载来源和启动情况，按“全部已下载 Steam 游戏”完成验收前必须核实。
- 本轮打包名称为 `rutabaga G77 b4`。GameHub 配置页对戴夫和丝之歌的容器均显示 1280×720。
- 戴夫和丝之歌均确认容器配置为 1280×720。霓虹深渊 2 及其余可见游戏尚未完成本轮 b4 验收。

## 兼容性实测

| 游戏 | b4 实际加载 | Vulkan 设备创建 | 720p 画面缓冲区 | 到达位置 | 退出情况 | 实景帧率/贴图 |
|---|---|---|---|---|---|---|
| 潜水员戴夫 | 是 | 成功 | RGBA8 布局验证成功 | GameHub 启动页，未到标题 | Wine `code=0x3` | 无法采集 |
| 霓虹深渊 2 | 本轮未核实 | 本轮未核实 | 1280×720（旧设置记录） | 未测试 | 待测 | 无法采集 |
| 空洞骑士：丝之歌 | 是 | 成功 | RGBA8 布局验证成功 | GameHub 启动页，未到标题 | Wine `code=0x3`；旧重试遇到 Wine 虚拟地址映射断言 | 无法采集 |

GameHub 日志中的 Vulkan deviceInfo 包含 `rutabaga / PanVK-kbase mt6893-g77-b4`。独立查询确认 GPU `deviceID=0x90800011`、Vulkan 1.3。没有游戏内帧数或贴图质量结论。

GameHub 关闭 Direct Rendering 后，戴夫和丝之歌仍未启动。霓虹深渊 2 尚未用 b4 启动测试。丝之歌换用 DXVK 2.3.1 后仍失败。Wine 首次失败日志含 `pthread_mutex_lock called on a destroyed mutex`，另一次日志含 `create_view` 的 `VPROT_SYSTEM` 断言。这些证据不足以证明是 GPU 驱动引起，仍需分离 Wine、GameHub 容器和渲染器问题。

## b4 构建与回归

- 固定 Mesa commit `5a07217f034b3e50d8c7c7794f97a2df1742613b`，profile `mt6893-g77-v9-jm`，Android arm64，NDK r26d，API 29。
- 229 个补丁全部应用。补丁从固定基线重新干净重放后通过，重放树与编译源码的 `src/` 一致。
- `tests/g77/run.sh` 针对明确指定的 V2282A 和 MT6893 才运行，创建独立 `/data/local/tmp/ruta-g77.*` 目录，进程退出后清理。四个离屏 1280×720 测例各 921,600 像素零错误。
  - 原生 `B10G11R11` 高亮写入：正常模式得到格式原生无穷大表示，保留默认语义。
  - RGBA8 颜色读回符合预期。
  - `PANVK_G77_FINITE_HDR=1` 时，`B10G11R11` 高亮值限制在最大有限值。
- GameHub RGBA 导入仅对 MT6893、RGBA8、单层、精确 usage、匹配 DMA-BUF 容量和 NDK `AHardwareBuffer_lockPlanes` 的单平面 4-byte pixel / 5120-byte row layout 放行。mapper 元数据不可用时，不猜测布局。外部缓冲区不会参与 cookie 写入探测。
- MT6893 JM 完成探测事件后不再固定等待 2 秒，无法确认时沿用原等待。
- 包文件 `dist/b4/rutabaga-G77-b4.zip`，SHA-256 `8edf90ac54e62c42b256d7247be8325fcfab8082e985f7fef9f27eb239ed0035`。
- SO 文件 `dist/b4/libvulkan_panfrost.so`，SHA-256 `8298ad875ecd4588f334fa4c1c9cef4de0c780b25898ec7975aea5cca5f9db23`。
- 本地归档 `dist/b4/` 保存包、SO、哈希、静态验证、离屏测试、完整补丁应用日志及 GameHub deviceInfo 日志。
- 初次 b4 的 Mesa subproject wrapdb 下载因网络中断未完成。将 API 29 AHardwareBuffer_lockPlanes 导出 stub 纳入适配补丁后，使用同一已配置 Ninja 构建树完整重编译并链接成功。补丁应用与源码重放均已验证。

## 未完成验收

1. 解决 Wine 启动失败，再分别进入三款游戏的实际可操作场景。
2. 逐款记录游戏内画质可选项及最终设置。
3. 在 720p 低画质下持续采集实际场景帧数、卡顿和呈现异常。
4. 检查贴图、错色和闪烁，并据实修复、重编译与回归。
5. 核对另外 4 张可见游戏卡片是否为已下载的 Steam 游戏，并纳入全库验收。
6. 此前只在下载目录提供 b4 安装包，没有把设备的驱动条目改为 b4，以免在未验证游戏前覆盖已选版本。尚未推送 GitHub。

