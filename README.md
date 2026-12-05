# TWRP 3.4.0 for Meitu T8s (MP1701 / MT6797)

美图 T8s 的 TWRP Recovery，基于 **Redmi Note 3 (MTK) / hennessy** 的官方 TWRP 3.4.0-0 移植适配。

> **移植基线（Base / Ported from）**
> - 原机型：**Xiaomi Redmi Note 3 (MediaTek) — codename `hennessy`，SoC MT6795**
> - 原包：`twrp-3.4.0-0-hennessy.img`（TeamWin 官方发布，TWRP 3.4.0-0）
> - 适配目标：**Meitu T8s — 型号 MP1701，SoC MT6797（Helio X20/X25），代号 `VictoriaS`**
>
> 本包不是从源码编译，而是**镜像级移植**：替换内核/ramdisk 中的 fstab、设备标识与分区映射，使其适配 T8s 的分区布局（`mtk-msdc.0/by-name`，含美图独有的 `meitu_info` 分区）。移植过程见 `port_twrp.py`。

## 设备信息

| 项目 | 值 |
|---|---|
| 机型 | Meitu T8s |
| 型号 | MP1701 |
| SoC | MediaTek MT6797 (Helio X20/X25) |
| 代号 | VictoriaS |
| 分区表 | GPT，by-name 路径 `/dev/block/platform/mtk-msdc.0/by-name` |
| 特殊分区 | `meitu_info`（美图机型信息，本 recovery 已加入备份支持） |

## 支持的分区备份/恢复

`system` `data` `cache` `boot` `recovery` `logo` `nvram` `nvdata` `protect_f` `protect_s` `frp` `metadata` `meitu_info`，以及 USB-OTG。

## 使用前提

1. **必须先解锁 Bootloader**（否则 `fastboot flash recovery` 会被拒绝）
2. 电脑已安装 adb / fastboot
3. 了解 MTK 机型刷机风险，**务必先备份 `nvram` / `nvdata`**（基带相关，丢了很难恢复）

解锁方式（会清空数据）：

```bash
adb reboot bootloader
fastboot flashing unlock     # 手机上按音量上键确认
```

## 刷入

```bash
adb reboot bootloader
fastboot flash recovery TWRP3.4.0.img
```

**刷完不要直接 `fastboot reboot`**——很多 MTK 机型开机时会用原厂 recovery 覆盖掉刚刷入的第三方 recovery。建议：

```bash
fastboot reboot          # 松手后立刻按住 音量上 进入 recovery
```

或者刷完直接：

```bash
fastboot boot TWRP3.4.0.img    # 先临时启动验证，确认可用再正式刷入
```

## Root

见 [`ROOT-NOTES.txt`](ROOT-NOTES.txt)：解锁 BL → Magisk 修补 boot.img → `fastboot flash boot`。

## 已知情况 / 待反馈

- 本包为镜像级移植，**不是源码编译**，因此不保证所有 TWRP 功能完整（如解密、MTP、ADB sideload 等需实机验证）
- 若遇到无法挂载分区、触摸偏移等问题，请开 Issue 并附上 `recovery.log`

## 致谢 / Credits

- **TeamWin Recovery Project** — TWRP 本体，GPL-3.0
- **Redmi Note 3 (hennessy) 的官方 TWRP 3.4.0-0** — 本移植的基线镜像
- 移植脚本与 T8s 适配（fstab、设备标识、分区映射）— 本仓库作者

## 许可证

- 本仓库中**移植脚本、配置文件等自有内容**：**GPL-3.0**（见 [LICENSE](LICENSE)）
- 分发的 `TWRP3.4.0.img` 属于 TWRP 衍生作品，同样以 **GPL-3.0** 分发；其基线来自 TeamWin 官方发布
- 镜像内包含的**厂商预编译内核与闭源组件**版权归原厂（Meitu / MediaTek）所有，**不在此许可证覆盖范围内**，仅为互操作性目的随镜像一并分发

## 免责声明

刷机有风险，可能导致设备变砖、数据丢失、保修失效。**因使用本镜像造成的任何后果由使用者自行承担。** 请务必先备份重要数据及 `nvram` / `nvdata` 分区。
