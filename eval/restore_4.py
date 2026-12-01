"""从 eval_set.json 恢复丢失的4条商品类目题面到 qfam_product_store.py."""
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

EVAL = Path(__file__).resolve().parent
MISSING = {
    "淘宝上销售额最高的商品",
    "京东上销售额最高的商品",
    "拼多多上销售额最高的商品",
    "抖音上销售额最高的商品",
}

raw = json.loads((EVAL / "eval_set.json").read_text(encoding="utf-8"))
picked = [it for it in raw["items"] if it["question"] in MISSING]
assert len(picked) == 4, f"expect 4 got {len(picked)}"

path = EVAL / "qfam_product_store.py"
text = path.read_text(encoding="utf-8")
added = []
for it in picked:
    if it["question"] in text:
        print("already there:", it["question"])
        continue
    block = (f'\n    add("{it["family"]}", "{it["difficulty"]}", '
             f'"{it["question"]}", """{it["sql"]}""")')
    text = text.rstrip("\n") + block + "\n"
    added.append(it["question"])
path.write_text(text, encoding="utf-8")

import py_compile

py_compile.compile(str(path), doraise=True)
print("added =", len(added), "SYNTAX_OK")
for q in added:
    print("  +", q)
