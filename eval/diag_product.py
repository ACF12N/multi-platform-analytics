"""对比 product_store 源文件题面与旧 eval_set.json, 找出丢失的 add."""
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

BASE = Path(__file__).resolve().parent.parent
src = (BASE / "eval" / "qfam_product_store.py").read_text(encoding="utf-8")
raw = json.loads((BASE / "eval" / "eval_set.json").read_text(encoding="utf-8"))
items = raw["questions"] if isinstance(raw, dict) and "questions" in raw else raw

src_qs = re.findall(r'add\("[^"]+",\s*"[^"]+",\s*"([^"]+)"', src)
set_qs = [it["question"] for it in items
          if isinstance(it, dict) and it.get("family") in ("商品类目", "店铺结算")]
print(f"src adds={len(src_qs)} set(product_store families)={len(set_qs)}")
print("MISSING in src:")
for q in set_qs:
    if q not in src_qs:
        print("  -", q)
print("EXTRA in src:")
for q in src_qs:
    if q not in set_qs:
        print("  +", q)
