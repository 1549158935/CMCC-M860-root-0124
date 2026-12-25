# CMCC-M860 恢复 01.24 固件并 root（Magisk v31.1）实战记录

机型：CMCC-M860（中国移动 N5 Pro，代号 `sdm636`，Android 8.1，A-only，Bootloader 已解锁）。

本仓库记录一次完整的成功案例：手机原本是 01.33 系统，只刷 01.24 的 boot 导致 Wi‑Fi / SIM 起不来；随后刷入 01.24 整机分区包恢复，再用官方 Magisk v31.1 修补 boot 拿到 root。**结果已在真机验证**：系统版本 `01.24.00RPD_CN.00`，Wi‑Fi、蓝牙、NFC、相机正常，Magisk 能正常授权 root。

> 不提供固件和 APK 下载。仓库里只有提取脚本和文字记录，镜像请从下面“来源”里的公开链接自行获取。

## 环境与前提

- CMCC-M860，Android 8.1，内核 4.4.78-perf+（2019‑01‑09），A-only，`kernel: uefi`。
- Bootloader 已解锁（`unlocked: yes`），`Verity mode: false`。未解锁的机器不能照做。
- 刷机方式：用另一台安卓手机开 OTG，在 Termux 里用 `termux-fastboot` 对 M860 刷写（电脑上有 fastboot 也一样）。
  - `fastboot boot`、`fastboot fetch` 不可用；`fastboot flash` 可用。
  - 连接 M860 时需要 M860 打开 USB 调试；`fastboot devices` 出现 `????` 或为空时，先检查数据线、OTG 转接器，再重启主机侧 OTG、重新授权。
- 刷机前状态：原系统 01.33，01.33 的 boot 已无备份，如果刷 01.33 → 01.24 属于降级，会清数据，且没有 01.33 包可回退。

## 解锁 Bootloader（CMCC-M860 专用方法）

这台机器是运营商定制机，没有公开的官方解锁申请页面。实际可用的是拨号盘触发的隐藏菜单 **Get Token**，步骤如下：

1. 先确认状态：手机进 fastboot，执行
   ```bash
   fastboot getvar unlocked
   ```
   返回 `yes` 表示已经解锁，不用再做；返回 `no` 才需要往下走。

2. 打开电话拨号盘，输入：
   ```
   *#*#564#*#*
   ```
   等几秒，会弹出标题为 **Get Token** 的界面。

3. 界面上有一排开关，包括 `OEM Token enable`、`UART Token enable`、`FASTBOOT Token enable`、`VND Token enable`、`SW...LOG Token enable` 等。把里面能开的开关全部打开（至少 OEM / FASTBOOT / VND 这几项要开）。

4. 点底部按钮 **START SET**，按提示保存并重启（“保存重启”）。

5. 重启后关机，按住 音量减 + 电源 进入 fastboot，连接后执行解锁命令：
   ```bash
   fastboot flashing unlock
   # 如果报 unknown command，再试较老的命令：
   fastboot oem unlock
   ```
   按手机屏幕提示确认。**解锁会清空全部用户数据。**

6. 重启后再查一次：
   ```bash
   fastboot getvar unlocked
   ```
   变成 `yes` 就是解锁成功，可以继续刷机。

> 实测确认这台机器解锁后状态为 `unlocked: yes`、`Verity mode: false`，A-only，`kernel: uefi`。

## 固件包结构（CMCC-M860_01.24.00RPD_CN.00.zip）

- 外层 zip 里只有两个文件：
  - `MR2 Engineering Software Download Tool QCT_SP.exe`：通用 TCL 工程工具（未运行）。
  - `MR2 Engineering Software Download Tool QCT_SP.mbn`（2,490,165,700 字节）。
- `.mbn` 开头是一个 zip，唯一条目 `Y012400RPD00.mbn` 解出来是 Android sparse `system.img`（展开 3,875,536,896 字节，指纹 `CMCC/N5_Pro/sdm636:8.1.0/OPM1.171019.026/01.24.00RPD_CN.00:user/release-keys`）。
- zip 结尾之后还有约 400 MB 追加数据，是多条连续 zlib 流，分别是 vendor、userdata、recovery、cache、boot、oem 等镜像。`提取镜像.py` 会按偏移直接解出这些流，不需要先生成 2.5 GB 的 `.mbn` 临时文件。

解出的镜像中确认可刷的 7 个：

| 镜像 | 说明 |
|---|---|
| `system.img` | sparse，展开 3.88 GB，卷名 system |
| `vendor.img` | sparse，展开 701,189,860 字节 |
| `boot.img` | Android bootimg，ramdisk 约 1.64 MB |
| `recovery.img` | Android bootimg，ramdisk 约 8.39 MB |
| `cache.img` | sparse，展开 1.00 GB |
| `userdata.img` | sparse，展开 5.66 GB |
| `oem.img` | sparse，展开 0.25 GB |

**不要刷** persist、oempersist、modem、bootloader、tz、xbl 等分区，包里有也别刷；persist / oempersist 带本机校准数据，刷了可能丢传感器或 IMEI。

## 关键校验值

| 文件 | 大小（字节） | SHA‑256 |
|---|---|---|
| `CMCC-M860_01.24.00RPD_CN.00.zip` | 2,479,631,834 | 未记录（以 MEGA 原文件为准） |
| 原厂 `boot.img` | 12,825,896 | `cac0234124289e5cd67686d6ca834c5d898957588616e0656b42ec42ad2c4f13` |
| 原厂 `recovery.img` | 19,576,108 | `f6fc339272449f3d65ff45fb2f25431bf2201cf79b0834c6d689d9f3ec5c2bb7` |
| `Magisk-v31.1.apk` | 10,679,283 | `89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7` |
| `boot_magisk_v31.1.img` | 12,854,570 | `8c6e79c3b6e6ae31afec14dd33a466d7524d318f0e999c9ced61e6e4c8af7760` |

`boot_magisk_v31.1.img` 是用官方 Magisk v31.1 的 `boot_patch.sh` + `magiskboot` 对 01.24 原厂 boot 打补丁得到，没有手改内核。解包核对结果：`init` 为 magiskinit，ramdisk 里有 `overlay.d/sbin/magisk.xz`、`init-ld.xz`、`.backup/init.xz`、`.backup/.magisk`（`KEEPVERITY=false`、`KEEPFORCEENCRYPT=false`、`RECOVERYMODE=false`、`VENDORBOOT=false`）。

## 完整过程回顾（含走过的弯路）

1. **起点**：CMCC-M860，原系统 01.33，曾用 Magisk v26.4 的修补 boot 拿过 root。想重新用官方新版 Magisk 时，发现只有 01.24 的固件包，没有 01.33 的包可回退，01.33 的原厂 boot 也已没有备份。
2. **拿到 01.24 固件包**：公开渠道找到 `CMCC-M860_01.24.00RPD_CN.00.zip`。初看只看到 system 和 vendor，后来分析发现 `.mbn` 由很多条 zlib 流拼成，里面还有 boot、recovery、cache、userdata、oem，于是写了 `提取镜像.py` 一次解出 7 个镜像并核对哈希。
3. **第一次尝试（失败）**：只刷 01.24 的 boot，保留 01.33 的系统，想省掉降级。开机后 **Wi‑Fi 和 SIM 起不来**，手机不能正常联网。结论：跨版本只换 boot 不可靠。
4. **第二次尝试（成功恢复系统）**：备份数据后，按顺序刷入 01.24 的 boot、system、vendor、recovery、cache、userdata、oem 共 7 个分区。重启后版本号变成 `01.24.00RPD_CN.00`，Wi‑Fi、蓝牙、相机、指纹、显示都正常。
5. **打补丁**：用官方 Magisk v31.1 的 `boot_patch.sh` + `magiskboot` 对 01.24 原厂 boot 打补丁，生成 `boot_magisk_v31.1.img`，解包确认 magiskinit、overlay.d、`.backup` 等结构正确。
6. **刷入并 root**：fastboot 刷入修补 boot，安装官方 `Magisk-v31.1.apk`，按提示修复运行环境，重启后在超级用户页手动给文件管理器授权，能读取 `/data`、`/system`，root 生效。
7. **过程中遇到的连接问题**：刷机后用 OTG + `termux-fastboot` 连接时，`fastboot devices` 先是显示 `???????????? fastboot`，后来列表变空。排查后是刷机清空了开发者选项/USB 调试状态，重新打开 USB 调试后恢复成正常序列号。
8. **最终状态**：01.24 系统 + Magisk v31.1 root，Wi‑Fi、蓝牙、NFC、相机正常；原厂 boot 和旧修补 boot 都留着，用于回退。

## 步骤一：提取镜像

`提取镜像.py` 只依赖 Python 3 标准库；在 Termux 里 `pkg install python` 即可。需要约 4.5 GB 空闲空间。

```bash
python3 提取镜像.py <CMCC-M860_01.24.00RPD_CN.00.zip 路径> <system.img 输出目录> [其他 6 个镜像输出目录]
```

只有一个输出目录时，7 个镜像都写到该目录。脚本会核对每个镜像的解出长度，长度不对会报错退出。

## 步骤二：整组刷 01.24（会清空数据）

先把要留的数据备份走。M860 关机，按住 音量减 + 电源 进入 fastboot，用 OTG 连到刷机手机：

```bash
termux-fastboot devices
termux-fastboot flash boot boot.img
termux-fastboot flash system system.img
termux-fastboot flash vendor vendor.img
termux-fastboot flash recovery recovery.img
termux-fastboot flash cache cache.img
termux-fastboot flash userdata userdata.img
termux-fastboot flash oem oem.img
termux-fastboot reboot
```

- 每步等 `Finished` 再继续，大文件较慢，中途不要拔线。
- `system.img`、`vendor.img`、`cache.img`、`userdata.img`、`oem.img` 是 sparse 格式，直接交给 fastboot 处理，不用先转 raw。
- `Warning: skip copying boot image avb footer (boot partition size: 0, ...)` 属于正常提示。
- 第一次开机较慢。进入系统后到 设置 → 关于手机 确认版本变成 `01.24.00RPD_CN.00`。

> 本次踩坑：一开始只刷了 01.24 的 boot 而保留 01.33 系统，结果 Wi‑Fi 和 SIM 起不来。后来刷完整 7 个分区才恢复。跨版本只换 boot 不可靠。

## 步骤三：刷入 Magisk 修补的 boot

用官方 Magisk v31.1（2026‑10‑25 发布，最低要求 Android 7.0）修补 01.24 原厂 boot，得到 `boot_magisk_v31.1.img`。刷入并重启：

```bash
termux-fastboot flash boot boot_magisk_v31.1.img
termux-fastboot reboot
```

打补丁时的说明：在 x86_64 电脑上跑 `boot_patch.sh` 时会出现 `./magisk: Exec format error` 和几行 `Failed to patch`（arm64 二进制不能在本机运行、三星特征未找到），不影响产物；打完要按上表核对 SHA‑256 或解包检查。

如果需要自己重打，下载对应版本的官方 Magisk APK，解出其中的 `libmagiskboot.so` 重命名为 `magiskboot` 并加执行权限（x86_64 版），用 APK 里的 `boot_patch.sh` 对原厂 `boot.img` 执行即可；命令示例：

```bash
sh boot_patch.sh boot.img
```

## 步骤四：安装 Magisk 应用并授权

1. 在 M860 上安装官方的 `Magisk-v31.1.apk`。
2. 第一次打开可能提示“需要修复运行环境”，点“确定/修复”，等它跑完并自动重启。
3. 打开 Magisk → 超级用户，手动给需要 root 的应用授权。
   - **v31.1 起不再弹 root 授权框**，必须在超级用户页面手动开关授权。
   - v31.1 也移除了 Magisk 隐藏 / 随机包名功能。
4. 验证 root：用已授权的文件管理器能进入 `/data`、`/system` 等目录即说明生效。

> 在另一台手机的 Termux 里执行 `su -c id` 提示找不到 `su`，那是在主机侧执行，不是 M860；`adb shell su -c id` 也可能因为 PATH 找不到 `su`。以 Magisk 授权页面和文件管理器能否读取受保护目录为准。

## 已知坑与排错

- **fastboot 列表是 `???????????? fastboot` 或为空**：手机没坏，是数据连接/权限问题。按顺序试：拔插数据线；重启主机侧 OTG；换线或换 USB 口；重启 M860 重新进 fastboot；确认 M860 的开发者选项和 USB 调试已打开（刷机后设置会清空）。
- **找不到 su / root 没生效**：先看 Magisk 首页版本和状态；若显示需要修复运行环境，点修复走完并重启。
- **开不了机**：重新进 fastboot，刷回原厂 `boot.img`（或旧版修补 boot）即可回退。
- **不要接受系统 OTA**：更新可能覆盖 boot，导致 root 丢失。
- 刷机的最大风险在断电/断线；电池保持 50% 以上。

## 小提示

- 动手前先执行 `fastboot getvar all`，确认 `unlocked: yes`、`Verity mode: false`、`partition-size:system` 与镜像大小是否对得上。
- 所有文件先算一遍 `sha256sum`，再开始刷；脚本和镜像也建议用哈希核对，避免下到坏文件。
- 数据线要插紧，尽量用质量好的线；刷大分区（system、userdata）时不要拔线、不要切后台锁屏。
- 刷机前把电池充到 50% 以上，刷完先确认能开机、版本号正确，再继续刷修补 boot。
- 原厂 `boot.img` 和能回退的修补 boot 都留着，出问题可以刷回。
- `userdata.img` 会清空数据；联系人、照片、聊天记录提前备份到电脑或另一台手机。
- 只刷本文列出的 7 个分区，不要刷 persist、oempersist、modem、bootloader、tz、xbl 等；不确定用途的分区别刷。
- 需要自己重打 boot 时，尽量用与 APK 同版本的官方脚本；产物务必先解包检查再刷。
- `fastboot` 报错时不要连续重试，先看清 `FAILED` 后面的原因；能进 fastboot 就还能救。
- 刷完 01.24 后建议关闭自动更新，避免 OTA 把 boot 覆盖掉。
- 在另一台手机 Termux 里测试 `su -c id` 提示找不到 `su`，那是在主机侧执行，不是被刷的手机；请用 Magisk 的超级用户页或文件管理器确认。

## 致谢

- 感谢 Magisk 作者 **topjohnwu** 和 Magisk 开源社区：本文使用的修补脚本和二进制都来自官方发布。
- 感谢 01.24 固件包的分享者与维护公开链接的网友，没有这份公开固件就无法救回和验证。
- 感谢所有在论坛、issue 里记录排错过程的网友，本文的不少坑是从他们的经验里整理出来的。
- 也感谢 CMCC／TCL／Qualcomm 工程工具的开发者。

## 来源

- 01.24 固件包（MEGA 公开链接）：`https://mega.nz/file/4TJg1TIb#ZitQJO4TgHkkNKmMWufTD-s3FyyG87bvqqM-iwU8xUU`
- Magisk 官方发布：`https://github.com/topjohnwu/Magisk/releases/tag/v31.1`

## 免责声明

本记录只用于相同机型的修复参考。刷机有风险，降级会清数据，操作前请自行备份并确认 Bootloader 状态。按本文操作造成的任何后果由操作者自行承担。
