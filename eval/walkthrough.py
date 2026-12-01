"""10 任务可用性走查（论文第 6 章可用性数据）。

任务 = 开题报告承诺的"10 个典型商家经营分析任务"（含跨平台 GMV 对比、
退款率分析、销量时段分布等），T04 为两轮追问（考历史记忆）。
判定: 每轮拿到非空 done 且无 error 且正文>20字 = 该轮成功；任务全轮成功 = 完成。
指标: 完成率(目标 100%)、平均交互轮数(目标 ≤3)、各轮延迟。
用法: python walkthrough.py   (需后端在 127.0.0.1:8000)
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from run_eval import http, stream_chat  # noqa: E402

TASKS = [
    ("T01", "跨平台GMV对比", ["四个平台的GMV、订单量和客单价对比"]),
    ("T02", "退款率分析", ["哪个平台的退款率最高，哪个最低，差多少个百分点"]),
    ("T03", "销量时段分布", ["抖音晚上19点到23点的销售额占抖音总销售额的多少"]),
    ("T04", "月度趋势与追问", ["2026年每个月的GMV趋势", "哪个月最低？"]),
    ("T05", "大促复盘", ["2025年双11当天GMV是日常日均的多少倍"]),
    ("T06", "商品排行", ["销售额Top10的商品是哪些"]),
    ("T07", "类目结构", ["各一级类目的GMV占比是多少"]),
    ("T08", "结算成本", ["四个平台一共收了多少佣金，结算净额是多少"]),
    ("T09", "客户画像", ["各会员等级的客户数和客单价"]),
    ("T10", "经营诊断", ["客单价最高和最低的平台相差多少元"]),
]


def run_task(tid, name, turns):
    created = http("POST", "/sessions", {})
    sid = (created.get("data") or {}).get("session_id")
    rec = {"id": tid, "name": name, "turns": [], "ok": True}
    try:
        for i, q in enumerate(turns, 1):
            events, latency = stream_chat(sid, q)
            done = next((d for e, d in reversed(events) if e == "done"), None)
            err = next((d for e, d in events if e == "error"), None)
            text = "".join(d.get("text", "")
                           for e, d in events if e == "token")
            turn_ok = (done is not None and err is None
                       and len(text.strip()) > 20)
            rec["turns"].append({
                "no": i, "question": q, "ok": turn_ok,
                "latency_ms": latency, "chars": len(text),
                "charts": sum(1 for e, _ in events if e == "chart"),
                "sql": (done or {}).get("sql"),
                "failed_attempts": (done or {}).get("failed_attempts"),
                "answer_head": text[:160].replace("\n", " "),
            })
            if not turn_ok:
                rec["ok"] = False
    except Exception as exc:  # noqa: BLE001
        rec["ok"] = False
        rec["fatal"] = f"{type(exc).__name__}: {exc}"
    finally:
        if sid:
            try:
                http("DELETE", f"/sessions/{sid}")
            except Exception:  # noqa: BLE001
                pass
    return rec


def main():
    print(f"WALKTHROUGH START tasks={len(TASKS)}", flush=True)
    records = []
    for tid, name, turns in TASKS:
        rec = run_task(tid, name, turns)
        records.append(rec)
        flag = "OK " if rec["ok"] else "FAIL"
        lat = sum(t["latency_ms"] for t in rec["turns"])
        print(f"{tid} {flag} turns={len(rec['turns'])} total_lat={lat}ms "
              f"{name}", flush=True)

    all_turns = [t for r in records for t in r["turns"]]
    done_tasks = sum(1 for r in records if r["ok"])
    lat = sorted(t["latency_ms"] for t in all_turns)
    summary = {
        "ran_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tasks": len(records),
        "tasks_done": done_tasks,
        "completion_rate": round(100 * done_tasks / len(records), 1),
        "total_turns": len(all_turns),
        "avg_turns_per_task": round(len(all_turns) / len(records), 2),
        "turn_ok": sum(1 for t in all_turns if t["ok"]),
        "charts_total": sum(t["charts"] for t in all_turns),
        "latency_ms": {
            "avg": int(sum(lat) / len(lat)) if lat else 0,
            "p50": lat[len(lat) // 2] if lat else 0,
            "p95": lat[int(len(lat) * 0.95)] if lat else 0,
            "max": max(lat) if lat else 0,
        },
        "targets": {"completion_rate": 100, "avg_turns_max": 3},
    }
    out = BASE / "walkthrough_results.json"
    out.write_text(json.dumps({"summary": summary, "records": records},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n=== WALKTHROUGH SUMMARY ===", flush=True)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    print(f"SAVED {out}", flush=True)


if __name__ == "__main__":
    main()
