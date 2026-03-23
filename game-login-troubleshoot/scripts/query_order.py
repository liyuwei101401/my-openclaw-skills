#!/usr/bin/env python3
"""
查询支付/退款记录脚本
用法: python scripts/query_order.py --uid <UID> [--days 30] [--order-id <ORDER_ID>] [--env prod|test]

使用前在下方配置区填写 BASE_URL 和 API_KEY，
或通过环境变量 GAME_API_BASE_URL / GAME_API_KEY 传入（推荐）。
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime

# ── 配置区 ────────────────────────────────────────────────────────────────────
BASE_URL = os.environ.get("GAME_API_BASE_URL", "https://api.yourgame.com")
API_KEY  = os.environ.get("GAME_API_KEY", "YOUR_API_KEY_HERE")
TIMEOUT  = 10  # 秒
# ─────────────────────────────────────────────────────────────────────────────


def query_orders_by_uid(uid: str, days: int, env: str) -> dict:
    params = urllib.parse.urlencode({"uid": uid, "days": days, "env": env})
    url = f"{BASE_URL}/admin/orders?{params}"
    return _request(url)


def query_order_by_id(order_id: str, env: str) -> dict:
    params = urllib.parse.urlencode({"env": env})
    url = f"{BASE_URL}/admin/orders/{order_id}?{params}"
    return _request(url)


def _request(url: str) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"[HTTP {e.code}] {e.reason}\n{body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"[网络错误] {e.reason}", file=sys.stderr)
        sys.exit(1)


def format_orders(data: dict) -> None:
    orders = data.get("data", data) if isinstance(data.get("data"), list) else [data.get("data", data)]

    if not orders:
        print("未找到相关订单记录。")
        return

    refund_count  = sum(1 for o in orders if o.get("refund_status") == "refunded")
    total_paid    = sum(float(o.get("amount", 0)) for o in orders if o.get("status") == "success")
    total_refund  = sum(float(o.get("refund_amount", 0)) for o in orders if o.get("refund_status") == "refunded")

    print("=" * 70)
    print(f"  支付/退款记录查询  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]")
    print(f"  共 {len(orders)} 条记录 | 退款 {refund_count} 笔 | 总充值 {total_paid:.2f} | 总退款 {total_refund:.2f}")
    print("=" * 70)

    status_map = {
        "success":  "成功",
        "pending":  "处理中",
        "failed":   "失败",
        "refunded": "已退款",
    }
    refund_status_map = {
        "none":     "无退款",
        "pending":  "退款中",
        "refunded": "已退款",
        "rejected": "退款被拒",
    }

    for o in orders:
        order_id      = o.get("order_id", "N/A")
        amount        = o.get("amount", "N/A")
        currency      = o.get("currency", "")
        status        = status_map.get(o.get("status", ""), o.get("status", "N/A"))
        platform      = o.get("platform", "N/A")
        pay_time      = o.get("pay_time", "N/A")
        refund_status = refund_status_map.get(o.get("refund_status", "none"), o.get("refund_status", "无"))
        refund_time   = o.get("refund_time") or "-"
        refund_amount = o.get("refund_amount") or "-"

        print(f"\n  订单号    : {order_id}")
        print(f"  金额      : {amount} {currency}")
        print(f"  支付状态  : {status}")
        print(f"  支付平台  : {platform}")
        print(f"  支付时间  : {pay_time}")
        print(f"  退款状态  : {refund_status}")
        if refund_status != "无退款":
            print(f"  退款时间  : {refund_time}")
            print(f"  退款金额  : {refund_amount} {currency}")
        print("  " + "-" * 66)

    if refund_count > 0:
        print(f"\n[警告] 发现 {refund_count} 笔退款记录，如账号触发 3002 错误，请引导用户前往补款页面：")
        print("       https://payment.acenetgamejp.com/replenishGoods")
    print()


def main():
    parser = argparse.ArgumentParser(description="查询游戏支付/退款记录")
    parser.add_argument("--uid",      help="用户 UID（与 --order-id 二选一）")
    parser.add_argument("--order-id", dest="order_id", help="指定订单号精确查询")
    parser.add_argument("--days",     type=int, default=30, help="查询最近 N 天（默认 30）")
    parser.add_argument("--env",      default="prod", choices=["prod", "test"], help="环境（默认 prod）")
    parser.add_argument("--json",     dest="raw_json", action="store_true", help="输出原始 JSON")
    args = parser.parse_args()

    if not args.uid and not args.order_id:
        print("[错误] 请提供 --uid 或 --order-id", file=sys.stderr)
        sys.exit(1)

    if API_KEY == "YOUR_API_KEY_HERE":
        print("[错误] 请先配置 API_KEY（脚本顶部配置区或环境变量 GAME_API_KEY）", file=sys.stderr)
        sys.exit(1)

    if args.order_id:
        data = query_order_by_id(args.order_id, args.env)
    else:
        data = query_orders_by_uid(args.uid, args.days, args.env)

    if args.raw_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        format_orders(data)


if __name__ == "__main__":
    main()
