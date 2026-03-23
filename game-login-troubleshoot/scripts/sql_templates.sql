-- ============================================================
-- 手游登录问题排查 - 常用 SQL 查询模板
-- 使用方式：将对应 SQL 复制到数据库工具中执行，替换 ? 占位符
-- 数据库：MySQL（兼容大多数语法，部分函数如需适配请自行调整）
-- ============================================================


-- ────────────────────────────────────────────────────────────
-- 1. 账号基本状态查询
-- ────────────────────────────────────────────────────────────

-- 查单个账号状态
SELECT
    uid,
    status,           -- normal / banned / frozen / reviewing
    ban_reason,
    ban_expire_time,
    register_time,
    last_login_time,
    last_login_platform,
    last_device_id,
    risk_level
FROM users
WHERE uid = ?;        -- 替换为实际 UID


-- 批量查多个账号
SELECT uid, status, ban_reason, ban_expire_time
FROM users
WHERE uid IN (?, ?, ?)   -- 替换为多个 UID
ORDER BY uid;


-- 查最近 N 天内注册且当前封禁的账号（用于批量核查）
SELECT uid, status, ban_reason, ban_expire_time, register_time
FROM users
WHERE status = 'banned'
  AND register_time >= DATE_SUB(NOW(), INTERVAL 7 DAY)
ORDER BY register_time DESC
LIMIT 100;


-- ────────────────────────────────────────────────────────────
-- 2. 登录日志查询
-- ────────────────────────────────────────────────────────────

-- 查账号最近 N 次登录记录
SELECT
    uid,
    login_time,
    platform,         -- apple / google / wechat / guest / password
    device_id,
    device_model,
    os_version,
    ip_address,
    result,           -- success / fail
    error_code,
    error_msg
FROM login_logs
WHERE uid = ?         -- 替换为实际 UID
ORDER BY login_time DESC
LIMIT 20;


-- 查某时间段内登录失败的记录（用于排查必现/偶现问题）
SELECT
    uid,
    login_time,
    platform,
    error_code,
    error_msg,
    ip_address,
    device_id
FROM login_logs
WHERE uid = ?
  AND result = 'fail'
  AND login_time >= DATE_SUB(NOW(), INTERVAL ? DAY)   -- 替换天数
ORDER BY login_time DESC;


-- 查同一设备上登录过的所有账号（用于多账号共设备排查）
SELECT DISTINCT uid, last_login_time, last_login_platform
FROM users
WHERE last_device_id = ?   -- 替换为设备 ID
ORDER BY last_login_time DESC;


-- ────────────────────────────────────────────────────────────
-- 3. 支付/退款记录查询
-- ────────────────────────────────────────────────────────────

-- 查账号所有支付记录
SELECT
    order_id,
    uid,
    amount,
    currency,
    platform,         -- appstore / googleplay / wechat / alipay
    status,           -- success / pending / failed
    refund_status,    -- none / pending / refunded / rejected
    pay_time,
    refund_time,
    refund_amount
FROM orders
WHERE uid = ?         -- 替换为实际 UID
ORDER BY pay_time DESC
LIMIT 50;


-- 查账号退款记录（用于排查 3002 错误）
SELECT
    order_id,
    amount,
    currency,
    platform,
    pay_time,
    refund_time,
    refund_amount,
    refund_reason
FROM orders
WHERE uid = ?
  AND refund_status = 'refunded'
ORDER BY refund_time DESC;


-- 通过订单号精确查询
SELECT
    order_id,
    uid,
    amount,
    currency,
    platform,
    status,
    refund_status,
    pay_time,
    refund_time,
    refund_amount
FROM orders
WHERE order_id = ?;   -- 替换为实际订单号


-- 查某时间段内有退款行为的账号列表（用于批量风控核查）
SELECT uid, COUNT(*) AS refund_count, SUM(refund_amount) AS total_refund
FROM orders
WHERE refund_status = 'refunded'
  AND refund_time >= DATE_SUB(NOW(), INTERVAL 30 DAY)
GROUP BY uid
HAVING refund_count >= 1
ORDER BY refund_count DESC
LIMIT 100;


-- ────────────────────────────────────────────────────────────
-- 4. Token / 鉴权记录查询
-- ────────────────────────────────────────────────────────────

-- 查账号当前有效 Token（用于排查 Token 过期问题）
SELECT
    uid,
    token_type,       -- access / refresh
    issued_at,
    expire_at,
    is_revoked,
    revoke_reason
FROM auth_tokens
WHERE uid = ?
  AND is_revoked = 0
  AND expire_at > NOW()
ORDER BY issued_at DESC;


-- 查最近的 Token 吊销记录
SELECT uid, token_type, issued_at, expire_at, revoke_time, revoke_reason
FROM auth_tokens
WHERE uid = ?
  AND is_revoked = 1
ORDER BY revoke_time DESC
LIMIT 10;


-- ────────────────────────────────────────────────────────────
-- 5. 风控记录查询
-- ────────────────────────────────────────────────────────────

-- 查账号风控拦截记录
SELECT
    uid,
    trigger_time,
    risk_type,        -- refund / multi_device / abnormal_behavior / ip_risk
    risk_level,       -- low / medium / high
    action_taken,     -- warn / limit / ban
    detail
FROM risk_records
WHERE uid = ?
ORDER BY trigger_time DESC
LIMIT 20;


-- 查同一 IP 下的风控事件（用于排查 IP 封禁误伤）
SELECT uid, trigger_time, risk_type, risk_level, action_taken
FROM risk_records
WHERE ip_address = ?  -- 替换为 IP 地址
  AND trigger_time >= DATE_SUB(NOW(), INTERVAL 7 DAY)
ORDER BY trigger_time DESC;


-- ────────────────────────────────────────────────────────────
-- 6. 设备封禁记录查询（对应错误码 3002）
-- 3002 封禁维度为设备，需用 device_id / DID / IP 查询，不能用 uid
-- ────────────────────────────────────────────────────────────

-- 按 device_id 查封禁记录
SELECT
    device_id,
    ban_reason,
    ban_type,         -- device / ip / did
    ban_time,
    ban_expire_time,
    refund_order_id,  -- 触发封禁的退款订单
    operator,
    note
FROM device_ban
WHERE device_id = ?   -- 替换为设备 ID（截图/告警中的 device_id 字段）
ORDER BY ban_time DESC;


-- 按 DID（设备唯一标识）查封禁记录
SELECT
    did,
    ban_reason,
    ban_type,
    ban_time,
    ban_expire_time,
    refund_order_id
FROM device_ban
WHERE did = ?         -- 替换为 DID（截图/告警中的 did 字段）
ORDER BY ban_time DESC;


-- 按 IP 查封禁记录（用于排查 IP 维度的 3002）
SELECT
    ip_address,
    ban_reason,
    ban_type,
    ban_time,
    ban_expire_time,
    affected_uid_count  -- 该 IP 下受影响的账号数
FROM device_ban
WHERE ip_address = ?  -- 替换为 IP 地址（截图/告警中的 ip 字段）
ORDER BY ban_time DESC;


-- 查某 uid 关联的所有设备封禁记录（用于判断是否需要同时解封设备）
SELECT
    d.device_id,
    d.did,
    d.ip_address,
    d.ban_type,
    d.ban_reason,
    d.ban_time,
    d.ban_expire_time
FROM device_ban d
JOIN user_devices ud ON ud.device_id = d.device_id
WHERE ud.uid = ?      -- 替换为用户 UID
ORDER BY d.ban_time DESC;


-- ────────────────────────────────────────────────────────────
-- 7. 账号绑定记录查询（对应错误码 2002~2008）
-- 2xxx 绑定冲突错误需用 uid 查 account_bindings 表，确认已绑定的三方账号
-- ────────────────────────────────────────────────────────────

-- 查某 uid 的全部绑定记录
SELECT
    uid,
    platform,         -- platform / facebook / google / vk / twitter / apple / huawei
    platform_account_id,
    platform_email,
    bind_time,
    is_active,
    unbind_time
FROM account_bindings
WHERE uid = ?         -- 替换为用户 UID
ORDER BY bind_time DESC;


-- 查某三方账号（如 Facebook UID）被绑定到哪个游戏账号
SELECT
    uid,
    platform,
    platform_account_id,
    bind_time,
    is_active
FROM account_bindings
WHERE platform = ?                -- 替换为平台名：facebook / google / apple / vk / twitter / huawei
  AND platform_account_id = ?     -- 替换为对应平台的账号 ID
ORDER BY bind_time DESC;


-- 查某 uid 的活跃绑定数量（用于判断是否达到绑定上限）
SELECT platform, COUNT(*) AS bind_count
FROM account_bindings
WHERE uid = ?
  AND is_active = 1
GROUP BY platform;


-- 查已被多个 uid 绑定的异常三方账号（用于排查绑定冲突根因）
SELECT
    platform,
    platform_account_id,
    COUNT(DISTINCT uid) AS bound_uid_count,
    GROUP_CONCAT(uid ORDER BY bind_time) AS uid_list
FROM account_bindings
WHERE platform = ?                -- 替换为平台名
  AND platform_account_id = ?     -- 替换为三方账号 ID
GROUP BY platform, platform_account_id
HAVING bound_uid_count > 1;
