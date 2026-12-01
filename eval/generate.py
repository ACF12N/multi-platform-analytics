"""评测集生成器：汇总三族问句 → eval_set.json + 结构校验。

用法: python generate.py
"""
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qfam_customer_mixed as fam_c
import qfam_platform_time as fam_a
import qfam_product_store as fam_b

EXPECT = {"平台": 40, "时间": 40, "商品类目": 40,
          "店铺结算": 30, "客户画像": 20, "综合": 30}

items = []
_seen = set()


def add(family, difficulty, question, sql):
    q = " ".join(question.split())
    assert q not in _seen, f"重复问题: {q}"
    _seen.add(q)
    assert difficulty in ("易", "中", "难"), f"难度非法: {difficulty}"
    items.append({"id": 0, "family": family, "difficulty": difficulty,
                  "question": q, "sql": sql.strip()})


fam_a.register(add)
fam_b.register(add)
fam_c.register(add)

# ---------- 结构校验 ----------
errors, warnings = [], []
for it in items:
    sql = it["sql"]
    tag = it["question"][:24]
    if not sql[:6].upper().startswith(("SELECT", "WITH")):
        errors.append(f"[{tag}] 非SELECT开头")
    body = sql.rstrip().rstrip(";")
    if ";" in body:
        errors.append(f"[{tag}] SQL内部含分号")
    if sql.count("(") != sql.count(")"):
        errors.append(f"[{tag}] 括号不配对 {sql.count('(')} vs {sql.count(')')}")
    if "order_time" in sql:
        errors.append(f"[{tag}] 使用了不存在的 order_time 列")
    if len(it["question"]) > 60:
        warnings.append(f"[{tag}] 问题超60字({len(it['question'])})")

family_counts = Counter(it["family"] for it in items)
diff_counts = Counter(it["difficulty"] for it in items)

if dict(family_counts) != EXPECT:
    errors.append(f"族配额错误: 实际 {dict(family_counts)} 期望 {EXPECT}")
if len(items) != 200:
    errors.append(f"总数 {len(items)} != 200")

if errors:
    print("FAIL")
    for e in errors:
        print("  -", e)
    sys.exit(1)

# ---------- 编号与输出 ----------
for i, it in enumerate(items, 1):
    it["id"] = f"Q{i:03d}"

out = Path(__file__).resolve().parent / "eval_set.json"
payload = {
    "meta": {
        "title": "面向多平台经营的电商商家的智能数据分析系统——NL2SQL问句评测集",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(items),
        "families": dict(family_counts),
        "difficulty": dict(diff_counts),
        "gmv_rule": "order_status IN (1, 2, 3, 5)",
        "db": "MySQL 5.7 (multi_platform_dw)",
        "tables": 8,
        "rows": 76925,
        "period": "2025-01-01 ~ 2026-11-10",
    },
    "items": items,
}
out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

print(f"OK  total={len(items)}  ->  {out}")
print("  families:", dict(family_counts))
print("  difficulty:", dict(diff_counts))
if warnings:
    print(f"  warnings={len(warnings)}")
    for w in warnings[:10]:
        print("   -", w)
