# 典型登录问题案例

---

## 案例 1：Token 过期导致登录失败

**现象**: 用户首次登录成功，游戏运行一段时间后重启，提示"登录失败，请重试"。

**错误码**: `AUTH_401` / `token_expired`

**根因**: Access Token 有效期已过（通常 2h），客户端未实现 Token 刷新逻辑，直接用旧 Token 请求登录接口被服务端拒绝。

**修复方案**:
1. 登录接口返回 401 时，使用 Refresh Token 调用 `/auth/refresh` 接口获取新 Token
2. 若 Refresh Token 也过期，引导用户重新登录
3. 本地持久化存储 Token 时记录过期时间，每次使用前校验

**验证**: 模拟 Token 过期场景（修改本地 Token 的 `exp` 字段），确认自动刷新并重新登录成功。

---

## 案例 2：网络超时/弱网环境登录失败

**现象**: 地铁、电梯等弱网场景下，登录请求长时间转圈最终提示"网络异常"。

**错误码**: `NETWORK_TIMEOUT` / 无错误码（接口未返回）

**根因**:
- 登录接口超时阈值设置过短（如 5s），弱网下无法在此时间内完成握手
- 未实现重试机制，单次超时直接报错

**修复方案**:
1. 将登录接口超时阈值调整为 15s（弱网场景）
2. 实现指数退避重试：第 1 次失败后等 1s 重试，第 2 次等 2s，最多重试 3 次
3. 增加网络状态检测，无网络时提前提示而非等待超时
4. 使用 CDN/就近接入节点降低延迟

**验证**: 使用 Charles 或 Network Link Conditioner 模拟弱网（带宽 256kbps，丢包 10%），确认登录成功率提升。

---

## 案例 3：微信登录回调未触发（Android）

**现象**: 点击微信登录后，微信授权界面正常显示并点击同意，但跳回游戏后登录流程无响应，卡在加载状态。

**错误码**: 无（回调未触发）

**根因**:
- `AndroidManifest.xml` 中 `WXEntryActivity` 路径错误，应为 `{packageName}.wxapi.WXEntryActivity`
- 混淆规则将 `WXEntryActivity` 类名混淆，导致微信无法调起

**修复方案**:
1. 确认 `WXEntryActivity` 路径：`com.yourgame.wxapi.WXEntryActivity`
2. ProGuard 规则添加：
   ```
   -keep class com.yourgame.wxapi.** { *; }
   -keep class com.tencent.mm.opensdk.** { *; }
   ```
3. 确认 `onActivityResult` 已在主 Activity 中调用 `api.handleIntent(intent, iwxapiEventHandler)`

**验证**: 安装 release 包（非 debug），完整走一次微信登录授权流程，确认回调正常触发。

---

## 案例 4：Apple Sign In 在 iOS 16+ 失败

**现象**: 使用 Apple 登录时，弹出 Apple 授权界面后直接报错关闭，未进入登录流程。

**错误码**: `1000` (ASAuthorizationError.unknown) / `1001` (ASAuthorizationError.canceled)

**根因**:
- Xcode 工程未开启 "Sign In with Apple" Capability
- `Info.plist` 中缺少 `NSFaceIDUsageDescription`（部分机型 Face ID 验证 Apple ID 时需要）
- 未在 `application(_:didFinishLaunchingWithOptions:)` 中注册 credential 状态变化监听

**修复方案**:
1. Xcode > Target > Signing & Capabilities > 添加 "Sign In with Apple"
2. `Info.plist` 添加 `NSFaceIDUsageDescription`
3. 应用启动时检查 Apple credential 状态：
   ```swift
   ASAuthorizationAppleIDProvider().getCredentialState(forUserID: savedUserID) { state, _ in
       // .authorized / .revoked / .notFound
   }
   ```

**验证**: 真机（非模拟器）完整测试 Apple 登录流程，包括首次授权和二次静默登录。

---

## 案例 5：账号被风控误封导致无法登录

**现象**: 特定用户反馈登录时提示"账号异常，请联系客服"，但用户本人未违规。

**错误码**: `ACCOUNT_BANNED` / `RISK_CONTROL_BLOCKED`

**根因**: 风控系统将用户行为（如短时间多次登录失败、使用模拟器/改机工具、IP 异常）识别为风险账号，触发临时封禁。

**修复方案**:
1. 后台管理系统核查账号封禁记录和原因
2. 若为误判，手动解封并添加白名单
3. 优化风控规则，增加人工审核环节而非直接封号
4. 错误提示区分"永久封禁"和"临时风控限制"，后者显示解封时间

**验证**: 解封后通知用户重试，确认登录成功；复盘风控规则减少误判率。

---

## 案例 6：切换账号后登录状态混乱

**现象**: 用户 A 登出后，用户 B 登录游戏，但游戏内仍显示用户 A 的数据。

**错误码**: 无（功能异常非报错）

**根因**: 登出时未清除本地缓存的 Token 和用户数据，新用户登录时读取了旧缓存。

**修复方案**:
1. 登出接口调用成功后，清除本地存储的 Token、UserID、角色缓存
2. 登录成功后强制刷新用户数据，不依赖本地缓存
3. 多账号切换时使用不同的 key 存储各账号数据（以 UserID 为命名空间）

**验证**: A 登录 > 进入游戏 > 登出 > B 登录，确认 B 看到自己的数据；重复切换 5 次以上确认无数据混淆。


## 案例 7：登陆失败，提示3002

**现象**: 用户不管什么登陆方式，都提示登录失败，提示码包含3002。

**错误码**: `3002` 

**根因**: 玩家可能因为当前设备或者当前的用户ID或者因为当前使用的设备登陆的AppleID有恶意退款过，因此被系统判定为恶意退款玩家，因此被限制等级。

**修复方案**:
1. 遇到登陆失败code3002，请检查自己的退款过往使
2. 确定有退款行为，请使用退款过的账号登录官方补款入口进行补款：https://payment.acenetgamejp.com/replenishGoods
3. 补款成功后有10分钟延迟，请在10分钟后尝试登录
4. 如果登录失败请找人工客服
5.如果确认自己没有退款行为，请联系人工客服

---
