# 错误码速查表

识别到错误码后优先查此表。每行明确了：需要从截图/告警中提取哪种 ID、执行哪个查数步骤，再给出处理方式。

## 使用说明

1. 匹配错误码 → 查「ID 类型」列，确认要从截图中提取哪种 ID
2. 执行「查数步骤」列对应的脚本或 SQL 模板
3. 结合查数结果输出诊断报告

---

## 登录绑定类（1xxx / 2xxx）

| 错误码 | 含义 | ID 类型 | 查数步骤 | 处理方式 |
|--------|------|---------|---------|---------|
| 1100 | 第三方账号已被其他账号绑定，无法用于当前临时账号绑定 | uid | `sql:account_bindings` — 查该 uid 的绑定记录，确认已绑定的三方账号 | 请玩家直接使用该三方账号登录，或换另一个三方账号绑定 |
| 2001 | 获取用户 Facebook UID 失败 | 无需查数 | 无 — 网络问题，无需查后台 | 可能是网络异常导致 Facebook 数据解析失败，让玩家重试；若持续失败检查 Facebook SDK 配置 |
| 2002 | 临时账号已绑定平台账号（邮箱） | uid | `sql:account_bindings` — 查该 uid 的 platform 绑定记录 | 请玩家直接使用邮箱账号登录，或换另一个邮箱绑定 |
| 2003 | 临时账号已绑定 Facebook 账号 | uid | `sql:account_bindings` — 查该 uid 的 fb 绑定记录 | 请玩家使用 FB 账号直接登录，或换另一个 FB 账号绑定 |
| 2004 | 临时账号已绑定 Google 账号 | uid | `sql:account_bindings` — 查该 uid 的 google 绑定记录 | 请玩家使用 Google 账号直接登录，或换另一个 Google 邮箱绑定 |
| 2005 | 临时账号已绑定 VK 账号 | uid | `sql:account_bindings` — 查该 uid 的 vk 绑定记录 | 请玩家使用 VK 账号直接登录，或换另一个 VK 账号绑定 |
| 2006 | 临时账号已绑定 Twitter 账号 | uid | `sql:account_bindings` — 查该 uid 的 twitter 绑定记录 | 请玩家使用推特账号直接登录，或换另一个推特账号绑定 |
| 2007 | 临时账号已绑定 Apple 账号 | uid | `sql:account_bindings` — 查该 uid 的 apple 绑定记录 | 请玩家使用 Apple 账号直接登录，或换另一个 Apple ID 绑定 |
| 2008 | 临时账号已绑定华为账号 | uid | `sql:account_bindings` — 查该 uid 的 huawei 绑定记录 | 请玩家使用华为账号直接登录，或换另一个华为账号绑定 |

---

## 退款封禁类（3xxx）

> 注意：3001/3002/3003 封禁维度不同，截图中需提取的 ID 也不同，不可混用。

| 错误码 | 含义 | 封禁维度 | ID 类型 | 查数步骤 | 处理方式 |
|--------|------|---------|---------|---------|---------|
| 3001 | 退款封禁 — 账号维度 | 用户账号本身被封 | **uid**（截图/告警中的 id 字段） | `query_account.py --uid <uid>` + `sql:risk_records` — 查账号封禁状态和退款触发记录 | 引导玩家登录官网补款解封：https://payment.acenetgamejp.com/replenishGoods；补款后等待 10 分钟 |
| 3002 | 退款封禁 — 设备维度（含 IP / DID） | 设备 ID、IP、DID 被封 | **device_id 或 IP 或 DID**（截图中的设备信息字段） | `sql:device_ban` — 按 device_id / IP / DID 查封禁记录 | 引导玩家登录官网补款解封；若换设备仍报 3002 则为 IP 封禁，需同时补款解除 IP 限制 |
| 3003 | 退款封禁 — 渠道账号维度（如 Apple appTransactionId） | 支付渠道交易 ID 被封 | **appTransactionId 或 order_id**（告警中的渠道交易字段） | `query_order.py --order-id <appTransactionId>` + `sql:orders` — 查该交易的退款记录 | 引导玩家登录官网补款解封；若为苹果退款需提供 App Store 订单截图 |

---

## 网络类

| 错误码 | 含义 | ID 类型 | 查数步骤 | 处理方式 |
|--------|------|---------|---------|---------|
| NETWORK_TIMEOUT | 请求超时 | 无需查数 | 无 — 客户端网络问题 | 超时阈值调整为 15s；增加指数退避重试（最多 3 次） |
| NETWORK_UNREACHABLE | 无网络 | 无需查数 | 无 | 提前检测网络状态，有网络再发起登录请求 |
| SSL_HANDSHAKE_FAILED | TLS 握手失败 | 无需查数 | 无 — 检查证书和代理 | 检查服务器证书有效期；确认设备无 VPN/抓包代理 |
| DNS_FAILED | DNS 解析失败 | 无需查数 | 无 | 检查设备 DNS 配置；海外区服考虑使用 IP 直连 fallback |

---

## SDK 初始化类

| 错误码 | 含义 | ID 类型 | 查数步骤 | 处理方式 |
|--------|------|---------|---------|---------|
| SDK_NOT_INIT | SDK 未初始化 | 无需查数 | 无 — 代码问题 | 确保 `init` 成功回调后再调用登录 |
| SDK_CONFIG_ERROR | SDK 配置错误 | 无需查数 | 无 — 配置检查 | 核对 AppID/AppKey/Bundle ID 与平台后台；确认环境（测试/生产）匹配 |
| SDK_VERSION_MISMATCH | SDK 版本不兼容 | 无需查数 | 无 — 升级 SDK | 升级 SDK 到服务端支持的最低版本 |

---

## 补充说明

- 如遇未收录的错误码，进入 SKILL.md 完整五步排查流程
- 新增错误码时，必须同时填写「ID 类型」和「查数步骤」两列，保持路由完整
- `sql:xxx` 表示使用 `scripts/sql_templates.sql` 中对应标题的查询模板
