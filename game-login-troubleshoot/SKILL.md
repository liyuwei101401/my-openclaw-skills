---
name: game-login-troubleshoot
description: 手游登录鉴权异常排查专家。适用于用户反馈登录失败、登录超时、鉴权异常、Token 失效、SDK 初始化报错、第三方登录（微信/Apple/Google/Facebook）失败、账号封禁误判、设备授权问题等场景。Use when the user asks about game login issues, auth errors, SDK login errors, token expiration, third-party login failures, or any mobile game authentication troubleshooting.
---

# 手游登录问题排查

本 Skill 使用 **ReAct 模式**（Thought → Action → Observation 循环）进行排查，每次行动前先推理，根据观察结果决定下一步，不做无意义的全量检查。

```mermaid
flowchart TD
    start[收到问题] --> loop1["循环 1: 输入解析 & 快速定位"]
    loop1 --> hasCode{有错误码?}
    hasCode -->|是| loop2["循环 2: 定向查数 (快速路径)"]
    hasCode -->|否| loop3["循环 3: 五步逐层排查"]
    loop2 --> enough{根因确认?}
    enough -->|是| loop5["循环 5: 输出诊断报告"]
    enough -->|否| loop4["循环 4: 追问补充信息"]
    loop3 --> found{定位根因?}
    found -->|是| loop5
    found -->|否| loop4
    loop4 --> loop1
```

---

## 循环 1：输入解析 & 快速定位

**Thought**: 分析已有输入，判断走快速路径还是通用路径。

**Action**:

- 若有**截图** → 识别截图中的错误码（数字码）或关键文案（"退款封禁"/"已绑定"/"数据采集错误"等）
- 若有**文字/告警** → 直接提取错误码字段（如 `errorCode:3002`）
- 若**信息不足** → 向用户追问，进入循环 4

**Observation & 路由**:

| 观察结果 | 下一步 |
|---------|-------|
| 识别到已知错误码 | → 循环 2（定向查数） |
| 识别到错误码但未收录 | → 循环 3（五步通用排查） |
| 无错误码，仅有现象描述 | → 循环 3（五步通用排查） |
| 信息完全不足 | → 循环 4（追问），再回到循环 1 |

---

## 循环 2：定向查数（快速路径）

**Thought**: 已知错误码，根据 [error-codes.md]({baseDir}/error-codes.md) 确定封禁维度 → 确定需要的 ID 类型 → 从输入中提取该 ID → 执行对应查询。

> 不同错误码需要的 ID 类型不同，不可混用：

| 错误码 | 封禁维度 | 需要提取的 ID | Action（执行哪个查询） |
|--------|---------|-------------|---------------------|
| 3001 | 账号 | uid | `python {baseDir}/scripts/query_account.py --uid <uid>` + `sql:risk_records` |
| 3002 | 设备/IP/DID | device_id 或 IP 或 DID | `sql:device_ban`（三个维度分别核查） |
| 3003 | 渠道交易 | appTransactionId | `python {baseDir}/scripts/query_order.py --order-id <id>` + `sql:orders` |
| 1100 / 2002~2008 | 账号绑定 | uid | `sql:account_bindings` |
| 2001 / 网络类 / SDK类 | 无需查数 | — | 直接按 {baseDir}/error-codes.md 处理方式操作 |

**Observation & 路由**:

- 查询结果**确认根因** → 循环 5（输出报告）
- 查询结果**需要追加查询**（如既封账号又封设备）→ 再执行一次 Action
- 查询**无数据 / 结果异常** → 重新 Thought，考虑是否 ID 类型取错，或进入循环 3 补充排查

> 使用脚本前，需在脚本顶部配置区填写 `BASE_URL` 和 `API_KEY`（或设置同名环境变量）。详细 SQL 模板见 [scripts/sql_templates.sql]({baseDir}/scripts/sql_templates.sql)。

---

## 循环 3：五步逐层排查（通用路径）

无错误码时，或循环 2 无法定位时触发。**每一步都是独立的 T-A-O 循环，卡住即停，不强制走完所有步骤。**

```mermaid
flowchart TD
    s1["Step 1: 收集基础信息\n平台 / 登录方式 / 错误码 / SDK版本 / 复现率"]
    s2["Step 2: 网络层\n设备联网 / 接口可达 / 无代理VPN / DNS正常"]
    s3["Step 3: 账号鉴权层\nToken有效 / 账号未封 / 三方授权未撤销 / 无互踢"]
    s4["Step 4: SDK层\n初始化完成 / 配置正确 / 回调处理\niOS: BundleID + UniversalLinks\nAndroid: SHA1签名 + ProGuard"]
    s5["Step 5: 服务端层\nHTTP状态码 / 日志 / 限流 / 风控 / 第三方服务状态"]

    s1 --> s2
    s2 --> netOk{网络正常?}
    netOk -->|否| rNet["根因: 网络层\n修复网络问题"]
    netOk -->|是| s3
    s3 --> authOk{鉴权正常?}
    authOk -->|否| rAuth["根因: 鉴权层\n刷新Token / 解封 / 重新授权"]
    authOk -->|是| s4
    s4 --> sdkOk{SDK正常?}
    sdkOk -->|否| rSdk["根因: SDK层\n修复配置或回调"]
    sdkOk -->|是| s5
    s5 --> srvOk{服务端正常?}
    srvOk -->|否| rSrv["根因: 服务端层\n修复接口/限流/依赖服务"]
    srvOk -->|是| rUnknown["根因未定位\n进入循环 4 追问"]

    rNet --> finalReport[输出诊断报告]
    rAuth --> finalReport
    rSdk --> finalReport
    rSrv --> finalReport
    rUnknown --> finalReport
```

### Step 1：收集基础信息

**Thought**: 当前信息是否足够判断问题层级？

**Action**: 向用户确认缺失项：
- 平台：iOS / Android
- 登录方式：游客 / 账号密码 / Apple / Google / Facebook / VK / 自定义
- 错误表现：错误码、错误提示文案、日志片段
- SDK 版本及接入方式（Unity / 原生 / Cocos）
- 问题复现率：必现 / 偶现，特定机型或系统版本

**Observation**: 信息齐全 → 进入 Step 2；仍不足 → 循环 4

### Step 2：网络层

**Thought**: 问题是否出在网络层？登录请求能否到达服务端？

**Action**:
- 确认设备是否能正常访问外网
- 确认登录接口是否可达（`curl` 或抓包工具）
- 排查代理、VPN、防火墙拦截
- 检查 DNS 解析（海外区服尤其注意）
- 确认超时阈值 ≥ 10s

**Observation**: 异常 → 根因定位为网络层，进入循环 5；正常 → Step 3

### Step 3：账号/鉴权层

**Thought**: 网络正常，问题是否出在鉴权上？Token 或账号状态是否异常？

**Action**:
- 检查 Access Token `exp` 字段与服务器时间差（允许 ±60s）
- 确认 Refresh Token 存在且有效
- 查后台确认账号是否被封禁/冻结
- 确认第三方平台授权未被用户撤销（Apple / 微信设置中确认）
- 排查多端互踢逻辑误触发

**Observation**: 异常 → 根因定位为鉴权层，进入循环 5；正常 → Step 4

### Step 4：客户端 SDK 层

**Thought**: 鉴权正常，问题是否出在客户端 SDK 配置或初始化上？

**Action**:
- 确认 SDK `init` 回调成功后才调用登录
- 核查包名/Bundle ID 与平台后台一致
- 检查 AppID / AppKey 是否与当前环境（测试/生产）匹配
- iOS：Universal Links / URL Scheme 是否在 `Info.plist` 注册
- Android：SHA1 签名是否在微信/Google 后台注册（debug 与 release 不同）
- 确认回调（onSuccess / onFail / onCancel）正确处理且在主线程

**Observation**: 异常 → 根因定位为 SDK 层，进入循环 5；正常 → Step 5

### Step 5：服务端层

**Thought**: 客户端正常，问题是否出在服务端接口或依赖服务上？

**Action**:
- 检查登录接口 HTTP 状态码和响应 body 中的业务错误码
- 查服务端日志确认请求是否到达
- 检查是否触发限流（Rate Limiting）或风控策略
- 确认第三方服务状态（微信开放平台 / Apple ID 服务 / Google Play）

**Observation**: 异常 → 根因定位为服务端层，进入循环 5；正常 → 循环 4 追问

---

## 循环 4：追问补充信息

当 Observation 信息不足，无法判断下一步时触发。

**Thought**: 当前哪些信息缺失？最关键的缺口是什么？

**Action**: 向用户追问**最关键的一项**（不要一次问太多）：

- 完整的错误码 / 日志片段
- 问题在哪个操作步骤触发（点击登录？启动 App？）
- 是否所有用户都受影响，还是特定用户/设备/地区
- 是否最近有版本更新或配置变更

**Observation**: 获得补充信息 → 回到循环 1 重新分析

---

## 循环 5：输出诊断报告

**Thought**: 根因已定位，整理结论。

**Action**: 按以下模板输出：

```
## 登录问题诊断报告

**问题描述**: [一句话描述现象]

**根因定位**: [网络层 / 鉴权层 / SDK层 / 服务端层 / 错误码 3xxx/2xxx]

**根因详情**: [具体原因说明，引用查数结果或检查结论]

**修复建议**:
1. [具体操作步骤]
2. [具体操作步骤]

**验证方法**: [如何确认问题已修复]
```

**Observation**:
- 用户确认已修复 → 结束
- 用户反馈未解决 → Thought 重新评估，回到循环 3 或循环 4

---

## 扩展资源

- 错误码速查表（含 ID 类型和查数步骤）[error-codes.md]({baseDir}/error-codes.md)
- 详细排查项 [checklist.md]({baseDir}/checklist.md)
- 典型案例 [examples.md]({baseDir}/examples.md)
- 查数脚本 [{baseDir}/scripts/]({baseDir}/scripts/)
