"""NL2SQL 评测运行器：真实 HTTP+SSE 链路 vs 标准 SQL 结果集对比。

用法:
  python run_eval.py --limit 3            # 冒烟测试
  python run_eval.py                      # 全量 200 条
  python run_eval.py --families 平台,时间  # 指定族
指标: responded / executed / sql_exec_ok / strict / lenient / coverage / latency
鲁棒性: localhost 绕系统代理、字段默认值(防 KeyError)、每题最多 3 次尝试。
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

BASE = Path(__file__).resolve().parent
BACKEND = BASE.parent / "backend"
sys.path.insert(0, str(BACKEND))
from app.config import settings  # noqa: E402  (读 backend/.env)

import pymysql  # noqa: E402

API = "http://127.0.0.1:8000"

# localhost 直连：绕过 Windows 注册表系统代理（代理抽风曾导致 10061/截断）
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

MAX_ATTEMPTS = 3


# ---------------- HTTP / SSE ----------------
def http(method, path, body=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with OPENER.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def stream_chat(sid, question, timeout=180):
    """POST SSE，返回 (events, latency_ms)。"""
    req = urllib.request.Request(
        f"{API}/sessions/{sid}/chat",
        data=json.dumps({"question": question}).encode(),
        method="POST",
        headers={"Content-Type": "application/json",
                 "Accept": "text/event-stream"})
    t0 = time.time()
    with OPENER.open(req, timeout=timeout) as resp:
        raw = resp.read()
    latency = int((time.time() - t0) * 1000)
    events = []
    for frame in raw.decode("utf-8", "replace").split("\n\n"):
        frame = frame.strip()
        if not frame:
            continue
        ev, data = None, None
        for line in frame.split("\n"):
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:"):
                try:
                    data = json.loads(line[5:].strip())
                except json.JSONDecodeError:
                    data = line[5:].strip()
        if ev:
            events.append((ev, data))
    return events, latency


# ---------------- DB ----------------
def _db_conn():
    url = settings.DW_DB_URL.replace("mysql+pymysql://", "")
    user_pass, rest = url.split("@", 1)
    user, password = user_pass.split(":", 1)
    host_port, dbname = rest.split("/", 1)
    dbname = dbname.split("?", 1)[0]
    host, port = (host_port.split(":") + ["3306"])[:2]
    return pymysql.connect(
        host=host, port=int(port), user=urllib.parse.unquote(user),
        password=urllib.parse.unquote(password), database=dbname,
        charset="utf8mb4", connect_timeout=10, read_timeout=30,
        cursorclass=pymysql.cursors.DictCursor)


_conn = None


def run_sql(sql):
    """执行只读查询，返回 (rows_as_lists, error|None)。"""
    global _conn
    try:
        if _conn is None or not _conn.open:
            _conn = _db_conn()
        with _conn.cursor() as cur:
            cur.execute(sql)
            rows = [list(r.values()) for r in cur.fetchall()]
        return rows, None
    except Exception as exc:  # noqa: BLE001
        try:
            _conn and _conn.close()
        except Exception:  # noqa: BLE001
            pass
        _conn = None
        return None, f"{type(exc).__name__}: {exc}"


# ---------------- 归一化与对比 ----------------
def norm_cell(v):
    if isinstance(v, Decimal):
        v = float(v)
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, float):
        r = round(v, 2)
        return int(r) if r == int(r) and abs(r) < 1e15 else r
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, bytes):
        return v.decode("utf-8", "replace")
    return v


def norm_rows(rows):
    return [[norm_cell(c) for c in row] for row in rows]


def canon(rows):
    return sorted(tuple(json.dumps(c, ensure_ascii=False, default=str)
                        for c in row) for row in rows)


def cells_close(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) <= max(0.01, 0.01 * abs(b)):
            return True
        # ×100 等价（比率 vs 百分比）
        if abs(a - b * 100) <= max(0.01, 0.01 * abs(b * 100)):
            return True
        if abs(a * 100 - b) <= max(0.01, 0.01 * abs(a * 100)):
            return True
        return False
    return a == b


def row_covers(model_row, gold_row):
    """gold 行的所有单元格都能在 model 行中找到（允许 model 多给列）。"""
    pool = list(model_row)
    for g in gold_row:
        for j, m in enumerate(pool):
            if cells_close(g, m):
                pool.pop(j)
                break
        else:
            return False
    return True


def rows_close(gold, model):
    if len(gold) != len(model):
        return False
    used = [False] * len(model)
    for g in gold:
        for j, m in enumerate(model):
            if not used[j] and row_covers(m, g):
                used[j] = True
                break
        else:
            return False
    return True


def rows_cover(gold, model):
    """coverage: gold 每一行都能在 model 中找到覆盖行（允许多余行与多余列）。"""
    return all(any(row_covers(m, g) for m in model) for g in gold)


# ---------------- 单次尝试 ----------------
def attempt_run(it, gold_cache):
    rec = {"id": it["id"], "family": it["family"],
           "difficulty": it["difficulty"], "question": it["question"],
           "responded": False, "executed": False, "sql_exec_ok": False,
           "strict": False, "lenient": False, "coverage": False,
           "sql": None,
           "latency_ms": 0, "model_n": -1, "gold_n": -1,
           "error": None, "fatal": None}
    sid = None
    try:
        created = http("POST", "/sessions", {})
        sid = (created.get("data") or {}).get("session_id")
        events, latency = stream_chat(sid, it["question"])
        rec["latency_ms"] = latency

        done = next((d for e, d in reversed(events) if e == "done"), None)
        err = next((d for e, d in events if e == "error"), None)
        rec["error"] = err if err else None
        rec["responded"] = done is not None and err is None
        if done:
            rec["executed"] = bool(done.get("executed"))
            rec["failed_attempts"] = done.get("failed_attempts")
            rec["sql"] = done.get("sql")
        rec["text_chars"] = sum(len(d.get("text", ""))
                                for e, d in events if e == "token")
        rec["charts"] = sum(1 for e, _ in events if e == "chart")

        # 标准结果（带缓存）
        gkey = it["sql"]
        if gkey not in gold_cache:
            gold_cache[gkey] = run_sql(it["sql"])
        gold_rows, gold_err = gold_cache[gkey]
        rec["gold_err"] = gold_err

        model_rows, model_err = None, None
        if rec.get("sql"):
            model_rows, model_err = run_sql(rec["sql"])
        rec["model_err"] = model_err
        rec["sql_exec_ok"] = model_rows is not None
        rec["gold_n"] = len(gold_rows) if gold_rows is not None else -1
        rec["model_n"] = len(model_rows) if model_rows is not None else -1

        if gold_rows is not None and model_rows is not None:
            g, m = norm_rows(gold_rows), norm_rows(model_rows)
            rec["strict"] = canon(g) == canon(m)
            rec["lenient"] = rows_close(g, m)
            rec["coverage"] = rows_cover(g, m)
        else:
            rec["strict"] = rec["lenient"] = rec["coverage"] = False
    except Exception as exc:  # noqa: BLE001
        rec["fatal"] = f"{type(exc).__name__}: {exc}"
    finally:
        if sid:
            try:
                http("DELETE", f"/sessions/{sid}")
            except Exception:  # noqa: BLE001
                pass
    return rec


# ---------------- 主流程 ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--families", default="")
    ap.add_argument("--out", default="results.json")
    args = ap.parse_args()

    payload = json.loads((BASE / "eval_set.json").read_text(encoding="utf-8"))
    items = payload["items"]
    if args.families:
        want = set(args.families.split(","))
        items = [it for it in items if it["family"] in want]
    if args.limit > 0:
        items = items[:args.limit]

    gold_cache = {}
    records = []
    stat = defaultdict(lambda: {"n": 0, "resp": 0, "exec": 0, "ok": 0,
                                "strict": 0, "lenient": 0, "coverage": 0,
                                "ms": 0})

    print(f"EVAL START n={len(items)} api={API} "
          f"attempts<={MAX_ATTEMPTS}", flush=True)
    for i, it in enumerate(items, 1):
        rec = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            rec = attempt_run(it, gold_cache)
            rec["attempt"] = attempt
            if rec["responded"]:
                break
            if attempt < MAX_ATTEMPTS:
                time.sleep(1.5 * attempt)

        s = stat[it["family"]]
        s["n"] += 1
        s["resp"] += bool(rec["responded"])
        s["exec"] += bool(rec["executed"])
        s["ok"] += bool(rec["sql_exec_ok"])
        s["strict"] += bool(rec["strict"])
        s["lenient"] += bool(rec["lenient"])
        s["coverage"] += bool(rec.get("coverage"))
        s["ms"] += rec.get("latency_ms") or 0

        flag = ("S" if rec["strict"] else
                ("L" if rec["lenient"] else
                 ("C" if rec.get("coverage") else "-")))
        note = ""
        if not rec["responded"]:
            note = (f" NO_DONE err={str(rec.get('error'))[:60]}"
                    f" fatal={rec.get('fatal') or '-'}")
        elif rec.get("attempt", 1) > 1:
            note = f" attempt={rec['attempt']}"
        print(f"[{i}/{len(items)}] {it['id']} {flag} "
              f"lat={rec['latency_ms']}ms "
              f"sql={'Y' if rec.get('sql') else 'N'} "
              f"rows={rec['model_n']}/{rec['gold_n']}{note}", flush=True)
        records.append(rec)
        time.sleep(0.3)

    # 汇总
    total = {"n": len(records),
             "responded": sum(r.get("responded", False) for r in records),
             "executed": sum(bool(r.get("executed")) for r in records),
             "sql_exec_ok": sum(bool(r.get("sql_exec_ok")) for r in records),
             "strict": sum(bool(r.get("strict")) for r in records),
             "lenient": sum(bool(r.get("lenient")) for r in records),
             "coverage": sum(bool(r.get("coverage")) for r in records)}
    by_diff = defaultdict(lambda: {"n": 0, "strict": 0, "lenient": 0,
                                   "coverage": 0})
    for r in records:
        d = by_diff[r["difficulty"]]
        d["n"] += 1
        d["strict"] += bool(r.get("strict"))
        d["lenient"] += bool(r.get("lenient"))
        d["coverage"] += bool(r.get("coverage"))
    lat = [r["latency_ms"] for r in records if r.get("latency_ms")]

    summary = {
        "ran_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": total,
        "by_family": {k: dict(v) for k, v in stat.items()},
        "by_difficulty": {k: dict(v) for k, v in by_diff.items()},
        "latency_ms": {"avg": int(sum(lat) / len(lat)) if lat else 0,
                       "max": max(lat) if lat else 0,
                       "p50": sorted(lat)[len(lat) // 2] if lat else 0},
    }
    out = BASE / args.out
    out.write_text(json.dumps({"summary": summary, "records": records},
                              ensure_ascii=False, indent=1), encoding="utf-8")

    print("\n=== SUMMARY ===", flush=True)
    print(json.dumps(summary["total"], ensure_ascii=False), flush=True)
    print(json.dumps(summary["by_family"], ensure_ascii=False), flush=True)
    print(json.dumps(summary["by_difficulty"], ensure_ascii=False), flush=True)
    print("latency:", summary["latency_ms"], flush=True)
    print(f"SAVED {out}", flush=True)


if __name__ == "__main__":
    main()
