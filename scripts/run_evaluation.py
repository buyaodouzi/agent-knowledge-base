#!/usr/bin/env python3
"""scripts/run_evaluation.py —— 自动评测 CI 脚本：触发一轮评测并作为质量门禁返回退出码。

用法：
    python scripts/run_evaluation.py                      # 跑全题库，score < 阈值则退出码 1
    python scripts/run_evaluation.py --codes C01 C15      # 只跑指定题目
    python scripts/run_evaluation.py --threshold 80       # 自定义通过阈值（默认 70）
    python scripts/run_evaluation.py --codes C01 --allow-empty  # 无命中也放行（环境数据不足时用）

环境变量（缺省取 dev 默认值）：
    EVAL_BASE_URL   后端地址（默认 http://127.0.0.1:8001）
    EVAL_USERNAME   管理员账号（默认 admin）
    EVAL_PASSWORD   管理员密码（默认 admin123）

设计要点：
- 纯标准库（urllib + json），无第三方依赖，本地与 GitHub Actions 通用；
- 登录拿 JWT → POST /api/v1/evaluation/run 触发评测 → GET /api/v1/evaluation/latest 读报告；
- 按 score 与 case_pass 做门禁：score < threshold 时 exit 1（让 CI 亮红灯）；
- --allow-empty：数据不足（检索命中率低）时放行，避免"空库必然红"的假失败。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def _post(url: str, payload: dict, token: str | None = None) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        raise SystemExit(f"[错误] {url} 返回 {exc.code}：{body[:300]}") from exc


def _get(url: str, token: str | None = None) -> dict:
    req = urllib.request.Request(url)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    # Windows 控制台默认 GBK，强制 stdout 走 UTF-8，避免 emoji/中文打印报 UnicodeEncodeError
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001 —— 旧版本 Python 无 reconfigure，忽略
        pass

    parser = argparse.ArgumentParser(description="触发自动评测并作为质量门禁返回退出码")
    parser.add_argument("--codes", nargs="*", default=None, help="要评测的题目编号（省略=全题库）")
    parser.add_argument("--threshold", type=float, default=70.0, help="通过分数阈值（默认 70）")
    parser.add_argument("--allow-empty", action="store_true", help="检索命中率过低时也放行")
    args = parser.parse_args()

    base = os.getenv("EVAL_BASE_URL", "http://127.0.0.1:8001").rstrip("/")
    username = os.getenv("EVAL_USERNAME", "admin")
    password = os.getenv("EVAL_PASSWORD", "admin123")

    # 1. 登录
    print(f"[1/4] 登录 {base}（{username}）...")
    login = _post(f"{base}/api/v1/auth/login", {"username": username, "password": password})
    token = login["access_token"]
    print(f"      登录成功（user_id={login['user_id']}）")

    # 2. 触发评测（run 是同步接口，逐题跑真实检索，可能耗时数十秒）
    codes = args.codes or None
    print(f"[2/4] 触发评测（{'全题库' if codes is None else ', '.join(codes)}）...")
    run = _post(
        f"{base}/api/v1/evaluation/run",
        {"question_codes": codes} if codes is not None else {},
        token,
    )

    # 3. 读最新报告
    print("[3/4] 读取最新评估报告 ...")
    report = _get(f"{base}/api/v1/evaluation/latest", token)

    # 4. 打印汇总 + 门禁
    metrics = {m["code"]: m for m in report["metrics"]}
    print("\n" + "=" * 60)
    print(f"评估报告 #{report['score']} 分（阈值 {args.threshold}）")
    print(f"  题目 {report['case_total']} 道 / 通过 {report['case_pass']} 道 / "
          f"满分指标 {report['full_score_metrics']} 项 / 耗时 {report['latency_ms']}ms")
    for code, m in metrics.items():
        print(f"  - {m['name']:<6} {m['value']:>6}  {m['tag']}")
    print("=" * 60)

    score = report["score"]
    case_pass = report["case_pass"]
    case_total = report["case_total"]

    # 门禁：score 达标才算过；--allow-empty 在数据不足（0 通过）时放行
    if score >= args.threshold:
        print(f"[4/4] ✅ 评测通过（{score} >= {args.threshold}）")
        return 0
    if args.allow_empty and case_pass == 0:
        print(f"[4/4] ⚠️ 评测未达标（{score} < {args.threshold}），但 0 题通过、数据不足，放行")
        return 0
    print(f"[4/4] ❌ 评测未达标（{score} < {args.threshold}），请修复检索/生成质量")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
