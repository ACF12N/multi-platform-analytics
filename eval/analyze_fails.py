"""剖析 lenient 失败样本：问题 / 行数差 / 双方SQL。"""
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

BASE = Path(__file__).resolve().parent
res = json.loads((BASE / "results.json").read_text(encoding="utf-8"))
eset = json.loads((BASE / "eval_set.json").read_text(encoding="utf-8"))
by_id = {it["id"]: it for it in eset["items"]}

fails = [r for r in res["records"] if not r.get("lenient")]
print(f"total_fails={len(fails)}")
for r in fails:
    g = by_id[r["id"]]
    print(f"\n--- {r['id']} [{r['family']}/{r['difficulty']}] "
          f"model={r['model_n']} gold={r['gold_n']} "
          f"strict={r['strict']} err={r.get('error') or r.get('fatal') or '-'}")
    print(f"Q: {r['question']}")
    print(f"G: {' '.join(g['sql'].split())[:260]}")
    print(f"M: {' '.join((r.get('sql') or 'NONE').split())[:260]}")
