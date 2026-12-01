"""列 runtime(product_store) 与 eval_set 的商品类目题面差集."""
import json
import sys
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
src_c = [r[2] for r in rows if r[0] == "商品类目"]

raw = json.loads((EVAL / "eval_set.json").read_text(encoding="utf-8"))
items = raw["items"]
fams = sorted({it["family"] for it in items})
print("eval_set families =", fams)
set_c = [it["question"] for it in items if it["family"] == "商品类目"]
print(f"src_c={len(src_c)} set_c={len(set_c)}")
print("IN set, NOT in src:")
for q in set_c:
    if q not in src_c:
        print("  -", q)
print("IN src, NOT in set:")
for q in src_c:
    if q not in set_c:
        print("  +", q)
