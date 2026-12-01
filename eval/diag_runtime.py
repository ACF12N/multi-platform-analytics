"""运行时注册 product_store 模块, 揭示真实计数/重复题/eval_set 结构."""
import json
import sys
from collections import Counter
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL))
import qfam_product_store as m  # noqa: E402

rows = []
m.register(lambda f, d, q, s: rows.append((f, d, q, s)))
print("runtime adds =", len(rows))
print("by fam =", dict(Counter(r[0] for r in rows)))
qs = [r[2] for r in rows]
dups = [q for q, n in Counter(qs).items() if n > 1]
print("duplicate questions =", dups)
for q in dups:
    for r in rows:
        if r[2] == q:
            print("  DUP:", r[0], r[1], "|", r[3][:50].replace("\n", " "))

raw = json.loads((EVAL / "eval_set.json").read_text(encoding="utf-8"))
if isinstance(raw, dict):
    print("eval_set keys =", list(raw.keys()))
    for k, v in raw.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            print(f"  {k}: len={len(v)} item_keys={list(v[0].keys())}")
