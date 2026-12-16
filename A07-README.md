# 长安启源 A07 × CarWithin（ICCOA CarLink 适配版）使用说明

本工程 = **CarWithin v1.1.0（上游提交 `a4c926f`）** + 适配仓库 `GongYuanQiang/CarWithin-A07-Adaptation` 的补丁，目标是让 **同一台 iPhone 上运行的本机 CarPlay** 画面经由 **A07 原车 ICCOA CarLink** 投到车机。车机无需装任何 APK，也不需要第二台安卓手机。

## 已完成的整合内容

| 项目 | 状态 |
| --- | --- |
| `materials/A07核心适配.patch`（42 个文件） | 已干净应用，45 个业务文件与仓库 `source-reference` 快照**逐字节一致** |
| `materials/工具链兼容参考.patch`（`NinebotVehicleKeyStore.swift` 闭包编译兼容） | 已应用，避免较新 Xcode 推断超时 |
| `materials/可选WiFi诊断增量.patch`（0.2.20 诊断） | 未应用，保持 0.2.17 稳定基线，需要时自行 `git apply` |
| `App/Info.plist` | 改名为 `QiYuan Link`、版本 `0.2.17 (21)`、URL Scheme `qiyuanlink`，并加 `QiYuanLinkDevelopmentBuild=true`（避免弹上游更新提示） |
| `App/CarWithinA07.entitlements` | 合并 `wifi-info` + `HotspotConfiguration`（付费账号可自动入网；免费账号签字时若报权限错误，可改用 `App/TDSCarKit.entitlements`） |
| `.github/workflows/ios.yml` | 云端 macOS 编译未签名 IPA（不含 MFi 身份，身份只在本地注入） |

> 补丁里 `App/Info.plist`、`App/AppDelegate.swift`、`QiYuanLink.entitlements` 在适配仓库中只是"参考元数据"，未随补丁下发；本工程按参考值手工对齐了必要的键。

## 为什么需要你自己完成 3 个步骤

1. **编译 IPA 需要 macOS + Xcode**，当前电脑是 Windows，无法本地编译 → 用 GitHub Actions 的 macOS 机器免费编译（或借一台 Mac）。
2. **本机 CarPlay 需要有效的 MFi 配件身份**（`certificate.p7b`、`leaf.cer`、`private.x963`）。适配仓库不提供。官方 `CarWithin-1.1.0-unsigned.ipa` 的 `Payload/TDSCarKit.app/` 根目录自带这套身份资源，本仓库已把它提取到工作区 `identity/` 目录（**已被 `.gitignore` 忽略，不会进 Git**）。
3. **iOS 安装需要 Apple 签名**，用你自己的 Apple ID 通过 Sideloadly / 爱思助手 / AltStore 签名。

---

## 第一步：编译未签名 IPA

### 方式 A：GitHub Actions（推荐，无需 Mac）

1. 在 GitHub 新建一个仓库（Public 最省事，免费额度无限；Private 也可，macOS 分钟数按 10 倍计）。
2. 把本目录 `CarWithin-A07/` 推上去：

```bash
cd CarWithin-A07
git init -b main
git add .
git commit -m "CarWithin v1.1.0 + A07 ICCOA CarLink adaptation"
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```

3. 打开仓库 **Actions → A07 iOS build → Run workflow**，等约 10–20 分钟。
4. 在本次运行页面底部下载附件 **`QiYuanLink-iOS-unsigned`**，解压得到 `QiYuanLink-unsigned.ipa`。

### 方式 B：自己的 Mac

需要 Xcode、Rust 工具链（`rustup`）。

```bash
cd CarWithin-A07
rustup target add aarch64-apple-ios
bash Tools/build_carlink_direct.sh
python3 Tools/generate_project.py
xcodebuild -project TDSCarKit.xcodeproj -scheme TDSCarKit \
  -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' \
  -derivedDataPath build/ios CODE_SIGNING_ALLOWED=NO
mkdir -p build/package/Payload
cp -R build/ios/Build/Products/Release-iphoneos/TDSCarKit.app build/package/Payload/
(cd build/package && zip -qr ../QiYuanLink-unsigned.ipa Payload)
```

---

## 第二步：注入 MFi 身份（在 Windows 本机即可）

把下载的 `QiYuanLink-unsigned.ipa` 放到任意目录，执行：

```powershell
python CarWithin-A07\scripts\inject_identity.py QiYuanLink-unsigned.ipa identity
```

生成 `QiYuanLink-unsigned-a07.ipa`（已包含 `certificate.p7b / leaf.cer / private.x963`）。也可以直接把 IPA 丢进工作区，让助手代跑。

> 身份文件只留在本机，**不要提交到 GitHub 仓库或发给别人**。

---

## 第三步：签名并安装到 iPhone

1. Windows 安装 [Sideloadly](https://sideloadly.io/)（或爱思助手），连接 iPhone。
2. 选择 `QiYuanLink-unsigned-a07.ipa`，填入自己的 Apple ID，Bundle ID 可用默认的 `org.gongyuanqiang.QiYuanLink`（冲突时改成 `com.<你的名字>.qiyuanlink`）。
3. 开始签名安装。首次需要在 iPhone **设置 → 通用 → VPN与设备管理** 信任开发者证书；iOS 16+ 需在 **设置 → 隐私与安全性 → 开发者模式** 打开并重启。
4. 免费 Apple ID 有效期 7 天、最多 3 个自签 App，到期重签即可（同一 Bundle ID 覆盖安装可保留 App 数据）。
5. 打开 App 后**先允许：蓝牙、本地网络、定位**（定位未授权时唤醒 Siri 曾导致崩溃）。

---

## 第四步：车机热点名称（重点，做一次即可）

A07 默认每轮协商都会把车机热点临时改成一个 `DIRECT-ICCOA-…` 名字，退出后恢复成 `A07`，导致下次连接又变。

- 在车机热点设置里，手动把热点名改成 **此前实际协商出来的完整 `DIRECT-ICCOA-…` 名称**并保存，以后保持不改回。
- 首次不知道名字时，先按下面流程走一遍，在 App 返回的本轮 Wi-Fi 名称里记下完整名字，再去车机里改。

---

## 第五步：连接 A07 的 ICCOA CarLink

**首次连接**

1. 车辆停稳，打开车机 **ICCOA CarLink** 等待连接页面（页面会显示六位连接码）。
2. iPhone 打开 QiYuan Link → **设置 → 当前输出 → CarLink（实验）**。
3. 点击主界面 CarLink 卡片的 **「发现并连接车机」**，用默认的「热点请求／先请求」流程扫描，选择车机候选（未广播名称时可能显示未命名设备；蓝牙名称 `A07` 仅辅助辨认）。
4. 选中后**先输入车机当前显示的六位连接码**，再等 App 发起连接并协商网络。不要复用旧码/截图里的码。
5. 等 App 返回本轮 Wi-Fi 名称和密码：
   - 付费签名 / 有 `HotspotConfiguration` 权限：按系统提示允许自动加入；
   - 免费签名：复制本轮密码 → 去 iPhone **设置 → Wi-Fi** 手动加入**本轮显示的那个网络** → 回到 App 点 **「确认已加入本页 Wi-Fi 并继续」**。
6. 等待认证和媒体启动，出现 iOS 的 CarPlay 系统提示按需允许。
7. 车机显示已连接后，**在车机上手动点一下投屏/手机应用图标**才能进入 CarPlay 画面（自动进入尚不可靠）。

**再次连接**：保留车机热点名、App 数据和配对记录，打开车机 CarLink 页面，按上面流程再连；已有信任记录可免输码（车机仍要求时按提示输入）。退出时优先用 App 的停止入口，等旧会话释放后再发起下一轮。

---

## 实测结果与已知限制（来自适配仓库，iPhone 16 Pro / iOS 26.5 / 车机 2.3）

- 已验证能出画、铺满投屏区域；切换手机相机后本轮连接保持。
- 输出固定 **1280×640 / 30 FPS / H.264 受限 Baseline**（约 8 Mbps），车机物理屏 2560×1600，画面是放大显示，**清晰度有限**；2K 未验证。
- 需要手动点车机投屏图标；重连、热点复用、长时间后台仍需更多实车验证。
- 触控、音频/通话、方向盘按键没有逐项验收；声音走 iPhone 当前音频路由（蓝牙）。
- 0.2.18 的自动分辨率/边距实验导致黑屏，已撤回，不在本工程中。
- 车机系统 2.3 是车机版本号，不是 ICCOA CarLink 应用版本；其他车机版本需自行验证。

## 排障速查

| 现象 | 处理 |
| --- | --- |
| App 提示尚未导入有效 MFi 身份 / 点启动无反应 | IPA 没注入身份，重做第二步 |
| 一直停在「正在连接 CarPlay」 | 核对所连 Wi-Fi 与本轮网络名称/密码一致；开关一次 iPhone Wi-Fi；检查本地网络权限 |
| 扫描不到车机 | 确认车机停在 ICCOA CarLink 页面；重新扫描；确认蓝牙已授权 |
| 连上了但车机"暂无手机应用"/没画面 | 在车机上点投屏应用图标；仍不行则停止后重连；导出 App 日志再排查 |
| 签名时报 entitlement 不支持 `HotspotConfiguration` | 改用 `App/TDSCarKit.entitlements`（仅 wifi-info）重新走第一步，然后手动加入 Wi-Fi |

## 参考

- 适配仓库：https://github.com/GongYuanQiang/CarWithin-A07-Adaptation （已停止维护，资料留存）
- 上游：https://github.com/xmz28/CarWithin （v1.1.0）
- 协议与媒体：OpenXPlay-Stream，固定提交 `5bedbd0713d6262c6f58cdbb75e31c2aaca2b598`
