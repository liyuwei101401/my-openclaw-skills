# 手游登录问题详细排查清单

## 网络层

### 基础连通性
- [ ] 设备可访问外网（浏览器打开任意网页验证）
- [ ] 登录域名可解析（`nslookup login.yourgame.com`）
- [ ] 登录接口 HTTPS 握手正常（抓包确认 TLS 无报错）
- [ ] 接口响应时间 < 超时阈值（建议 10s，弱网场景建议 15s）

### 代理 / VPN / 防火墙
- [ ] 设备未开启 VPN 或代理（系统设置 > WiFi > 代理）
- [ ] 企业网络/学校网络未屏蔽游戏域名
- [ ] 海外区服确认 CDN 或加速节点正常

### 重试策略
- [ ] 登录失败后有指数退避重试逻辑
- [ ] 重试次数上限已配置（避免无限重试打爆服务端）

---

## 账号 / 鉴权层

### Token 状态
- [ ] Access Token `exp` 字段未过期（与服务器时间对齐，允许 ±60s 误差）
- [ ] Refresh Token 存在且有效
- [ ] 本地存储的 Token 未被清除（卸载重装、清缓存场景）
- [ ] Token 签名密钥（Secret）服务端未轮换导致旧 Token 失效

### 账号状态
- [ ] 账号未被封禁（后台管理系统核查）
- [ ] 账号未处于冻结/实名认证待审核状态
- [ ] 账号未因异常行为触发风控临时锁定

### 第三方授权
- [ ] 微信：用户未在微信 > 授权管理中取消授权
- [ ] Apple：用户未在 iOS 设置 > Apple ID > 使用 Apple 登录中撤销
- [ ] Google：用户账号正常，未被 Google 限制
- [ ] 第三方平台 AccessToken 未过期（通常有效期 2h）

### 多端互踢
- [ ] 确认是否有单设备登录限制（互踢逻辑）
- [ ] 被踢出后客户端是否正确处理重新登录流程

---

## 客户端 SDK 层

### 初始化
- [ ] SDK `init` 方法已在登录前调用，且回调成功
- [ ] AppID / GameID / AppKey 等配置参数与环境（测试/生产）匹配
- [ ] SDK 未在主线程之外调用初始化（UI 线程安全问题）

### iOS 特有
- [ ] Bundle ID 与苹果开发者后台一致
- [ ] Universal Links 已正确配置（用于微信/第三方回调）
- [ ] URL Scheme 已在 `Info.plist` 注册
- [ ] `application(_:open:options:)` 或 `application(_:continue:restorationHandler:)` 中已转发 URL
- [ ] Apple Sign In Capability 已在 Xcode 开启
- [ ] 证书 & Provisioning Profile 未过期

### Android 特有
- [ ] 包名（Package Name）与微信/Google 开放平台后台一致
- [ ] 签名 SHA1/SHA256 已在微信/Google 后台注册（注意 debug 与 release 签名不同）
- [ ] `AndroidManifest.xml` 中 `WXEntryActivity` / 回调 Activity 已注册
- [ ] `onActivityResult` 已正确传递给 SDK
- [ ] 混淆规则（ProGuard/R8）未混淆 SDK 类

### 回调处理
- [ ] `onLoginSuccess` 回调中正确保存 Token
- [ ] `onLoginFail` 回调中记录错误码并给用户提示
- [ ] `onLoginCancel` 回调中区分用户主动取消与系统取消
- [ ] 回调未在错误线程操作 UI（需切回主线程）

---

## 服务端层

### 接口响应
- [ ] HTTP 状态码：200（业务成功）/ 4xx（客户端问题）/ 5xx（服务端问题）
- [ ] 响应 body 中包含可读的业务错误码和描述
- [ ] 接口文档中错误码列表是否有对应说明

### 服务端日志
- [ ] 日志中是否有对应请求记录（排查请求是否到达服务端）
- [ ] 日志中鉴权失败原因（Token 无效/过期/签名错误）
- [ ] 第三方验签请求（微信/Apple）日志是否正常

### 限流 / 风控
- [ ] 同一账号/IP 短时间内请求次数未超过限流阈值
- [ ] 风控系统（设备指纹/行为分析）未误判
- [ ] 灰度发布/AB 实验是否影响部分用户登录流程

### 第三方服务依赖
- [ ] 微信开放平台状态正常（https://open.weixin.qq.com/）
- [ ] Apple ID 服务状态正常（https://www.apple.com/cn/support/systemstatus/）
- [ ] Google Play 服务状态正常（https://status.cloud.google.com/）

---

## 设备权限（仅部分登录方式需要）

- [ ] 通知权限（部分游戏登录需推送验证码）
- [ ] 存储权限（写入登录缓存文件）
- [ ] 网络权限（Android `INTERNET` 权限已声明）
- [ ] 获取设备信息权限（设备指纹登录）
