#!/usr/bin/env python3
"""
查询账号状态脚本
用法: python scripts/query_account.py --uid <UID> [--env prod|test]

使用前在下方配置区填写 BASE_URL 和 API_KEY，
或通过环境变量 GAME_API_BASE_URL / GAME_API_KEY 传入（推荐，避免硬编码密钥）。
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime

# ── 配置区 ────────────────────────────────────────────────────────────────────
BASE_URL = os.environ.get("GAME_API_BASE_URL", "https://api.yourgame.com")
API_KEY  = os.environ.get("GAME_API_KEY", "YOUR_API_KEY_HERE")
TIMEOUT  = 10  # 秒
# ─────────────────────────────────────────────────────────────────────────────


def query_account(uid: str, env: str) -> dict:
    url = f"{BASE_URL}/admin/account/{uid}?env={env}"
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


def format_output(data: dict) -> None:
    account = data.get("data", data)

    uid            = account.get("uid", "N/A")
    status         = account.get("status", "N/A")
    ban_reason     = account.get("ban_reason") or "无"
    ban_expire     = account.get("ban_expire_time") or "永久"
    register_time  = account.get("register_time", "N/A")
    last_login     = account.get("last_login_time", "N/A")
    login_platform = account.get("last_login_platform", "N/A")
    device_id      = account.get("last_device_id", "N/A")
    risk_level     = account.get("risk_level", "N/A")

    # 状态中文映射
    status_map = {
        "normal":   "正常",
        "banned":   "封禁",
        "frozen":   "冻结",
        "reviewing": "审核中",
    }
    status_cn = status_map.get(status, status)

    print("=" * 50)
    print(f"  账号状态查询结果  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]")
    print("=" * 50)
    print(f"  UID           : {uid}")
    print(f"  状态          : {status_cn}")
    print(f"  封禁原因      : {ban_reason}")
    print(f"  封禁到期时间  : {ban_expire}")
    print(f"  注册时间      : {register_time}")
    print(f"  最后登录时间  : {last_login}")
    print(f"  最后登录平台  : {login_platform}")
    print(f"  最后设备 ID   : {device_id}")
    print(f"  风控等级      : {risk_level}")
    print("=" * 50)

    if status == "banned":
        print("\n[建议] 账号已封禁，请在后台管理系统核查封禁记录，确认是否需要解封。")
    elif status == "frozen":
        print("\n[建议] 账号冻结中，可能正在进行实名/安全审核，联系客服加速处理。")


def main():
    parser = argparse.ArgumentParser(description="查询游戏账号状态")
    parser.add_argument("--uid",  required=True, help="用户 UID")
    parser.add_argument("--env",  default="prod", choices=["prod", "test"], help="环境（默认 prod）")
    parser.add_argument("--json", dest="raw_json", action="store_true", help="输出原始 JSON")
    args = parser.parse_args()

    if API_KEY == "YOUR_API_KEY_HERE":
        print("[错误] 请先配置 API_KEY（脚本顶部配置区或环境变量 GAME_API_KEY）", file=sys.stderr)
        sys.exit(1)

    data = query_account(args.uid, args.env)

    if args.raw_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        format_output(data)


if __name__ == "__main__":
    main()
