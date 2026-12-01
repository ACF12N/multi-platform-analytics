"""SQL 执行性能测试：200 条标准 SQL 各计时 3 轮（纯 DB，不走 LLM）。

用法: python perf_sql.py
输出: perf_sql_results.json + 控制台 avg/p50/p95/max
"""
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from run_eval import run_sql  # noqa: E402

ROUNDS = 3


def main():
    items = json.loads((BASE / "eval_set.json").read_text(encoding="utf-8"))["items"]
    per_query = []
    print(f"PERF SQL start n={len(items)} rounds={ROUNDS}", flush=True)
    for i, it in enumerate(items, 1):
        times, err = [], None
        for _ in range(ROUNDS):
            t0 = time.perf_counter()
            _, err = run_sql(it["sql"])
            times.append((time.perf_counter() - t0) * 1000)
            if err:
                break
        per_query.append({"id": it["id"], "family": it["family"],
                          "avg_ms": round(statistics.mean(times), 2) if times else -1,
                          "err": err})
        if i % 50 == 0:
            print(f"  [{i}/{len(items)}]", flush=True)

    ok = [q for q in per_query if q["err"] is None]
    lat = sorted(q["avg_ms"] for q in ok)
    summary = {
        "ran_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(per_query),
        "ok": len(ok),
        "failed": len(per_query) - len(ok),
        "avg_ms": round(statistics.mean(lat), 2) if lat else 0,
        "p50_ms": round(lat[len(lat) // 2], 2) if lat else 0,
        "p95_ms": round(lat[int(len(lat) * 0.95)], 2) if lat else 0,
        "max_ms": round(max(lat), 2) if lat else 0,
        "min_ms": round(min(lat), 2) if lat else 0,
    }
    out = BASE / "perf_sql_results.json"
    out.write_text(json.dumps({"summary": summary, "queries": per_query},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print("=== SQL PERF SUMMARY ===", flush=True)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    for q in per_query:
        if q["err"]:
            print(f"  ERR {q['id']}: {q['err']}", flush=True)
    print(f"SAVED {out}", flush=True)


if __name__ == "__main__":
    main()
